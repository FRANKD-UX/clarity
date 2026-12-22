import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import db, demo
from app.config import Config
from app.main import create_app
from tests.support import FixtureProvider

SITE = "https://demo.clarity.example"
HEADERS = {"Origin": SITE}


@pytest.fixture
def config(pg_database, monkeypatch):
    ca = os.getenv("CLARITY_TEST_POSTGRES_CA")
    if not ca:
        pytest.skip("Set CLARITY_TEST_POSTGRES_CA for a TLS-enabled disposable server.")
    monkeypatch.setattr(db, "ca_bundle", lambda: ca)
    monkeypatch.setenv("APP_ENV", "demo")
    monkeypatch.setenv("DEMO_ORIGIN", SITE)
    monkeypatch.setenv("DATABASE_URL", pg_database)
    monkeypatch.setenv("AI_ENABLED", "true")
    return Config()


def open_session(client):
    result = client.post("/api/demo/session", json={}, headers=HEADERS)
    assert result.status_code == 200, result.text
    assert result.json() == {"demo": True, "noteLimit": 10_000}
    return result


def test_isolation_tls_origin_reset_and_expiration(config, monkeypatch):
    app = create_app(config, FixtureProvider())
    with TestClient(app, base_url=SITE) as first, TestClient(app, base_url=SITE) as second:
        assert first.get("/api/health").status_code == 200
        assert first.get("/api/ready").status_code == 204
        assert first.get("/api/notes").status_code == 401
        assert first.post("/api/demo/session", json={}).status_code == 403
        cookie = open_session(first).headers["set-cookie"]
        assert all(
            part in cookie
            for part in (
                "__Host-clarity=",
                "HttpOnly",
                "Secure",
                "Path=/",
                "SameSite=lax",
                "Max-Age=86400",
            )
        )
        assert "Domain=" not in cookie
        open_session(second)
        assert first.get("/api/notes").headers["cache-control"] == "no-store"
        assert len(first.get("/api/notes").json()) == len(second.get("/api/notes").json()) == 3
        note = first.get("/api/notes").json()[0]
        note_url = f"/api/notes/{note['id']}"
        assert (
            first.post(
                f"{note_url}/analyze",
                json={"revision": 1},
                headers={"Origin": "https://foreign.example"},
            ).status_code
            == 403
        )
        assert second.get(note_url).status_code == 404
        assert (
            second.patch(
                note_url, json={"revision": 1, "title": "Other"}, headers=HEADERS
            ).status_code
            == 404
        )
        assert (
            second.post(f"{note_url}/analyze", json={"revision": 1}, headers=HEADERS).status_code
            == 404
        )
        assert second.delete(note_url, headers=HEADERS).status_code == 404
        assert (
            first.post("/api/notes", json={"body": "a" * 10_001}, headers=HEADERS).status_code
            == 422
        )
        project = first.post(
            "/api/projects", json={"name": "Exclusive", "colour": "sage"}, headers=HEADERS
        ).json()
        assert (
            second.post(
                "/api/notes", json={"projectId": project["id"]}, headers=HEADERS
            ).status_code
            == 422
        )
        assert second.get(f"/api/projects/{project['id']}").status_code == 404
        assert second.get("/api/search?q=Exclusive").json()["projects"] == []
        with app.state.db.engine.connect() as connection:
            assert (
                connection.scalar(text("SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()"))
                is True
            )
            assert connection.scalar(text("SELECT to_regclass('public.notes')")) is None
        assert first.post("/api/demo/reset", json={}, headers=HEADERS).status_code == 204
        assert first.get(note_url).status_code == 404
        note = second.get("/api/notes").json()[0]
        assert second.get(f"/api/notes/{note['id']}").status_code == 200
        earlier = demo.clock()
        monkeypatch.setattr(demo, "clock", lambda: earlier + timedelta(days=2))
        assert first.get("/api/notes").status_code == 401
        open_session(first)
        assert len(first.get("/api/notes").json()) == 3


def test_quotas_persist_after_reset_restart_and_disable(config, monkeypatch):
    monkeypatch.setattr(demo, "SESSION_REQUESTS", 1)
    monkeypatch.setattr(demo, "DAILY_REQUESTS", 2)
    provider = FixtureProvider()
    with TestClient(create_app(config, provider), base_url=SITE) as first:
        open_session(first)
        cookie = first.cookies.get(demo.COOKIE)
        note = first.get("/api/notes").json()[0]
        assert (
            first.post(
                f"/api/notes/{note['id']}/analyze", json={"revision": 1}, headers=HEADERS
            ).status_code
            == 200
        )
        assert first.post("/api/demo/reset", json={}, headers=HEADERS).status_code == 204
    with TestClient(create_app(config, provider), base_url=SITE) as first:
        first.cookies.set(demo.COOKIE, cookie, domain="demo.clarity.example")
        note = first.get("/api/notes").json()[0]
        response = first.post(
            f"/api/notes/{note['id']}/analyze", json={"revision": 1}, headers=HEADERS
        )
        assert (
            response.status_code == 429 and response.json()["error"]["code"] == "DEMO_SESSION_QUOTA"
        )
    for index in range(2):
        with TestClient(create_app(config, provider), base_url=SITE) as client:
            open_session(client)
            note = client.get("/api/notes").json()[0]
            response = client.post(
                f"/api/notes/{note['id']}/analyze", json={"revision": 1}, headers=HEADERS
            )
            if index == 0:
                assert response.status_code == 200
            else:
                assert (
                    response.status_code == 429
                    and response.json()["error"]["code"] == "DEMO_GLOBAL_QUOTA"
                )
    config.ai_enabled = False
    with TestClient(create_app(config, provider), base_url=SITE) as client:
        open_session(client)
        assert client.get("/api/health").json()["aiConfigured"] is False
        note = client.get("/api/notes").json()[0]
        response = client.post(
            f"/api/notes/{note['id']}/analyze", json={"revision": 1}, headers=HEADERS
        )
        assert response.status_code == 503 and response.json()["error"]["code"] == "AI_DISABLED"


def test_concurrent_and_token_budgets(config, monkeypatch):
    provider = FixtureProvider()
    app = create_app(config, provider)
    run, finish = Event(), Event()
    original = provider.analyze

    def hold(ctx):
        run.set()
        assert finish.wait(10)
        return original(ctx)

    monkeypatch.setattr(provider, "analyze", hold)
    monkeypatch.setattr(demo, "CONCURRENCY", 1)
    with TestClient(app, base_url=SITE) as client:
        open_session(client)
        a, b, _ = client.get("/api/notes").json()

        def analyze(note):
            return client.post(
                f"/api/notes/{note['id']}/analyze", json={"revision": 1}, headers=HEADERS
            )

        with ThreadPoolExecutor() as pool:
            pending = pool.submit(analyze, a)
            try:
                assert run.wait(5)
                assert analyze(b).json()["error"]["code"] == "AI_BUSY"
            finally:
                finish.set()
            assert pending.result().status_code == 200
        monkeypatch.setattr(demo, "DAILY_INPUT", 1)
        assert analyze(b).json()["error"]["code"] == "DEMO_GLOBAL_QUOTA"
        monkeypatch.setattr(demo, "DAILY_INPUT", 75_000)
        monkeypatch.setattr(demo, "DAILY_OUTPUT", 1200)
        assert analyze(b).json()["error"]["code"] == "DEMO_GLOBAL_QUOTA"


def test_demo_never_falls_back_to_sqlite(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_ENV", "demo")
    monkeypatch.setenv("DEMO_ORIGIN", SITE)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/must-not-exist.db")
    with pytest.raises(ValueError, match="fallback is disabled"):
        create_app(Config())
    assert not list(tmp_path.iterdir())
