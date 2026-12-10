import json
from pathlib import Path
from hackpilot.models import Task, Spec


def build(task: Task, spec: Spec) -> str:
    """Build context string containing the goal, OpenAPI contract, and current contents of task.files."""
    parts = []

    # 1. Task goal
    parts.append(f"Goal:\n{task.goal}")

    # 2. OpenAPI contract
    openapi_str = json.dumps(spec.openapi, indent=2) if spec.openapi else "{}"
    parts.append(f"OpenAPI Contract:\n{openapi_str}")

    # 3. Current contents of task files
    if task.files:
        files_section = ["Current Files:"]
        for file_path in task.files:
            path = Path(file_path)
            if path.exists():
                content = path.read_text(encoding="utf-8")
            else:
                content = ""
            files_section.append(f"=== FILE: {file_path} ===\n{content}\n=== END ===")
        parts.append("\n\n".join(files_section))

    return "\n\n".join(parts)
