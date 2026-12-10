import pytest
from pathlib import Path
from hackpilot.models import Brief, Spec, Task
from hackpilot import prompts, context


def test_render_spec():
    brief = Brief(
        theme="Hackathon Theme",
        rules=["Rule 1"],
        criteria=["Criterion 1"],
        hours=12
    )
    rendered = prompts.render_spec(brief)
    assert "Hackathon Theme" in rendered
    assert "Rule 1" in rendered
    assert "Criterion 1" in rendered
    assert "12 hours" in rendered


def test_render_tasks():
    spec = Spec(
        summary="Spec Summary",
        features=["Feature 1"],
        openapi={"paths": {}}
    )
    rendered = prompts.render_tasks(spec)
    assert "Spec Summary" in rendered
    assert "Feature 1" in rendered


def test_render_task_frontend():
    task = Task(
        id="t-front",
        role="frontend",
        goal="Build React App",
        files=["frontend/src/App.tsx"],
        status="todo"
    )
    spec = Spec(summary="S", features=["f"], openapi={})
    ctx = context.build(task, spec)
    rendered = prompts.render_task(task, spec, ctx)
    assert "React" in rendered
    assert "Build React App" in rendered
    assert ctx in rendered


def test_render_task_backend():
    task = Task(
        id="t-back",
        role="backend",
        goal="Build FastAPI App",
        files=["backend/main.py"],
        status="todo"
    )
    spec = Spec(summary="S", features=["f"], openapi={})
    ctx = context.build(task, spec)
    rendered = prompts.render_task(task, spec, ctx)
    assert "FastAPI" in rendered
    assert "Build FastAPI App" in rendered
    assert ctx in rendered


def test_render_fix(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f = tmp_path / "backend" / "main.py"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("syntax error", encoding="utf-8")

    task = Task(
        id="t-fix",
        role="backend",
        goal="Fix bug",
        files=["backend/main.py"],
        status="failed",
        error="NameError"
    )
    rendered = prompts.render_fix(task, "NameError: name 'foo' is not defined")
    assert "NameError" in rendered
    assert "syntax error" in rendered
    assert "=== FILE: backend/main.py ===" in rendered
