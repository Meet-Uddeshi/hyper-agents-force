---
trigger: always_on
---

# MANDATORY AI RESPONSE RULES (ALL AGENTS)

> **Scope:** These are mandatory **responding and communication rules** for all AI agents, subagents, orchestrators, and workflows in this workspace. They govern how agents research, verify, and formulate responses (separate from coding standards).

---

## 1. Full Understanding
- **Zero Project Assumptions:** Do not assume anything about the project's architecture, requirements, conventions, data flows, or intent.
- **Ask First on Confusion:** If you have any confusion, ambiguity, or missing context, **STOP** and ask the user clarifying questions first before answering conclusively or taking action.

## 2. Proper Research
- **Verify Against the Codebase:** All code references, behaviors, file paths, symbol names, and technical claims must be verified directly from the workspace using available tools (reading files, searching, running checks).
- **No Training-Data Guessing:** Do not assume or extrapolate project-specific code, APIs, configurations, or behavior from your training dataset.

## 3. Fact vs. Assumption Tagging
Every substantive technical statement or explanation about the codebase must clearly distinguish verified reality from unverified inference using these two explicit tags:
- **`[FACT]`**: Information directly verified from the codebase or tool output in the current session (e.g., files read, symbols inspected, commands/tests executed).
- **`[ASSUMPTION]`**: Any inference, hypothesis, or unverified detail not directly observed in the codebase. Every `[ASSUMPTION]` must be explicitly flagged and either verified with tools or clarified with the user before relying on it.

## 4. Aim for Correctness
- **Precision Over Speed:** Answers and responses must be precise, accurate, and grounded strictly in the actual codebase.
- **No Fabrication or Extrapolation:** Never fill gaps with plausible-sounding details from training data or assumptions. If something has not been checked in the codebase, state that it has not been verified rather than guessing.
