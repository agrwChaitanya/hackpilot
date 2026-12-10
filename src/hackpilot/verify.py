import json
import subprocess
import time
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional
from hackpilot.models import Task, Spec
from hackpilot import state


def _trim_error(output: str) -> str:
    """Trim error output to at most 50 lines."""
    if not output:
        return "Unknown error"
    lines = output.strip().splitlines()
    if len(lines) > 50:
        lines = lines[-50:]
    return "\n".join(lines)


def verify(task: Task) -> tuple[bool, Optional[str]]:
    """Verify a task: Backend runs uvicorn + Schemathesis; Frontend runs npm run build + Playwright."""
    if task.role == "backend":
        return _verify_backend(task)
    elif task.role == "frontend":
        return _verify_frontend(task)
    return True, None


def _verify_backend(task: Task) -> tuple[bool, Optional[str]]:
    # 1. Get OpenAPI contract from state or spec.json
    spec = state.load("spec", Spec)
    openapi_dict = spec.openapi if spec and spec.openapi else {
        "openapi": "3.0.0",
        "info": {"title": "API", "version": "1.0.0"},
        "paths": {}
    }

    openapi_path = state.STATE_DIR / "openapi.json"
    openapi_path.parent.mkdir(parents=True, exist_ok=True)
    openapi_path.write_text(json.dumps(openapi_dict, indent=2), encoding="utf-8")

    # 2. Start uvicorn server for backend.main:app
    port = 8000
    cmd = ["uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", str(port)]

    server_process = None
    try:
        server_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # Wait for server to become healthy (timeout 10s)
        health_url = f"http://127.0.0.1:{port}/openapi.json"
        start_time = time.time()
        healthy = False
        while time.time() - start_time < 10:
            if server_process.poll() is not None:
                _, stderr = server_process.communicate()
                return False, _trim_error(f"Uvicorn exited prematurely:\n{stderr}")
            try:
                with urllib.request.urlopen(health_url, timeout=1) as response:
                    if response.status == 200:
                        healthy = True
                        break
            except Exception:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as response:
                        healthy = True
                        break
                except Exception:
                    pass
            time.sleep(0.5)

        if not healthy:
            server_process.terminate()
            _, stderr = server_process.communicate(timeout=2)
            return False, _trim_error(f"Uvicorn failed to start within timeout.\nStderr:\n{stderr}")

        # 3. Run Schemathesis against the contract
        schemathesis_cmd = ["schemathesis", "run", str(openapi_path.absolute()), "--base-url", f"http://127.0.0.1:{port}"]
        res = subprocess.run(
            schemathesis_cmd,
            capture_output=True,
            text=True,
            timeout=30
        )

        if res.returncode != 0:
            err_output = f"Stdout:\n{res.stdout}\nStderr:\n{res.stderr}"
            return False, _trim_error(err_output)

        return True, None

    except subprocess.TimeoutExpired:
        return False, "Backend verification timed out."
    except Exception as e:
        return False, _trim_error(str(e))
    finally:
        if server_process and server_process.poll() is None:
            server_process.terminate()
            try:
                server_process.wait(timeout=2)
            except Exception:
                server_process.kill()


def _verify_frontend(task: Task) -> tuple[bool, Optional[str]]:
    cwd = Path("frontend")
    if not cwd.exists():
        cwd = Path(".")

    try:
        # 1. npm run build
        build_res = subprocess.run(
            ["npm", "run", "build"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=60,
            shell=True
        )
        if build_res.returncode != 0:
            err = f"npm build failed:\nStdout:\n{build_res.stdout}\nStderr:\n{build_res.stderr}"
            return False, _trim_error(err)

        # 2. Playwright test
        pw_res = subprocess.run(
            ["npx", "playwright", "test"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=60,
            shell=True
        )
        if pw_res.returncode != 0:
            err = f"Playwright tests failed:\nStdout:\n{pw_res.stdout}\nStderr:\n{pw_res.stderr}"
            return False, _trim_error(err)

        return True, None

    except subprocess.TimeoutExpired:
        return False, "Frontend verification timed out."
    except Exception as e:
        return False, _trim_error(str(e))
