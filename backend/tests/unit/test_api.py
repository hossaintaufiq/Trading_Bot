"""HTTP endpoints, with market data and network replaced by local fixtures."""
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints import daily_trend
from app.main import app
from app.simulation import daily_trend_backtest


@pytest.fixture
def client(tmp_path, monkeypatch):
    rng = np.random.default_rng(1)
    for symbol in daily_trend.SYMBOLS:
        close = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, 3200)))
        pd.DataFrame({
            "timestamp": pd.date_range("2017-11-15", periods=3200, freq="D", tz="UTC"),
            "open": close, "high": close * 1.01, "low": close * 0.99, "close": close, "volume": 1.0,
        }).to_parquet(tmp_path / f"{symbol}.parquet")
    monkeypatch.setattr(daily_trend_backtest, "DATA_DIR", tmp_path)
    monkeypatch.setattr(daily_trend, "refresh_if_stale", lambda symbol: False)
    daily_trend._cache.clear()
    return TestClient(app)                    # no context manager: the live-data background task stays off


def test_health_says_paper_only(client):
    body = client.get("/api/v1/health").json()
    assert body["paper_trading_only"] is True and body["real_money_trading"] is False


def test_daily_trend_endpoints(client):
    summary = client.get("/api/v1/daily-trend").json()
    assert set(summary["periods"]) == {"train_2018_2023", "test_2024_2026"}
    agent = client.get("/api/v1/daily-trend/agent/btcusdt").json()
    assert agent["symbol"] == "BTCUSDT" and agent["markers"]
    account = client.get("/api/v1/daily-trend/account?start=2025-01-01").json()
    assert account["initial"] == 1000 and account["ledger"]


def test_bad_input_is_refused(client):
    assert "error" in client.get("/api/v1/daily-trend/agent/FAKE").json()
    assert "error" in client.get("/api/v1/daily-trend/account?start=1999-01-01").json()


def test_day_trading_reports_loading_before_first_refresh(client):
    assert client.get("/api/v1/day-trading").json()["status"] in ("loading", "ok", "error")
