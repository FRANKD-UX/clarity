from concurrent.futures import ThreadPoolExecutor
from datetime import date
import os
from threading import Event

import pytest
from fastapi.testclient import TestClient

from app.config import Config
from app.errors import Problem
from app.main import create_app
from app.routes import tasks, workspace
from tests.support import PRODUCT, VOICE, FixtureProvider, action, result


@pytest.fixture(
    params=["sqlite", "postgresql"] if os.getenv("CLARITY_TEST_POSTGRES") else ["sqlite"]
)
def config(tmp_path, request):
    config = Config()
    config.database = (
        request.getfixturevalue("pg_database")
        if request.param == "postgresql"
        else f"sqlite:///{tmp_path}/workspace.db"
    )
    config.configured = False
    return config


@pytest.fixture
def client(config, monkeypatch):
    monkeypatch.setattr(workspace, "today", lambda _timezone: date(2026, 12, 24))
    monkeypatch.setattr(tasks, "today", lambda _timezone: date(2026, 12, 24))
    with TestClient(create_app(config, FixtureProvider())) as client:
        yield client


def draft(client, body=PRODUCT, **fields):
    response = client.post(
        "/api/notes",
        json={"title": "Test note", "body": body, "referenceDate": "2026-12-22", **fields},
    )
    assert response.status_code == 201, response.text
    return response.json()


def analyze(client, note):
    response = client.post(f"/api/notes/{note['id']}/analyze", json={"revision": note["revision"]})
    assert response.status_code == 200, response.text
    return response.json()


def candidate_payload(candidate, **edits):
    values = {
        field: candidate[field] for field in ("title", "owner", "dueDate", "priority", "projectId")
    }
    return {"candidateId": candidate["id"], **values, **edits}


def confirmation(note, selected=None):
    analysis = note["analysis"]
    return {
        "revision": note["revision"],
        "summary": analysis["summary"],
        "keyPoints": analysis["keyPoints"],
        "selectedActions": selected
        if selected is not None
        else [candidate_payload(item) for item in analysis["candidates"] if item["selected"]],
    }


def confirm(client, note, selected=None):
    response = client.post(f"/api/notes/{note['id']}/confirm", json=confirmation(note, selected))
    assert response.status_code == 200, response.text
    return response.json()


def test_fresh_no_key_native_restart_and_health(config):
    with TestClient(create_app(config)) as client:
        assert client.get("/api/health").json() == {
            "storage": "ok",
            "provider": "Azure AI Foundry",
            "aiConfigured": False,
        }
        assert client.get("/api/dashboard").json()["focus"] == []
        project = client.post("/api/projects", json={"name": "QA", "colour": "sage"}).json()
        note = draft(client, "  Unicode ✓\n İşi bitir.  \n", title="", projectId=project["id"])
        failed = client.post(
            f"/api/notes/{note['id']}/analyze", json={"revision": note["revision"]}
        )
        assert failed.status_code == 503 and failed.json()["error"]["code"] == "AI_NOT_CONFIGURED"
    with TestClient(create_app(config)) as client:
        saved = client.get(f"/api/notes/{note['id']}").json()
        assert (saved["body"], saved["referenceDate"], saved["projectId"]) == (
            note["body"],
            "2026-12-22",
            project["id"],
        )
        assert len(client.get("/api/notes?state=draft").json()) == 1


def test_revision_selection_atomicity_idempotency_and_deleted_task(client, monkeypatch):
    note = analyze(client, draft(client))
    path = f"/api/notes/{note['id']}/confirm"
    candidates = note["analysis"]["candidates"]
    assert client.get("/api/tasks").json() == []
    assert client.get(f"/api/notes/{note['id']}").json()["analysis"] == note["analysis"]
    selected = [
        candidate_payload(candidates[0], owner="Editor", title="Review the docs"),
        candidate_payload(candidates[1], projectId="invalid"),
    ]
    assert client.post(path, json=confirmation(note, selected)).status_code == 422
    assert client.get("/api/tasks").json() == []
    assert client.get(f"/api/notes/{note['id']}").json()["state"] == "review"
    assert client.post(path, json={**confirmation(note), "revision": 1}).status_code == 409
    selected.pop()
    payload = confirmation(note, selected)
    # Force a real SQLite insert failure after the note update is staged.
    engine = client.app.state.db.engine
    postgres = engine.dialect.name == "postgresql"
    with engine.begin() as connection:
        if postgres:
            connection.exec_driver_sql(
                "CREATE FUNCTION test_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'test'; END $$"
            )
            connection.exec_driver_sql(
                "CREATE TRIGGER test_fail BEFORE INSERT ON public.tasks FOR EACH ROW EXECUTE FUNCTION test_fail()"
            )
        else:
            connection.exec_driver_sql(
                "CREATE TRIGGER test_fail BEFORE INSERT ON tasks BEGIN SELECT RAISE(ABORT, 'test'); END"
            )
    assert client.post(path, json=payload).status_code == 503
    assert client.get(f"/api/notes/{note['id']}").json()["state"] == "review"
    assert client.get("/api/tasks").json() == []
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "DROP TRIGGER test_fail ON public.tasks" if postgres else "DROP TRIGGER test_fail"
        )
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: client.post(path, json=payload), range(2)))
    assert [response.status_code for response in outcomes] == [200, 200]
    first, second = [response.json()["tasks"] for response in outcomes]
    assert first == second and len(first) == 1
    task = first[0]
    assert task["owner"] == "Editor" and task["original"]["owner"] == "Sarah"
    assert set(task["editedFields"]) == {"title", "owner"}
    assert client.delete(f"/api/tasks/{task['id']}").status_code == 204
    assert client.post(path, json=payload).json()["tasks"] == []


def test_edits_racing_analysis_never_overwrite_new_draft(client, monkeypatch):
    note = draft(client)
    path = f"/api/notes/{note['id']}"
    entered, release = Event(), Event()

    def slow(_context):
        entered.set()
        assert release.wait(5)
        return result(action("Review", "Sarah will review the API documentation by Friday."))

    monkeypatch.setattr(client.app.state.provider, "analyze", slow)
    with ThreadPoolExecutor() as pool:
        future = pool.submit(client.post, f"{path}/analyze", json={"revision": 1})
        try:
            assert entered.wait(5)
            assert (
                client.post(f"{path}/analyze", json={"revision": 1}).json()["error"]["code"]
                == "AI_IN_PROGRESS"
            )
            edit = client.patch(path, json={"revision": 1, "body": "Updated text"})
            assert edit.status_code == 200
        finally:
            release.set()
        assert future.result().json()["error"]["code"] == "STALE_REVISION"
    updated = client.get(path).json()
    assert updated["body"] == "Updated text" and updated["analysis"] is None


def test_timeout_invalid_output_retry_and_zero_action(client, monkeypatch):
    def timeout(_context):
        raise Problem(504, "AI_TIMEOUT", "The AI took too long. Your note is saved.", True)

    note = draft(client, "Nothing to do.")
    path = f"/api/notes/{note['id']}/analyze"
    monkeypatch.setattr(client.app.state.provider, "analyze", timeout)
    response = client.post(path, json={"revision": 1})
    assert response.status_code == 504 and response.json()["error"]["retryable"]
    monkeypatch.setattr(client.app.state.provider, "analyze", lambda _context: "invalid")
    assert client.post(path, json={"revision": 1}).status_code == 502
    assert client.get(f"/api/notes/{note['id']}").json()["body"] == "Nothing to do."
    assert client.get("/api/tasks").json() == []
    monkeypatch.setattr(client.app.state.provider, "analyze", FixtureProvider().analyze)
    confirmed = confirm(client, analyze(client, note))
    assert confirmed["state"] == "processed" and confirmed["taskCount"] == 0


def test_organise_preserves_sources_and_filters(client):
    project = client.post("/api/projects", json={"name": "Product", "colour": "sage"}).json()
    assert (
        client.post("/api/projects", json={"name": "product", "colour": "sage"}).status_code == 409
    )
    note = confirm(client, analyze(client, draft(client, projectId=project["id"])))
    voice = confirm(client, analyze(client, draft(client, VOICE, author="Frank")))
    assert voice["taskCount"] == 2 and len(client.get("/api/tasks").json()) == 5
    assert [item["title"] for item in client.get("/api/dashboard").json()["focus"]][:3] == [
        "Update the course outline",
        "Finish the integration tests",
        "Review the API documentation",
    ]
    matching = client.get(
        "/api/tasks",
        params={
            "status": "open",
            "project": project["id"],
            "priority": "high",
            "due": "today",
            "owner": "thabo",
            "q": "product",
            "sort": "priority",
        },
    ).json()
    assert len(matching) == 1
    task_path = f"/api/tasks/{matching[0]['id']}"
    assert client.patch(task_path, json={"status": "completed"}).json()["completedAt"]
    assert client.get("/api/dashboard").json()["completed"] == 1
    assert client.patch(task_path, json={"status": "open"}).json()["completedAt"] is None
    note_path = f"/api/notes/{note['id']}"
    assert client.post(f"{note_path}/archive", json={}).json()["state"] == "archived"
    assert client.get(task_path).json()["sourceQuote"] in client.get(note_path).json()["body"]
    assert client.delete(note_path).status_code == 409
    assert client.get("/api/search?q=landing%20page").json()["notes"][0]["state"] == "archived"
    assert client.post(f"{note_path}/restore", json={}).json()["state"] == "processed"
    project_path = f"/api/projects/{project['id']}"
    assert (
        client.patch(project_path, json={"name": "Delivery", "colour": "ochre"}).json()["name"]
        == "Delivery"
    )
    assert client.post(f"{project_path}/archive", json={}).json()["taskCount"] == 3
    assert client.post("/api/notes", json={"projectId": project["id"]}).status_code == 422
    assert client.patch(task_path, json={"title": "Finish QA"}).status_code == 200
    assert client.post(f"{project_path}/restore", json={}).json()["archived"] is False


def test_wire_contract_and_raw_text_safety(client):
    assert client.post("/api/notes", content="hello").status_code == 415
    assert client.post("/api/notes", json={"body": "x" * 256001}).status_code == 413
    assert client.post("/api/notes", json={"body": "x" * 20001}).status_code == 422
    assert client.post("/api/notes", json={"referenceDate": "2026-02-29"}).status_code == 422
    assert client.post("/api/notes", json={"projectId": "missing"}).status_code == 422
    assert client.post("/api/notes", json={"status": "processed"}).status_code == 422
    assert (
        client.post(
            "/api/notes", json={}, headers={"Origin": "https://foreign.example"}
        ).status_code
        == 403
    )
    assert client.get("/api/not-a-route").json()["error"]["code"] == "NOT_FOUND"
    assert client.post("/api/not-a-route", json={}).status_code == 404
    assert client.patch("/api/settings", json={"theme": "purple"}).status_code == 422
    note = draft(client, "<script>literal</script>\n" + "🙂" * 19960)
    path = f"/api/notes/{note['id']}"
    assert client.get(path).json()["body"] == note["body"]
    assert client.post(f"{path}/archive", json={"force": True}).status_code == 422
    assert client.post(f"{path}/archive", json={}).status_code == 409
    assert client.delete(path).status_code == 204


def test_unicode_search_is_case_insensitive_and_literal(client):
    note = draft(client, "MÜNCHEN — Room 100% booked.", title="Straße")
    for query in ("straße", "STRASSE", "münchen", "100%"):
        assert client.get("/api/search", params={"q": query}).json()["notes"][0]["id"] == note["id"]
    assert client.get("/api/search", params={"q": "Room 100_"}).json()["notes"] == []
