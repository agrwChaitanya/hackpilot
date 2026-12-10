import pytest
from pathlib import Path
from hackpilot.models import Task, Spec
from hackpilot import context


def test_build_context_basic():
    task = Task(
        id="t1",
        role="backend",
        goal="Implement user login endpoint",
        files=["backend/main.py"],
        status="todo"
    )
    spec = Spec(
        summary="Test Spec",
        features=["login"],
        openapi={"paths": {"/login": {"post": {"summary": "Login"}}}}
    )
    
    result = context.build(task, spec)
    
    assert "Implement user login endpoint" in result
    assert "/login" in result
    assert "backend/main.py" in result


def test_build_context_with_existing_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    
    f = tmp_path / "backend" / "main.py"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("print('hello')", encoding="utf-8")
    
    task = Task(
        id="t2",
        role="backend",
        goal="Update main app",
        files=["backend/main.py"],
        status="todo"
    )
    spec = Spec(
        summary="Test Spec",
        features=["update"],
        openapi={"paths": {}}
    )
    
    result = context.build(task, spec)
    
    assert "Update main app" in result
    assert "print('hello')" in result
    assert "=== FILE: backend/main.py ===" in result
    assert "=== END ===" in result
