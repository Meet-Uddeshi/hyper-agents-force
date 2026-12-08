#!/usr/bin/env python3
"""
Hybrid Keyword + SQLite FTS5/BM25 Pre-Router and Execution Mode Classifier.

What this file does:
- Indexes all agent personas (.agent/agents/*.md) and compiled keyword triggers
  into a cached SQLite FTS5 database (.agent/context/router_index.db).
- Routes user prompts in two stages:
  1. Fast-Path: Explicit @agent, /workflow, or pre-compiled keyword regex match.
  2. FTS5/BM25 Fallback: Full-text BM25 ranking over agent descriptions and skills
     when no exact keyword matches.
- Classifies prompt complexity into FAST-MODE, BALANCED-MODE, or SUPER-MODE.

How it fits into the architecture:
- Replaces static always_on injection of the 108-agent matrix with sub-millisecond
  lazy-loading of only the top 1-2 matching agents and their skills.
"""

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = SCRIPT_DIR.parent.parent
AGENT_DIR = WORKSPACE_DIR / ".agent"
AGENTS_DIR = AGENT_DIR / "agents"
INDEX_DB_PATH = AGENT_DIR / "context" / "router_index.db"


class ModeClassifier:
    """Classifies prompt complexity into FAST-MODE, BALANCED-MODE, or SUPER-MODE."""

    SUPER_PATTERNS = re.compile(
        r"\b(architect(?:ure)?|system\s*design|security|owasp|pentest|penetration|auth(?:entication|orization)?|"
        r"ai\b|ml\b|machine\s*learning|rag\b|pytorch|llm|backend\s*core|database\s*schema|migration|"
        r"distributed|concurrency|race\s*condition|memory\s*leak|crash|root\s*cause|orchestrate|multi-agent|"
        r"refactor\s*entire|production\s*audit)\b",
        re.IGNORECASE,
    )

    FAST_PATTERNS = re.compile(
        r"^(what\s+is|how\s+does|explain|why\s+does|list|show|rename|typo|format|boilerplate|"
        r"fix\s+typo|update\s+comment|add\s+docstring|tweak\s+config)\b",
        re.IGNORECASE,
    )

    SUPERPOWERS = [
        "brainstorming",
        "systematic-debugging",
        "test-driven-development",
        "verification-before-completion",
    ]

    @classmethod
    def classify(cls, prompt: str, workflow: Optional[str] = None) -> Dict[str, Any]:
        """Determine execution mode and whether Superpowers should be activated."""
        text = prompt.strip()
        if workflow in {"orchestrate", "audit", "debug", "team", "reverse-engineer"}:
            return {
                "mode": "SUPER-MODE",
                "superpowers": cls.SUPERPOWERS,
                "reason": f"Workflow /{workflow} requires deep reasoning",
            }
        if cls.SUPER_PATTERNS.search(text):
            return {
                "mode": "SUPER-MODE",
                "superpowers": cls.SUPERPOWERS,
                "reason": "High-complexity domain (architecture, security, AI/ML, backend, or root-cause)",
            }
        if len(text.split()) <= 18 and cls.FAST_PATTERNS.search(text):
            return {
                "mode": "FAST-MODE",
                "superpowers": [],
                "reason": "Simple query, boilerplate, or single-step edit",
            }
        if workflow in {"status", "preview"}:
            return {
                "mode": "FAST-MODE",
                "superpowers": [],
                "reason": f"Lightweight workflow /{workflow}",
            }
        return {
            "mode": "BALANCED-MODE",
            "superpowers": [],
            "reason": "Standard multi-step or domain-specific implementation",
        }


class HybridRouter:
    """Two-stage local router combining compiled keyword regexes with SQLite FTS5 BM25 fallback."""

    KEYWORD_RULES: List[Tuple[re.Pattern, str, List[str]]] = [
        (re.compile(r"\b(unslop|ai\s*slops?|fix\s*ai\s*ui|purple\s*gradients?)\b", re.I), "unslop", ["clean-code", "frontend-design", "unslop"]),
        (re.compile(r"\b(reverse\s*engineer|decompile|ghidra|jadx|binary\s*analysis|reference\s*software|like\s+google\s+photos)\b", re.I), "reverse-engineering-anything", ["systematic-debugging", "reverse-engineer-anything"]),
        (re.compile(r"\b(understand\s*project|explain\s*(?:me\s*)?(?:project|codebase)|new\s*project|unknown\s*(?:for\s*me|project)|project\s*e2e|walk\s*me\s*through\s*codebase)\b", re.I), "understand-anything", ["understand", "understand-chat"]),
        (re.compile(r"\b(appium|webdriverio|wdio|mobile\s*automation)\b", re.I), "mobile-automation-engineer", ["mobile-design", "e2e-testing"]),
        (re.compile(r"\b(react|next\.?js|tsx|jsx|hook|hydration|ssr)\b", re.I), "frontend-specialist", ["frontend-patterns", "react-patterns", "react-best-practices"]),
        (re.compile(r"\b(vue|nuxt|pinia)\b", re.I), "vue-reviewer", ["vue-patterns", "nuxt4-patterns"]),
        (re.compile(r"\b(tailwind|css|ui|ux|component|dashboard|layout|a11y|wcag|accessibility)\b", re.I), "frontend-specialist", ["frontend-design", "tailwind-patterns", "web-design-guidelines"]),
        (re.compile(r"\b(flutter|dart|react\s*native|swift|swiftui|ios|android|kotlin\s*multiplatform)\b", re.I), "mobile-developer", ["mobile-design", "swiftui-patterns"]),
        (re.compile(r"\b(fastapi|django|flask|python|pytest)\b", re.I), "backend-specialist", ["python-patterns", "python-testing", "api-patterns"]),
        (re.compile(r"\b(node\.?js|express|nestjs|typescript|trpc|graphql|rest\s*api)\b", re.I), "backend-specialist", ["nodejs-best-practices", "nestjs-patterns", "api-patterns"]),
        (re.compile(r"\b(golang|\bgo\b|rust|tokio|axum|java|spring\s*boot|c\+\+|c#|dotnet)\b", re.I), "backend-specialist", ["golang-patterns", "rust-patterns", "dotnet-patterns"]),
        (re.compile(r"\b(postgres|postgresql|mysql|sqlite|prisma|database|schema|sql|index(?:ing)?|query\s*opt)\b", re.I), "database-architect", ["database-design", "postgres-patterns", "mysql-patterns"]),
        (re.compile(r"\b(docker|kubernetes|k8s|ci/cd|nginx|deploy|cloud|homelab|bgp|cisco)\b", re.I), "devops-engineer", ["deployment-patterns", "server-management"]),
        (re.compile(r"\b(security|owasp|vulnerability|xss|sqli|csrf|idor|pentest|penetration|secrets?)\b", re.I), "security-auditor", ["security-review", "vulnerability-scanner"]),
        (re.compile(r"\b(debug|bug|error|crash|stack\s*trace|500|401|403|failing\s*test|broken)\b", re.I), "debugger", ["systematic-debugging"]),
        (re.compile(r"\b(test|tdd|playwright|e2e|unit\s*test|coverage)\b", re.I), "test-engineer", ["testing-patterns", "e2e-testing"]),
        (re.compile(r"\b(pytorch|ml\b|machine\s*learning|rag\b|llm|fine-?tun|vllm|transformer)\b", re.I), "mle-reviewer", ["mle-workflow", "production-rag", "inference-engineering"]),
        (re.compile(r"\b(architect(?:ure)?|system\s*design|solid|refactor|clean\s*code|dead\s*code)\b", re.I), "architect", ["architecture", "clean-code"]),
        (re.compile(r"\b(plan|roadmap|breakdown|milestone|spec)\b", re.I), "project-planner", ["plan-writing", "brainstorming"]),
        (re.compile(r"\b(orchestrate|multi-agent|team|swarm)\b", re.I), "orchestrator", ["parallel-agents", "plan-writing"]),
    ]

    def __init__(self, agents_dir: Path = AGENTS_DIR, db_path: Path = INDEX_DB_PATH):
        self.agents_dir = agents_dir
        self.db_path = db_path
        self.agents_cache: Dict[str, Dict[str, Any]] = {}
        self._ensure_index()

    def _compute_agents_fingerprint(self) -> str:
        """Compute a fast fingerprint from agent filenames and mtimes."""
        if not self.agents_dir.exists():
            return "empty"
        h = hashlib.sha256()
        for path in sorted(self.agents_dir.glob("*.md")):
            stat = path.stat()
            h.update(f"{path.name}:{stat.st_mtime_ns}:{stat.st_size};".encode("utf-8"))
        return h.hexdigest()

    @staticmethod
    def _parse_agent_file(path: Path) -> Dict[str, Any]:
        """Parse frontmatter metadata (name, description, skills) from an agent markdown file."""
        text = path.read_text(encoding="utf-8", errors="replace")
        name = path.stem
        description = ""
        skills: List[str] = []

        fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
        if fm_match:
            fm = fm_match.group(1)
            name_m = re.search(r"^name:\s*(.+)$", fm, re.M)
            if name_m:
                name = name_m.group(1).strip().strip("'\"")
            desc_m = re.search(r"^description:\s*(.+)$", fm, re.M)
            if desc_m:
                description = desc_m.group(1).strip().strip("'\"")
            skills_m = re.search(r"^skills:\s*(.+)$", fm, re.M)
            if skills_m:
                raw = skills_m.group(1).strip().strip("[]")
                skills = [s.strip().strip("'\"") for s in raw.split(",") if s.strip()]
            else:
                list_m = re.search(r"^skills:\s*\n((?:\s*-\s*.+\n?)+)", fm, re.M)
                if list_m:
                    skills = [
                        line.strip().lstrip("-").strip().strip("'\"")
                        for line in list_m.group(1).splitlines()
                        if line.strip()
                    ]

        return {
            "name": name,
            "description": description,
            "skills": skills,
            "path": str(path),
        }

    def _ensure_index(self, force: bool = False) -> None:
        """Load or rebuild the SQLite FTS5 index only when agent files change."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        fingerprint = self._compute_agents_fingerprint()

        conn = sqlite3.connect(str(self.db_path))
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
            conn.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS agents_fts USING fts5("
                "name, description, skills, path, tokenize='porter unicode61')"
            )

            row = conn.execute("SELECT value FROM meta WHERE key='fingerprint'").fetchone()
            if not force and row and row[0] == fingerprint:
                for r in conn.execute("SELECT name, description, skills, path FROM agents_fts"):
                    self.agents_cache[r[0]] = {
                        "name": r[0],
                        "description": r[1],
                        "skills": json.loads(r[2]) if r[2] else [],
                        "path": r[3],
                    }
                return

            conn.execute("DELETE FROM agents_fts")
            self.agents_cache.clear()
            if self.agents_dir.exists():
                for md_file in sorted(self.agents_dir.glob("*.md")):
                    parsed = self._parse_agent_file(md_file)
                    self.agents_cache[parsed["name"]] = parsed
                    conn.execute(
                        "INSERT INTO agents_fts (name, description, skills, path) VALUES (?, ?, ?, ?)",
                        (
                            parsed["name"],
                            parsed["description"],
                            json.dumps(parsed["skills"]),
                            parsed["path"],
                        ),
                    )
            conn.execute(
                "INSERT OR REPLACE INTO meta (key, value) VALUES ('fingerprint', ?)",
                (fingerprint,),
            )
            conn.commit()
        finally:
            conn.close()

    def _fts_search(self, query: str, limit: int = 2) -> List[Dict[str, Any]]:
        """Query the SQLite FTS5 index using BM25 ranking."""
        tokens = re.findall(r"[a-zA-Z0-9_]{2,}", query.lower())
        if not tokens:
            return []
        fts_query = " OR ".join(tokens[:12])
        conn = sqlite3.connect(str(self.db_path))
        try:
            rows = conn.execute(
                "SELECT name, description, skills, path, bm25(agents_fts) AS score "
                "FROM agents_fts WHERE agents_fts MATCH ? ORDER BY score LIMIT ?",
                (fts_query, limit),
            ).fetchall()
            return [
                {
                    "name": r[0],
                    "description": r[1],
                    "skills": json.loads(r[2]) if r[2] else [],
                    "path": r[3],
                    "score": round(abs(r[4]), 4),
                }
                for r in rows
            ]
        except sqlite3.OperationalError:
            return []
        finally:
            conn.close()

    def route(self, prompt: str, workflow: Optional[str] = None) -> Dict[str, Any]:
        """Route a prompt using fast keyword matching with FTS5 BM25 fallback."""
        start = time.perf_counter()
        mode_info = ModeClassifier.classify(prompt, workflow=workflow)

        # Stage 0: Explicit @agent override
        explicit_m = re.search(r"@([a-z0-9-]+)", prompt.lower())
        if explicit_m and explicit_m.group(1) in self.agents_cache:
            agent = self.agents_cache[explicit_m.group(1)]
            elapsed_ms = (time.perf_counter() - start) * 1000
            return {
                "strategy": "explicit",
                "agents": [agent["name"]],
                "skills": agent["skills"],
                "mode": mode_info["mode"],
                "superpowers": mode_info["superpowers"],
                "reason": mode_info["reason"],
                "latency_ms": round(elapsed_ms, 3),
            }

        # Stage 1: Fast-Path compiled keyword rules
        matched_agents: List[str] = []
        matched_skills: List[str] = []
        for pattern, agent_name, default_skills in self.KEYWORD_RULES:
            if pattern.search(prompt):
                if agent_name not in matched_agents:
                    matched_agents.append(agent_name)
                agent_meta = self.agents_cache.get(agent_name, {})
                for sk in agent_meta.get("skills", []) or default_skills:
                    if sk not in matched_skills:
                        matched_skills.append(sk)
                if len(matched_agents) >= 2:
                    break

        if matched_agents:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return {
                "strategy": "keyword-fastpath",
                "agents": matched_agents,
                "skills": matched_skills[:5],
                "mode": mode_info["mode"],
                "superpowers": mode_info["superpowers"],
                "reason": mode_info["reason"],
                "latency_ms": round(elapsed_ms, 3),
            }

        # Stage 2: SQLite FTS5 BM25 fallback for paraphrased prompts
        fts_hits = self._fts_search(prompt, limit=2)
        if fts_hits:
            agents = [h["name"] for h in fts_hits]
            skills: List[str] = []
            for h in fts_hits:
                for sk in h["skills"]:
                    if sk not in skills:
                        skills.append(sk)
            elapsed_ms = (time.perf_counter() - start) * 1000
            return {
                "strategy": "fts5-bm25-fallback",
                "agents": agents,
                "skills": skills[:5],
                "mode": mode_info["mode"],
                "superpowers": mode_info["superpowers"],
                "reason": mode_info["reason"],
                "latency_ms": round(elapsed_ms, 3),
            }

        elapsed_ms = (time.perf_counter() - start) * 1000
        return {
            "strategy": "default-fallback",
            "agents": ["general"],
            "skills": ["clean-code"],
            "mode": mode_info["mode"],
            "superpowers": mode_info["superpowers"],
            "reason": mode_info["reason"],
            "latency_ms": round(elapsed_ms, 3),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Hybrid Keyword + FTS5 Agent Router")
    sub = parser.add_subparsers(dest="command")

    route_p = sub.add_parser("route", help="Route a user prompt")
    route_p.add_argument("prompt", help="User prompt text")
    route_p.add_argument("--workflow", help="Optional workflow name", default=None)
    route_p.add_argument("--json", action="store_true", help="Output JSON")

    sub.add_parser("rebuild", help="Force rebuild of the FTS5 agent index")
    sub.add_parser("benchmark", help="Run latency and routing benchmark")

    args = parser.parse_args()
    router = HybridRouter()

    if args.command == "rebuild":
        router._ensure_index(force=True)
        print(f"Rebuilt FTS5 router index with {len(router.agents_cache)} agents at {router.db_path}")
    elif args.command == "route":
        res = router.route(args.prompt, workflow=args.workflow)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"[{res['mode']}] Strategy={res['strategy']} | Agents={res['agents']} | Skills={res['skills']} | {res['latency_ms']} ms")
    elif args.command == "benchmark":
        samples = [
            "What is the purpose of workflow_engine.py?",
            "Build a Next.js dashboard with Tailwind CSS",
            "The checkout page feels sluggish and lags on scroll",
            "Fix 500 error crash in FastAPI login endpoint and check for SQL injection",
            "Design a multi-agent RAG pipeline architecture with PyTorch",
            "Rename variable foo to bar in utils.py",
        ]
        total_ms = 0.0
        for s in samples:
            r = router.route(s)
            total_ms += r["latency_ms"]
            print(f"[{r['mode']}] ({r['strategy']}, {r['latency_ms']} ms) -> {r['agents']} | {s}")
        print(f"Average latency: {round(total_ms / len(samples), 3)} ms across {len(samples)} prompts")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
