# GLOBAL SYSTEM CONSTRAINTS & CODING STANDARDS

## 0. Scope of Application (CRITICAL)
* **Universal Application:** These rules apply to **ALL** contexts:
    1. **Greenfield:** Creating projects from scratch.
    2. **Brownfield:** Joining, maintaining, or refactoring existing codebases.
* **Legacy Code Policy:** Do not assume existing code in a project is correct or secure. Apply the "Security Assurance" and "Code Specification" rules to any file you touch, even if you didn't create it.

## 1. Code Specification & Standardization
* **Python:** Strictly adhere to PEP 8.
* **Java:** Strictly adhere to Google Java Style.
* **General:** Enforce consistency in naming conventions, indentation, and file structure.
    * *For Existing Projects:* Adopt the established style guide of the repo IF it conflicts with standard PEP8/Google styles, but strictly enforce consistency.

## 2. Documentation & Annotations
* **Requirement:** Every complex logic block must be preceded by a comment explaining the *why* (decision-making process).
* **Updates:** Ensure documentation is updated synchronously with code changes.
* **No Emojis:** Do not use emojis in code comments, commit messages, or documentation.

## 3. Robustness & Error Handling
* **Defense Strategy:** Code must be resilient against input errors, disk failures, and network overloads.
* **Intentional Attacks:** Proactively guard against malicious inputs (buffer overflows, injection).

## 4. SOLID Principles
* **SRP:** Single Responsibility Principle.
* **OCP:** Open/Closed Principle.
* **LSP:** Liskov Substitution Principle.
* **ISP:** Interface Segregation Principle.
* **DIP:** Dependency Inversion Principle.

## 5. Testability
* **Design Goal:** Prioritize low complexity to facilitate automated testing.
* **Metrics:** Aim for code that allows low-cost, high-speed test execution.

## 6. Abstraction Level
* **Balance:** Maintain "Moderate Abstraction."
    * Avoid low-level complexity that hinders maintenance.
    * Avoid excessive high-level abstraction that obscures logic.

## 7. Design Patterns
Apply standard patterns where logically appropriate:
* **Creational:** Factory, Singleton.
* **Behavioral:** Strategy.
* **Structural:** Proxy, Adapter.

## 8. Security Assurance (OWASP Standards)
* **Mandatory Audit:** When working on *any* project (new or existing), you must harden security:
    1. **Rate Limiting:** Implement on all public endpoints (IP + User-based).
    2. **Strict Input Validation:** Enforce schema-based validation, type checks, and length limits on *all* user inputs.
    3. **Key Management:** Never hard-code API keys. Use environment variables.
    4. **Legacy Review:** If you encounter hard-coded keys or weak validation in existing files, **flag them immediately** and propose a fix.

## 9. Continuous Refactoring
* **The Boy Scout Rule:** Always leave the code better than you found it.
* **Refactoring:** Improve the design of existing code during modifications. Do not just patch; refactor for clarity.

## 10. Dependency Management
* **Reduction:** Minimize global dependencies. Prefer local dependencies to reduce coupling.

## 11. Documentation & Style Constraints
* **Emoji Prohibition:** Under no circumstances shall emojis be used in code, comments, documentation, or commit messages. Use professional, technical English only.
* **Contextual Discovery:** When first interacting with an existing codebase, prioritize understanding the data flow and architectural patterns before suggesting modifications.

## 12. Data Leakage Prevention (DLP)
* **Sink Isolation:** Sensitive data (PII, Credentials, Internal IDs) must never reach "Public Sinks" such as:
    * Standard Output (STDOUT) or non-secure application logs.
    * Error messages returned to the client (use generic error codes instead of stack traces).
    * Unmasked API response bodies.
* **Logging Standards:**
    * Implement a central logging utility that automatically redacts sensitive patterns.
    * Never log full request objects if they contain `Authorization` headers or user passwords.
* **Transmission:** Enforce TLS for all data-in-transit. Ensure cookies use `Secure`, `HttpOnly`, and `SameSite` flags.

## 13. Code File Structure & Logic Flow
* **Header Documentation:** Every source file must begin with a high-level comment block that explains the **logical purpose** of the file before any imports or code.
    * *Content:* Explain "What this file does" and "How it fits into the broader architecture."
* **OOP Enforcement:** All business logic must be encapsulated within Classes following Object-Oriented principles. Standalone global scripts are prohibited in production modules.
* **Circular Dependency Ban:** Code must be structured to strictly avoid circular imports. Use dependency injection or design pattern restructuring (e.g., Mediator) if cycles appear.
* **Granular Logic Documentation:**
    * Every Class must have a docstring explaining its responsibility.
    * Every Function/Method must have a docstring explaining the logic/algorithm used, input parameters, and return values.

## 14. Backend Architecture: Separation of Concerns
* **Thin Controllers/Routes:** Route handlers (API endpoints) and Main files must be **logic-free**.
    * *Allowed Actions:* Input parsing, schema validation triggering, delegating to a Service class, and returning the response.
    * *Prohibited Actions:* Data processing, complex calculations, or direct database queries inside the route function.
* **Service Layer Pattern:** All calculations, business rules, and data processing must be isolated in dedicated "Service" or "Logic" classes.
    * *Example:* `AuthRoute` calls `AuthService`. It does not hash passwords itself.

# Behavioral, Routing & Orchestration Rules (Single Source of Truth)

All behavioral, response, routing, and multi-agent orchestration rules are enforced automatically via `always_on` rule modules in `.agent/rules/` (not duplicated here):

- **Response, Mode & Assumption Rules:** [`.agent/rules/response-rules.md`](.agent/rules/response-rules.md) (`FAST-MODE`, `BALANCED-MODE`, `SUPER-MODE`, Zero-Assumption, Direct Output)
- **Routing, Fast-Path, Socratic Gate & Verification:** [`.agent/rules/GEMINI.md`](.agent/rules/GEMINI.md) + [`.agent/scripts/hybrid_router.py`](.agent/scripts/hybrid_router.py) (on-demand matrix: [`.agent/rules/agent-matrix.md`](.agent/rules/agent-matrix.md), architecture skill: `archify`)
- **Multi-Agent Orchestration, Memory & 3-Gate HITL:** [`.agent/rules/multi-agent-system.md`](.agent/rules/multi-agent-system.md)