from pathlib import Path
import re
import subprocess
from hackpilot.models import Task


def _git_commit(task_id: str) -> None:
    """Run git add and git commit before applying changes."""
    try:
        subprocess.run(["git", "add", "-A"], check=False, capture_output=True)
        res = subprocess.run(["git", "diff", "--cached", "--quiet"], capture_output=True)
        if res.returncode != 0:
            subprocess.run(
                ["git", "commit", "-m", f"hackpilot: checkpoint before applying task {task_id}"],
                check=True,
                capture_output=True,
            )
    except Exception:
        pass


def apply(reply: str, task: Task) -> list[str]:
    """Parse FILE blocks from reply, validate paths against task.files, git commit, and write files."""
    _git_commit(task.id)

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

    for file_path_str, content in matches:
        file_path_str = file_path_str.strip()

        # 1. Reject absolute paths
        path_obj = Path(file_path_str)
        if (
            path_obj.is_absolute()
            or file_path_str.startswith("/")
            or file_path_str.startswith("\\")
            or re.match(r"^[a-zA-Z]:", file_path_str)
        ):
            raise ValueError(f"Absolute path not allowed: {file_path_str}")

        # 2. Reject ".."
        if ".." in path_obj.parts or any(p == ".." for p in path_obj.parts):
            raise ValueError(f"Directory traversal ('..') not allowed: {file_path_str}")

        # 3. Reject files not in task.files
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
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(content, encoding="utf-8")
        written_files.append(file_path_str)

    return written_files
