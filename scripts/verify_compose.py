"""Run a destructive-to-its-own-temporary-volume Compose verification."""

import json
import os
import subprocess
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
PROJECT = f"clarity-check-{uuid4().hex[:10]}"
PORT = int(os.getenv("CLARITY_CHECK_PORT", "8181"))
ORIGIN = f"http://127.0.0.1:{PORT}"
ENV = {
    **os.environ,
    "CLARITY_PORT": str(PORT),
    "DATABASE_URL": "sqlite:////data/clarity.db",
    "APP_TIMEZONE": "Africa/Johannesburg",
    "APP_ENV": "local",
    "AZURE_AI_BASE_URL": "",
    "AZURE_AI_API_KEY": "",
    "AZURE_AI_DEPLOYMENT": "",
}


def compose(*arguments, **options):
    return subprocess.run(
        ["docker", "compose", "-p", PROJECT, *arguments],
        cwd=ROOT,
        env=ENV,
        text=True,
        check=True,
        **options,
    )


def request(path, method="GET", value=None):
    data = None if value is None else json.dumps(value).encode()
    req = Request(
        f"{ORIGIN}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if data is not None else {},
    )
    try:
        response = urlopen(req, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        content = response.read().decode()
        return response.status, json.loads(
            content
        ) if response.headers.get_content_type() == "application/json" else content


def main():
    try:
        compose("up", "--build", "-d", "--wait")
        status, health = request("/api/health")
        assert status == 200 and health == {
            "storage": "ok",
            "aiConfigured": False,
            "provider": "Azure AI Foundry",
        }
        assert request("/api/unknown") == (
            404,
            {
                "error": {
                    "code": "NOT_FOUND",
                    "message": "This address does not exist.",
                    "retryable": False,
                }
            },
        )
        assert "<title>Clarity" in request("/inbox?tab=processed")[1]
        assert request("/api/dashboard")[1]["open"] == 0
        assert (
            compose("exec", "-T", "clarity", "id", "-u", capture_output=True).stdout.strip() != "0"
        )
        print(
            f"Fresh production Compose app at {ORIGIN}: {json.dumps(health)}; empty DB, non-root, SPA deep link and JSON 404 passed.",
            flush=True,
        )

        settings = {
            "displayName": "Synthetic reviewer",
            "theme": "dark",
            "timezone": "Africa/Johannesburg",
        }
        assert request("/api/settings", "PATCH", settings)[0] == 200
        _, project = request(
            "/api/projects", "POST", {"name": "Synthetic Delivery", "colour": "sage"}
        )
        body = (ROOT / "samples/01-product-meeting.txt").read_text()
        status, draft = request(
            "/api/notes",
            "POST",
            {
                "title": "Synthetic product note",
                "body": body,
                "projectId": project["id"],
                "referenceDate": "2026-12-22",
            },
        )
        assert status == 201
        path = f"/api/notes/{draft['id']}"
        assert (
            request(f"{path}/analyze", "POST", {"revision": 1})[1]["error"]["code"]
            == "AI_NOT_CONFIGURED"
        )
        assert request(path)[1]["body"] == body
        fixture = f"""
import sys
sys.path.insert(0, '/fixture/backend')
from app.main import create_app
from fastapi.testclient import TestClient
from tests.support import FixtureProvider
with TestClient(create_app(provider=FixtureProvider())) as client:
    assert client.post({f"{path}/analyze"!r}, json={{'revision': 1}}).status_code == 200
"""
        compose(
            "run",
            "-T",
            "--rm",
            "--no-deps",
            "-v",
            f"{ROOT}/backend/tests:/fixture/backend/tests:ro",
            "-v",
            f"{ROOT}/samples:/fixture/samples:ro",
            "clarity",
            "python",
            "-",
            input=fixture,
        )
        review = request(path)[1]
        analysis = review["analysis"]
        assert analysis["model"] == "test-fixture" and request("/api/tasks")[1] == []
        selected = [
            {
                "candidateId": candidate["id"],
                **{
                    key: candidate[key]
                    for key in ("title", "owner", "dueDate", "priority", "projectId")
                },
            }
            for candidate in analysis["candidates"]
            if candidate["selected"]
        ]
        _, saved = request(
            f"{path}/confirm",
            "POST",
            {
                "revision": review["revision"],
                "summary": analysis["summary"],
                "keyPoints": analysis["keyPoints"],
                "selectedActions": selected,
            },
        )
        assert saved["taskCount"] == 3
        task_path = f"/api/tasks/{saved['tasks'][0]['id']}"
        assert request(task_path, "PATCH", {"status": "completed"})[0] == 200

        compose("restart")
        compose("up", "-d", "--wait")
        assert request(task_path)[1]["status"] == "completed"
        compose("down")
        compose("up", "-d", "--wait")
        assert all(request("/api/settings")[1][key] == value for key, value in settings.items())
        assert request(f"/api/projects/{project['id']}")[1]["name"] == project["name"]
        assert request(path)[1]["taskCount"] == 3 and request(path)[1]["body"] == body
        assert (
            request(task_path)[1]["status"] == "completed" and request(task_path)[1]["completedAt"]
        )
        assert request("/api/dashboard")[1]["completed"] == 1
        print(
            "Confirmed three fixture-derived actions through the production API. Real restart and container recreation retained notes, tasks, completion, project and settings.",
            flush=True,
        )
    finally:
        compose("down", "-v")  # isolated random project, never the reviewer workspace


if __name__ == "__main__":
    main()
