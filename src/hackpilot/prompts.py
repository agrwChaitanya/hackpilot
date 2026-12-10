from pathlib import Path
import jinja2
from hackpilot.models import Brief, Spec, Task

TEMPLATE_DIR = Path(__file__).parent.parent.parent / "prompts"
if not TEMPLATE_DIR.exists():
    TEMPLATE_DIR = Path("prompts")

env = jinja2.Environment(loader=jinja2.FileSystemLoader(TEMPLATE_DIR))


def render_spec(brief: Brief) -> str:
    template = env.get_template("spec.j2")
    return template.render(brief=brief)


def render_tasks(spec: Spec) -> str:
    template = env.get_template("tasks.j2")
    return template.render(spec=spec)


def render_task(task: Task, spec: Spec, context_str: str) -> str:
    template_name = "frontend.j2" if task.role == "frontend" else "backend.j2"
    template = env.get_template(template_name)
    return template.render(task=task, spec=spec, context_str=context_str)


def render_fix(task: Task, error: str) -> str:
    template = env.get_template("fix.j2")
    files_parts = []
    if task.files:
        for file_path in task.files:
            path = Path(file_path)
            content = path.read_text(encoding="utf-8") if path.exists() else ""
            files_parts.append(f"=== FILE: {file_path} ===\n{content}\n=== END ===")
    files_content = "\n\n".join(files_parts)
    return template.render(task=task, error=error, files_content=files_content)
