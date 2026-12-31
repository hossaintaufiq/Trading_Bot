from datetime import datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient

from neptune import settings
from neptune.api.app import app
from neptune.live.store import Store


def test_dashboard_is_read_only_and_serves_journal(tmp_path, monkeypatch):
    monkeypatch.setenv("NEPTUNE_STATE_DIR", str(tmp_path))
    Store(settings.journal("paper")).record_equity(datetime(2026, 1, 1, tzinfo=timezone.utc), Decimal("1000"))
    client = TestClient(app)
    assert "NEPTUNE" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/api/status").json()["equity"] == "1000"
    assert client.get("/api/equity?mode=paper").json()[0]["equity"] == 1000.0
    assert client.get("/api/status?mode=../x").status_code == 422
    assert all(set(getattr(r, "methods", None) or {"GET"}) <= {"GET", "HEAD"} for r in app.routes)
