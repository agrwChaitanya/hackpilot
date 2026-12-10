from pathlib import Path
import pytest
from unittest.mock import patch, MagicMock
from hackpilot.models import Task
from hackpilot import apply


@pytest.fixture
def sample_task():
    return Task(
        id="task-1",
        role="backend",
        goal="Implement main.py",
        files=["backend/main.py", "backend/config.py"],
        status="todo"
    )


@patch("hackpilot.apply.subprocess.run")
def test_apply_success(mock_subprocess, sample_task, tmp_path):
    reply = """
=== FILE: backend/main.py ===
from fastapi import FastAPI
app = FastAPI()
=== END ===

=== FILE: backend/config.py ===
DEBUG = True
=== END ===
"""
    # Use tmp_path context or let it write relative to current dir
    # To be safe with file writing during tests, let's change directory or mock Path.write_text
    # Or test with tmp_path by modifying task.files to use tmp_path / relative paths.
    # Actually, let's test writing real files in a temp directory or mock Path.write_text / Path.mkdir.
    pass


@patch("hackpilot.apply.subprocess.run")
def test_apply_writes_files_and_commits(mock_subprocess, sample_task, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    reply = """
=== FILE: backend/main.py ===
print("hello main")
=== END ===
"""
    written = apply.apply(reply, sample_task)
    assert written == ["backend/main.py"]
    
    main_file = tmp_path / "backend" / "main.py"
    assert main_file.exists()
    assert main_file.read_text(encoding="utf-8") == 'print("hello main")'
    
    # Verify subprocess.run was called for git add / commit
    assert mock_subprocess.called


@patch("hackpilot.apply.subprocess.run")
def test_apply_rejects_absolute_path(mock_subprocess, sample_task, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    reply = """
=== FILE: /etc/passwd ===
root:x:0:0:root
=== END ===
"""
    with pytest.raises(ValueError, match="Absolute path not allowed"):
        apply.apply(reply, sample_task)


@patch("hackpilot.apply.subprocess.run")
def test_apply_rejects_drive_absolute_path(mock_subprocess, sample_task, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    reply = """
=== FILE: C:/Windows/system.ini ===
contents
=== END ===
"""
    with pytest.raises(ValueError, match="Absolute path not allowed"):
        apply.apply(reply, sample_task)


@patch("hackpilot.apply.subprocess.run")
def test_apply_rejects_directory_traversal(mock_subprocess, sample_task, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    reply = """
=== FILE: backend/../secret.txt ===
secret
=== END ===
"""
    with pytest.raises(ValueError, match="Directory traversal"):
        apply.apply(reply, sample_task)


@patch("hackpilot.apply.subprocess.run")
def test_apply_rejects_file_not_in_task(mock_subprocess, sample_task, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    reply = """
=== FILE: backend/unauthorized.py ===
hacked
=== END ===
"""
    with pytest.raises(ValueError, match="File not allowed"):
        apply.apply(reply, sample_task)
