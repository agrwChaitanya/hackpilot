import json
from pathlib import Path
from hackpilot.models import Task, Spec


def build(task: Task, spec: Spec) -> str:
    """Build context string containing the goal, project contract (architecture, conventions, dependencies, OpenAPI contract), and current contents of task.files."""
    parts = []

    # 1. Task goal
    parts.append(f"Goal:\n{task.goal}")

    # 2. Project Contract (Architecture, Conventions, Dependencies, OpenAPI)
    contract_info = []
    contract_info.append(f"Summary: {spec.summary}")
    contract_info.append(f"Architecture:\n{spec.architecture}")
    if spec.conventions:
        contract_info.append("Conventions:\n" + "\n".join(f"- {c}" for c in spec.conventions))
    if spec.dependencies:
        contract_info.append("Dependencies:\n" + "\n".join(f"- {d}" for d in spec.dependencies))
    
    api_dict = spec.api_schemas if spec.api_schemas else spec.openapi
    if not api_dict:
        api_dict = {"paths": {}}
    openapi_str = json.dumps(api_dict, indent=2)
    contract_info.append(f"API Schema (OpenAPI):\n{openapi_str}")

    parts.append("Project Contract:\n" + "\n\n".join(contract_info))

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
