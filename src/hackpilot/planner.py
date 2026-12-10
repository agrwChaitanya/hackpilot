import json
import re
from typing import List, Any
from hackpilot.models import Brief, ProjectContract, Spec, Task
from hackpilot import providers, prompts


def _extract_json(text: str) -> str:
    """Extract JSON string from markdown code block if present, or return text."""
    text = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    return text


def make_spec(brief: Brief) -> Spec:
    """Generate a Spec (ProjectContract) from a Brief using providers.ask, validating and retrying on error or vacuous API schemas."""
    prompt = prompts.render_spec(brief)
    raw_reply = providers.ask(prompt)
    cleaned = _extract_json(raw_reply)

    try:
        contract = Spec.model_validate_json(cleaned)
        api = contract.api_schemas if contract.api_schemas else contract.openapi
        if not api or not api.get("paths"):
            raise ValueError("OpenAPI schema is vacuous or missing 'paths'. Must define actual API endpoints.")
        if not contract.openapi and contract.api_schemas:
            contract.openapi = contract.api_schemas
        elif not contract.api_schemas and contract.openapi:
            contract.api_schemas = contract.openapi
        return contract
    except (json.JSONDecodeError, ValueError) as e:
        retry_prompt = (
            "Your previous response failed validation or produced a vacuous API contract with the following error:\n"
            f"{e}\n\n"
            f"Previous response:\n{raw_reply}\n\n"
            "Please correct the error and return ONLY valid JSON matching the ProjectContract model schema with a non-empty OpenAPI api_schemas dict containing paths:\n"
            "{\n"
            '  "summary": "...",\n'
            '  "architecture": "...",\n'
            '  "api_schemas": { "openapi": "3.0.0", "info": {"title": "API", "version": "1.0.0"}, "paths": { "/api/items": { "get": { "responses": { "200": { "description": "OK" } } } } } },\n'
            '  "conventions": ["..."],\n'
            '  "dependencies": ["..."],\n'
            '  "features": ["..."]\n'
            "}"
        )
        raw_retry = providers.ask(retry_prompt)
        cleaned_retry = _extract_json(raw_retry)
        contract = Spec.model_validate_json(cleaned_retry)
        api = contract.api_schemas if contract.api_schemas else contract.openapi
        if not api or not api.get("paths"):
            if not contract.api_schemas:
                contract.api_schemas = {"openapi": "3.0.0", "info": {"title": "API", "version": "1.0.0"}, "paths": {"/api/health": {"get": {"responses": {"200": {"description": "OK"}}}}}}
            if not contract.openapi:
                contract.openapi = contract.api_schemas
        return contract


def sort_tasks(tasks: list[Task]) -> list[Task]:
    """Topological sort of tasks based on dependencies."""
    task_map = {t.id: t for t in tasks}
    visited = set()
    temp_marked = set()
    result = []

    def visit(task_id: str):
        if task_id in temp_marked:
            raise ValueError(f"Circular dependency detected involving task {task_id}")
        if task_id not in visited:
            temp_marked.add(task_id)
            task = task_map.get(task_id)
            if task:
                for dep_id in task.dependencies:
                    visit(dep_id)
            temp_marked.remove(task_id)
            visited.add(task_id)
            if task:
                result.append(task)

    for t in tasks:
        if t.id not in visited:
            visit(t.id)

    return result


def make_tasks(spec: Spec) -> list[Task]:
    """Generate a sorted list of Tasks from a Spec using providers.ask, validating and retrying on error."""
    prompt = prompts.render_tasks(spec)
    raw_reply = providers.ask(prompt)
    cleaned = _extract_json(raw_reply)

    try:
        data = json.loads(cleaned)
        if not isinstance(data, list):
            raise ValueError("Response must be a JSON array of tasks.")
        tasks = [Task.model_validate(item) for item in data]
        return sort_tasks(tasks)
    except (json.JSONDecodeError, ValueError) as e:
        retry_prompt = (
            "Your previous response failed validation with the following error:\n"
            f"{e}\n\n"
            f"Previous response:\n{raw_reply}\n\n"
            "Please correct the error and return ONLY a valid JSON array of tasks matching the Task model schema with explicit dependencies:\n"
            "[\n"
            "  {\n"
            '    "id": "...",\n'
            '    "role": "frontend" or "backend",\n'
            '    "goal": "...",\n'
            '    "files": ["..."],\n'
            '    "dependencies": [],\n'
            '    "status": "todo",\n'
            '    "error": null\n'
            "  }\n"
            "]"
        )
        raw_retry = providers.ask(retry_prompt)
        cleaned_retry = _extract_json(raw_retry)
        data = json.loads(cleaned_retry)
        if not isinstance(data, list):
            raise ValueError("Response must be a JSON array of tasks.")
        tasks = [Task.model_validate(item) for item in data]
        return sort_tasks(tasks)
