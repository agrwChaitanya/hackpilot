from pathlib import Path
import re
import subprocess
from hackpilot.models import Task


_checkpoint_commit_made = False


def _git_checkpoint(task_id: str) -> None:
    """Run git add and git commit as a checkpoint before applying changes."""
    global _checkpoint_commit_made
    _checkpoint_commit_made = False
    try:
        subprocess.run(["git", "add", "-A"], check=False, capture_output=True)
        res = subprocess.run(["git", "diff", "--cached", "--quiet"], capture_output=True)
        if res.returncode != 0:
            subprocess.run(
                ["git", "commit", "-m", f"hackpilot: checkpoint before applying task {task_id}"],
                check=True,
                capture_output=True,
            )
            _checkpoint_commit_made = True
    except Exception:
        pass


def rollback_git() -> None:
    """Roll back uncommitted or failed changes to last checkpoint and remove checkpoint commit if made."""
    global _checkpoint_commit_made
    try:
        subprocess.run(["git", "checkout", "."], check=False, capture_output=True)
        subprocess.run(["git", "clean", "-fd"], check=False, capture_output=True)
        if _checkpoint_commit_made:
            subprocess.run(["git", "reset", "--mixed", "HEAD~1"], check=False, capture_output=True)
            _checkpoint_commit_made = False
    except Exception:
        pass


def apply(reply: str, task: Task) -> list[str]:
    """Parse FILE blocks from reply, validate paths with symlink and workspace checks, git checkpoint, and write files."""
    _git_checkpoint(task.id)

    pattern = re.compile(
        r"=== FILE:\s*([^\n]+?)\s*===\s*\n?([\s\S]*?)(?:=== END ===)",
        re.IGNORECASE,
    )

    matches = pattern.findall(reply)
    if not matches:
        pattern_fallback = re.compile(
            r"=== FILE:\s*([^\n]+?)\s*===\s*\n?([\s\S]*)"
        )
        matches = pattern_fallback.findall(reply)

    written_files = []
    allowed_files = {Path(f).as_posix() for f in task.files}
    cwd_resolved = Path.cwd().resolve()

    try:
        for file_path_str, content in matches:
            file_path_str = file_path_str.strip()

            # 1. Reject absolute paths or drive letters
            path_obj = Path(file_path_str)
            if (
                path_obj.is_absolute()
                or file_path_str.startswith("/")
                or file_path_str.startswith("\\")
                or re.match(r"^[a-zA-Z]:", file_path_str)
            ):
                raise ValueError(f"Absolute path not allowed: {file_path_str}")

            # 2. Reject ".." directory traversal
            if ".." in path_obj.parts or any(p == ".." for p in path_obj.parts):
                raise ValueError(f"Directory traversal ('..') not allowed: {file_path_str}")

            # 3. Symlink protection
            if path_obj.is_symlink() or any(p.is_symlink() for p in path_obj.parents if p.exists()):
                raise ValueError(f"Symlinks are not allowed: {file_path_str}")

            # 4. Workspace boundary check
            try:
                full_path = (cwd_resolved / path_obj).resolve()
                if not full_path.is_relative_to(cwd_resolved):
                    raise ValueError(f"Path outside workspace boundary: {file_path_str}")
            except Exception as e:
                raise ValueError(f"Invalid path {file_path_str}: {e}")

            # 5. Reject files not in task.files
            normalized_path = path_obj.as_posix()
            if normalized_path not in allowed_files:
                raise ValueError(f"File not allowed for task {task.id}: {file_path_str}. Allowed: {task.files}")

            # Clean up optional markdown code block wrapper
            content = content.strip()
            if content.startswith("```"):
                lines = content.splitlines()
                if len(lines) >= 2 and lines[-1].strip() == "```":
                    content = "\n".join(lines[1:-1])

            target_path = Path(file_path_str)
            if target_path.is_symlink():
                raise ValueError(f"Target is a symlink: {file_path_str}")
            
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(content, encoding="utf-8")
            written_files.append(file_path_str)

        return written_files
    except Exception as e:
        rollback_git()
        raise e
