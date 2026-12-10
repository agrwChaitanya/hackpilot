from pathlib import Path
from typing import Any, Optional, Type, TypeVar
from pydantic import BaseModel
from hackpilot.models import Task

T = TypeVar("T", bound=BaseModel)

STATE_DIR = Path(".hackpilot")


def _ensure_dir() -> Path:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    return STATE_DIR


def save(name: str, obj: BaseModel | Any) -> None:
    """Save a Pydantic model or serializable object to .hackpilot/<name>.json."""
    d = _ensure_dir()
    file_path = d / f"{name}.json"
    if isinstance(obj, BaseModel):
        content = obj.model_dump_json(indent=2)
    else:
        import json
        content = json.dumps(obj, indent=2)
    file_path.write_text(content, encoding="utf-8")


def load(name: str, model: Type[T]) -> Optional[T]:
    """Load a Pydantic model from .hackpilot/<name>.json if it exists."""
    file_path = STATE_DIR / f"{name}.json"
    if not file_path.exists():
        return None
    content = file_path.read_text(encoding="utf-8")
    return model.model_validate_json(content)


def load_tasks() -> list[Task]:
    """Load list of Task objects from .hackpilot/tasks.json."""
    file_path = STATE_DIR / "tasks.json"
    if not file_path.exists():
        return []
    import json
    data = json.loads(file_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        return []
    return [Task.model_validate(item) for item in data]


def save_tasks(tasks: list[Task]) -> None:
    """Save list of Task objects to .hackpilot/tasks.json."""
    d = _ensure_dir()
    file_path = d / "tasks.json"
    data = [t.model_dump() for t in tasks]
    import json
    file_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
