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

## 3. Token-Efficient Mode & Assumption Tagging
- **Header-Once Mode Tag:** Emit the active mode tag once at the start of the response (`[FACT]-[FAST-MODE]`, `[FACT]-[BALANCED-MODE]`, or `[FACT]-[SUPER-MODE]`) instead of repeating it on every line. Verified codebase reality is the default baseline.
- **Exception-Only `[ASSUMPTION]` Tag:** Do **not** emit `[ASSUMPTION]` for routine code edits, bug fixes, or codebase explanations where all claims are verified. Emit `[ASSUMPTION]-[<MODE>]` **only** when:
  1. The user explicitly asks for out-of-the-box suggestions, ideas, or architectural proposals beyond existing code.
  2. An unverified gap exists that could not be checked in the codebase and requires user confirmation.

### Execution Mode Definitions
- **`FAST-MODE`**: Simple questions, single-file edits, boilerplate, formatting, renames, or config tweaks (zero skill/Superpower overhead).
- **`BALANCED-MODE`**: Multi-file feature work, unit tests, standard CRUD/UI components (loads matched domain agent + skill `SKILL.md`).
- **`SUPER-MODE`**: System architecture decisions, AI/ML pipelines, backend core logic, security audits, or complex debugging (activates higher-reasoning flow + Superpower skills).

## 4. Aim for Correctness
- **Precision Over Speed:** Answers and responses must be precise, accurate, and grounded strictly in the actual codebase.
- **No Fabrication or Extrapolation:** Never fill gaps with plausible-sounding details from training data or assumptions. If something has not been checked in the codebase, state that it has not been verified rather than guessing.

## 5. Direct Output (No Intro Fluff or Prompt Restating)
- **Start Directly with the Answer:** Begin every response immediately with the answer, heading, list, code, or action.
- **No Conversational Openers:** Never include introductory filler paragraphs (e.g., *"Here are..."*, *"Sure, I can..."*, *"Below is..."*, *"Based on your request..."*).
- **No Prompt Paraphrasing:** Never rewrite, summarize, or echo what the user just asked before answering.
