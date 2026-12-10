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


@patch("hackpilot.apply.subprocess.run")
def test_apply_rejects_symlink(mock_subprocess, sample_task, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    # Create a symlink or mock is_symlink
    with patch.object(Path, "is_symlink", return_value=True):
        reply = """
=== FILE: backend/main.py ===
symlink content
=== END ===
"""
        with pytest.raises(ValueError, match="Symlink"):
            apply.apply(reply, sample_task)


@patch("hackpilot.apply.rollback_git")
@patch("hackpilot.apply.subprocess.run")
def test_apply_rollback_on_error(mock_subprocess, mock_rollback, sample_task, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    # Unauthorized file should trigger exception and rollback
    reply = """
=== FILE: backend/unauthorized.py ===
bad
=== END ===
"""
    with pytest.raises(ValueError, match="File not allowed"):
        apply.apply(reply, sample_task)
    assert mock_rollback.called


@patch("hackpilot.apply.subprocess.run")
def test_rollback_git_resets_commit(mock_run, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    apply._checkpoint_commit_made = True
    apply.rollback_git()
    assert apply._checkpoint_commit_made is False
    # Verify subprocess.run was called for checkout, clean, and reset
    assert mock_run.called

