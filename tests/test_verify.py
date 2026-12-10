import pytest
from unittest.mock import patch, MagicMock
from hackpilot.models import Task, Spec
from hackpilot import verify


def test_trim_error():
    long_text = "\n".join([f"line {i}" for i in range(100)])
    trimmed = verify._trim_error(long_text)
    lines = trimmed.splitlines()
    assert len(lines) == 50
    assert lines[0] == "line 50"
    assert lines[-1] == "line 99"


def test_trim_error_short():
    short_text = "error 1\nerror 2"
    assert verify._trim_error(short_text) == short_text
    assert verify._trim_error("") == "Unknown error"


@patch("hackpilot.verify.state.load")
@patch("hackpilot.verify.subprocess.Popen")
@patch("hackpilot.verify.urllib.request.urlopen")
@patch("hackpilot.verify.subprocess.run")
def test_verify_backend_success(mock_run, mock_urlopen, mock_popen, mock_load):
    mock_load.return_value = Spec(summary="Test", features=["f"], openapi={"paths": {}})
    
    proc_mock = MagicMock()
    proc_mock.poll.return_value = None
    mock_popen.return_value = proc_mock
    
    # Mock successful health check
    resp_mock = MagicMock()
    resp_mock.status = 200
    mock_urlopen.return_value.__enter__.return_value = resp_mock
    
    # Mock successful schemathesis run
    run_res = MagicMock()
    run_res.returncode = 0
    mock_run.return_value = run_res
    
    task = Task(id="b1", role="backend", goal="API", files=["backend/main.py"], status="todo")
    ok, err = verify.verify(task)
    assert ok is True
    assert err is None


@patch("hackpilot.verify.state.load")
@patch("hackpilot.verify.subprocess.run")
def test_verify_frontend_success(mock_run, mock_load):
    run_res = MagicMock()
    run_res.returncode = 0
    mock_run.return_value = run_res
    
    task = Task(id="f1", role="frontend", goal="UI", files=["frontend/src/App.tsx"], status="todo")
    ok, err = verify.verify(task)
    assert ok is True
    assert err is None


@patch("hackpilot.verify.state.load")
@patch("hackpilot.verify.subprocess.run")
def test_verify_frontend_build_failure(mock_run, mock_load):
    run_res = MagicMock()
    run_res.returncode = 1
    run_res.stdout = "build stdout"
    run_res.stderr = "build error"
    mock_run.return_value = run_res
    
    task = Task(id="f1", role="frontend", goal="UI", files=["frontend/src/App.tsx"], status="todo")
    ok, err = verify.verify(task)
    assert ok is False
    assert "npm build failed" in err
