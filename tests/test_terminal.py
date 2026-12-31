from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi.testclient import TestClient

from neptune import settings
from neptune.api import app as api
from neptune.execution.paper import Fill
from neptune.live.portfolio import marked, open_positions
from neptune.live.store import Store

T = datetime(2026, 1, 1, tzinfo=timezone.utc)


def book(store, *trades):
    for i, (symbol, quantity, price) in enumerate(trades):
        store.record_fill(T + timedelta(hours=i), Fill(symbol, Decimal(quantity), Decimal(price), Decimal("0.1")))
    return store


def test_entry_price_follows_adds_reductions_and_flips():
    s = book(Store(":memory:"), ("A", 1, 100), ("A", 1, 200), ("A", -1, 500), ("B", 2, 10), ("B", -3, 20),
             ("C", 1, 5), ("C", -1, 6))
    out = open_positions(s)
    assert out["A"] == (1, 150) and out["B"] == (-1, 20) and "C" not in out


def test_positions_are_marked_with_profit_and_exposure():
    out = marked(book(Store(":memory:"), ("A", 2, 100), ("B", -1, 50)), {"A": Decimal(110), "B": Decimal(60)})
    assert out["unrealised"] == 10 and out["long"] == 220 and out["short"] == 60
    assert out["rows"][0]["pnl_pct"] == 0.1


def test_candles_positions_and_holdout_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("NEPTUNE_STATE_DIR", str(tmp_path))
    book(Store(settings.journal("paper")), ("BTCUSDT", 1, 100))

    def fake(path, **params):
        if "klines" in path:
            return [[0, "1", "3", "0.5", "2", "9", 1, "18"]]
        if "funding" in path:
            return [{"fundingTime": 0, "fundingRate": "0.0001"}]
        return [{"symbol": "BTCUSDT", "price": "120"}]

    monkeypatch.setattr(api, "market_data", fake)
    client = TestClient(api.app)
    out = client.get("/api/candles?symbol=BTCUSDT&interval=4h").json()
    assert out["candles"] == [[0, 1.0, 3.0, 0.5, 2.0, 18.0]] and out["position"]["entry"] == 100
    assert client.get("/api/positions").json()["unrealised"] == 20
    assert client.get("/api/candles?symbol=BTCUSDT&interval=2s").status_code == 422
    assert len(client.get("/api/holdout").json()["points"]) > 600
