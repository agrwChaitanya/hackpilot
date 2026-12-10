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
    mock_ask.return_value = '```json\n{"summary": "Test Spec", "features": ["feat1"], "openapi": {"paths": {"/api": {"get": {}}}}}\n```'
    brief = Brief(theme="AI", rules=["No drugs"], criteria=["Works"], hours=24)
    spec = planner.make_spec(brief)
    assert spec.summary == "Test Spec"
    assert spec.features == ["feat1"]
    assert mock_ask.call_count == 1


@patch("hackpilot.providers.ask")
def test_make_spec_retry_on_vacuous_or_invalid_json(mock_ask):
    # First call vacuous OpenAPI, second call valid OpenAPI
    mock_ask.side_effect = [
        '{"summary": "Vacuous", "features": ["feat1"], "openapi": {}}',
        '{"summary": "Retry Spec", "features": ["feat1"], "openapi": {"paths": {"/api": {"get": {}}}}}'
    ]
    brief = Brief(theme="AI", rules=[], criteria=["Works"], hours=12)
    spec = planner.make_spec(brief)
    assert spec.summary == "Retry Spec"
    assert mock_ask.call_count == 2


@patch("hackpilot.providers.ask")
def test_make_tasks_success(mock_ask):
    mock_ask.return_value = '[{"id": "t1", "role": "backend", "goal": "Build API", "files": ["backend/main.py"], "dependencies": [], "status": "todo", "error": null}]'
    spec = Spec(summary="Test", features=["feat1"], openapi={"paths": {"/api": {"get": {}}}})
    tasks = planner.make_tasks(spec)
    assert len(tasks) == 1
    assert tasks[0].id == "t1"
    assert tasks[0].role == "backend"
    assert mock_ask.call_count == 1


@patch("hackpilot.providers.ask")
def test_make_tasks_retry(mock_ask):
    mock_ask.side_effect = [
        'not a list',
        '[{"id": "t2", "role": "frontend", "goal": "UI", "files": ["frontend/App.tsx"], "dependencies": ["t1"], "status": "todo", "error": null}]'
    ]
    spec = Spec(summary="Test", features=["feat1"], openapi={"paths": {"/api": {"get": {}}}})
    tasks = planner.make_tasks(spec)
    assert len(tasks) == 1
    assert tasks[0].id == "t2"
    assert mock_ask.call_count == 2


def test_sort_tasks_topological():
    t1 = Task(id="t1", role="backend", goal="g1", files=["b.py"], dependencies=[])
    t2 = Task(id="t2", role="frontend", goal="g2", files=["f.tsx"], dependencies=["t1"])
    t3 = Task(id="t3", role="backend", goal="g3", files=["c.py"], dependencies=["t2"])
    
    sorted_tasks = planner.sort_tasks([t3, t1, t2])
    assert [t.id for t in sorted_tasks] == ["t1", "t2", "t3"]


def test_sort_tasks_circular():
    t1 = Task(id="t1", role="backend", goal="g1", files=["b.py"], dependencies=["t2"])
    t2 = Task(id="t2", role="frontend", goal="g2", files=["f.tsx"], dependencies=["t1"])
    
    with pytest.raises(ValueError, match="Circular dependency"):
        planner.sort_tasks([t1, t2])
