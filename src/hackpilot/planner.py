import json
import re
from typing import List, Any
from hackpilot.models import Brief, Spec, Task
from hackpilot import providers, prompts


def _extract_json(text: str) -> str:
    """Extract JSON string from markdown code block if present, or return text."""
    text = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    return text


def make_spec(brief: Brief) -> Spec:
    """Generate a Spec from a Brief using providers.ask, validating and retrying once on error."""
    prompt = prompts.render_spec(brief)
    raw_reply = providers.ask(prompt)
    cleaned = _extract_json(raw_reply)

    try:
        return Spec.model_validate_json(cleaned)
    except (json.JSONDecodeError, ValueError) as e:
        retry_prompt = f"""Your previous response failed validation with the following error:
{e}

Previous response:
{raw_reply}

Please correct the error and return ONLY valid JSON matching the Spec model schema:
{{
  "summary": "...",
  "features": ["..."],
  "openapi": {{}}
}}
"""
        raw_retry = providers.ask(retry_prompt)
        cleaned_retry = _extract_json(raw_retry)
        return Spec.model_validate_json(cleaned_retry)


def make_tasks(spec: Spec) -> list[Task]:
    """Generate a list of Tasks from a Spec using providers.ask, validating and retrying once on error."""
    prompt = prompts.render_tasks(spec)
    raw_reply = providers.ask(prompt)
    cleaned = _extract_json(raw_reply)

    try:
        data = json.loads(cleaned)
        if not isinstance(data, list):
            raise ValueError("Response must be a JSON array of tasks.")
        return [Task.model_validate(item) for item in data]
    except (json.JSONDecodeError, ValueError) as e:
        retry_prompt = f"""Your previous response failed validation with the following error:
{e}

Previous response:
{raw_reply}

Please correct the error and return ONLY a valid JSON array of tasks matching the Task model schema:
[
  {{
    "id": "...",
    "role": "frontend" or "backend",
    "goal": "...",
    "files": ["..."],
    "status": "todo",
    "error": null
  }}
]
"""
        raw_retry = providers.ask(retry_prompt)
        cleaned_retry = _extract_json(raw_retry)
        data = json.loads(cleaned_retry)
        if not isinstance(data, list):
            raise ValueError("Response must be a JSON array of tasks.")
        return [Task.model_validate(item) for item in data]
