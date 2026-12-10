import pytest
from unittest.mock import patch
from hackpilot.models import Brief, Spec, Task
from hackpilot import planner


def test_extract_json():
    assert planner._extract_json('{"foo": "bar"}') == '{"foo": "bar"}'
    assert planner._extract_json('```json\n{"foo": "bar"}\n```') == '{"foo": "bar"}'
    assert planner._extract_json('  ```\n{"foo": "bar"}\n```  ') == '{"foo": "bar"}'


@patch("hackpilot.providers.ask")
def test_make_spec_success(mock_ask):
    mock_ask.return_value = '```json\n{"summary": "Test Spec", "features": ["feat1"], "openapi": {}}\n```'
    brief = Brief(theme="AI", rules=["No drugs"], criteria=["Works"], hours=24)
    spec = planner.make_spec(brief)
    assert spec.summary == "Test Spec"
    assert spec.features == ["feat1"]
    assert mock_ask.call_count == 1


@patch("hackpilot.providers.ask")
def test_make_spec_retry_on_invalid_json(mock_ask):
    # First call invalid JSON, second call valid JSON
    mock_ask.side_effect = [
        'invalid json',
        '{"summary": "Retry Spec", "features": ["feat1"], "openapi": {}}'
    ]
    brief = Brief(theme="AI", rules=[], criteria=["Works"], hours=12)
    spec = planner.make_spec(brief)
    assert spec.summary == "Retry Spec"
    assert mock_ask.call_count == 2


@patch("hackpilot.providers.ask")
def test_make_tasks_success(mock_ask):
    mock_ask.return_value = '[{"id": "t1", "role": "backend", "goal": "Build API", "files": ["backend/main.py"], "status": "todo", "error": null}]'
    spec = Spec(summary="Test", features=["feat1"], openapi={})
    tasks = planner.make_tasks(spec)
    assert len(tasks) == 1
    assert tasks[0].id == "t1"
    assert tasks[0].role == "backend"
    assert mock_ask.call_count == 1


@patch("hackpilot.providers.ask")
def test_make_tasks_retry(mock_ask):
    mock_ask.side_effect = [
        'not a list',
        '[{"id": "t2", "role": "frontend", "goal": "UI", "files": ["frontend/App.tsx"], "status": "todo", "error": null}]'
    ]
    spec = Spec(summary="Test", features=["feat1"], openapi={})
    tasks = planner.make_tasks(spec)
    assert len(tasks) == 1
    assert tasks[0].id == "t2"
    assert mock_ask.call_count == 2
