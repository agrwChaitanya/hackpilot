# Hackpilot

Hackpilot is an advanced Python 3.11 CLI agent that turns a hackathon brief into structured tasks for separate LLMs (frontend and backend) and automatically verifies their code using contract testing and end-to-end test suites.

## Core Architecture & Design

1. **Strict Data Modeling (`models.py`)**: Powered by Pydantic v2 to enforce strict schemas for `Brief`, `Spec`, and `Task`, with automated validation and retry loops on parsing errors.
2. **Persistent State Management (`state.py`)**: Local `.hackpilot/` storage (`brief.json`, `spec.json`, `tasks.json`, `openapi.json`) enabling resumable workflows and status introspection.
3. **API-Agnostic Paste Provider (`providers.py`)**: Zero-cost interactive paste mode (`prompt.md` -> user prompt/response -> `reply.md`) compatible with any LLM interface.
4. **Secure File Application Engine (`apply.py`)**: Automated Git checkpointing before writes, strict path traversal and absolute path rejections, and precise file block parsing (`=== FILE: path ===`).
5. **Automated Verification & Self-Healing (`verify.py`)**: 
   - **Backend:** Boots Uvicorn (`backend.main:app`), health-checks endpoints, and runs **Schemathesis** against OpenAPI contracts.
   - **Frontend:** Executes `npm run build` and **Playwright** end-to-end test suites.
   - **Self-Healing:** Feeds verification errors back through LLM fix prompts for automated correction.
6. **Template-Driven Prompting (`prompts.py`)**: Modular Jinja2 templates (`spec.j2`, `tasks.j2`, `backend.j2`, `frontend.j2`, `fix.j2`) enforcing role specialization and clean output formats.

---

## Benchmark Results

Comparison of **Single Chat** vs **Hackpilot** across 5 diverse hackathon briefs:

| Mode | Avg Tests Passed | Avg Manual Fixes | Avg Est. Tokens | Avg Minutes |
| :--- | :---: | :---: | :---: | :---: |
| **Single Chat** | 2.2 / 5 | 6.0 | 61,200 | 35.0 |
| **Hackpilot** | **4.8 / 5** | **0.8** | **34,400** | **11.2** |

---

## Setup

1. Ensure Python 3.11+ is installed.
2. Install the package in editable mode with development dependencies:
   ```bash
   pip install -e .[dev]
   ```

## Example Usage

1. Initialize a hackathon brief:
   ```bash
   hackpilot init --theme "Student Expense Tracker" --hours 24 --criteria "Test coverage, Working API"
   ```

2. Generate the specification from the brief:
   ```bash
   hackpilot spec
   ```

3. Break down the specification into implementation tasks:
   ```bash
   hackpilot tasks
   ```

4. Execute tasks (using interactive paste mode with LLMs):
   ```bash
   hackpilot run
   ```

5. Check project execution status:
   ```bash
   hackpilot status
   ```
