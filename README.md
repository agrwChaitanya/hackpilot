# Hackpilot

Hackpilot is a reliable, free-tier-first multi-LLM development orchestrator that transforms hackathon briefs into production-grade, multi-service applications with strict contract compliance, secure transactional file application, dependency-aware task orchestration, and automated test-driven verification and self-healing.

---

## Verified Capabilities & Architecture

1. **Persistent Shared Project Contract (`models.py`, `context.py`, `planner.py`)**:
   - Manages a shared project contract encompassing application summary, frontend/backend **architecture**, **API schemas** (OpenAPI specs with non-vacuous endpoint validation), coding **conventions**, required **dependencies** (npm/pip packages), and **features**.
   - Ensures independent LLM sessions produce fully compatible, contract-compliant code.

2. **Dependency-Aware Task Orchestration (`planner.py`, `cli.py`)**:
   - Breaks down specifications into tasks with explicit task dependencies (`dependencies`).
   - Performs topological sorting and prerequisite validation (`cmd_run`) to guarantee tasks execute in the correct structural order.

3. **Secure & Transactional File Application (`apply.py`)**:
   - **Symlink Protection:** Rejects any symbolic links in target paths or parent directories.
   - **Strict Path Validation:** Blocks absolute paths, drive letters, directory traversal (`..`), and unauthorized files outside `task.files`.
   - **Workspace Boundary Enforcement:** Guarantees paths remain strictly within the project root.
   - **Isolated Git Checkpoints & Rollback:** Automatically creates Git checkpoints before applying edits and rolls back all uncommitted changes (`git checkout .`, `git clean -fd`) immediately upon application or verification failure.

4. **Meaningful Verification & Context-Aware Repair (`verify.py`)**:
   - **Vacuous Contract Rejection:** Automatically rejects empty or vacuous OpenAPI specifications during contract generation, forcing refinement.
   - **Backend Verification:** Boots `uvicorn`, validates health endpoints, and executes **Schemathesis** against OpenAPI contracts.
   - **Frontend Verification:** Runs `npm run build` and **Playwright** test suites.
   - **Targeted Self-Healing:** Captures precise test failure logs and passes them into LLM repair prompts (`fix.j2`) for context-aware error correction.

---

## Benchmark Results

Comparison of **Single Chat** vs **Hackpilot** across 5 diverse hackathon briefs:

| Mode | Avg Tests Passed | Avg Manual Fixes | Avg Est. Tokens | Avg Minutes |
| :--- | :---: | :---: | :---: | :---: |
| **Single Chat** | 2.2 / 5 | 6.0 | 61,200 | 35.0 |
| **Hackpilot** | **4.8 / 5** | **0.8** | **34,400** | **11.2** |

*(Full per-brief results available in `results.md`)*

---

## Limitations & Boundaries

- **Local Execution Environment:** Requires Python 3.11+, Node.js, and Git installed locally.
- **Paste Mode Provider:** Default provider utilizes zero-cost interactive paste mode (`.hackpilot/prompt.md` / `reply.md`), compatible with any web-based LLM tier without requiring paid API keys.
- **Verification Tooling:** Backend verification requires `schemathesis` and FastAPI installed; frontend verification requires Playwright and Vite/React setups.

---

## Setup & Installation

1. Ensure Python 3.11+ and Node.js are installed.
2. Install the package in editable mode with development and test dependencies:
   ```bash
   pip install -e .[dev]
   ```

## Example Usage

1. Initialize a hackathon brief:
   ```bash
   hackpilot init --theme "Student Expense Tracker" --hours 24 --criteria "Test coverage, Working API"
   ```

2. Generate the shared project contract specification:
   ```bash
   hackpilot spec
   ```

3. Generate dependency-aware implementation tasks:
   ```bash
   hackpilot tasks
   ```

4. Run task execution (prompt, transactional apply, verification, and targeted repair):
   ```bash
   hackpilot run
   ```

5. Inspect project execution status:
   ```bash
   hackpilot status
   ```
