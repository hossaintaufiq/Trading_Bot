"""
NEPTUNE Backend — conftest.py
Shared pytest fixtures for all tests.
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path


def make_candles(
    n: int = 100,
    symbol: str = "BTCUSDT",
    timeframe: str = "15m",
    start_price: float = 50000.0,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate synthetic OHLCV candles for unit tests.
    NOT for use as representative market data.
    """
    rng = np.random.default_rng(seed)
    now = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)

    interval_map = {"15m": 15, "1h": 60, "4h": 240}
    interval_minutes = interval_map.get(timeframe, 15)

    timestamps = [now + timedelta(minutes=i * interval_minutes) for i in range(n)]
    closes = [start_price]
    for _ in range(n - 1):
        closes.append(closes[-1] * (1 + rng.normal(0, 0.002)))

    highs = [c * (1 + abs(rng.normal(0, 0.001))) for c in closes]
    lows = [c * (1 - abs(rng.normal(0, 0.001))) for c in closes]
    opens = [closes[0]] + closes[:-1]
    volumes = rng.uniform(100, 1000, n).tolist()

    return pd.DataFrame({
        "timestamp": timestamps,
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "volume": volumes,
        "is_closed": [True] * n,
        "symbol": symbol,
        "timeframe": timeframe,
    })


@pytest.fixture
def sample_candles() -> pd.DataFrame:
    """100 synthetic BTCUSDT 15m candles."""
    return make_candles(n=100)


@pytest.fixture
def sample_candles_1h() -> pd.DataFrame:
    """100 synthetic BTCUSDT 1h candles."""
    return make_candles(n=100, timeframe="1h")



# ---- Tests that audit research artifacts which are gitignored (too large / regenerated) ----
_ROOT = Path(__file__).resolve().parents[2]
_NEEDS_LOCAL_DATA = (
    "test_dual_timeframe_development_experiment.py::test_dual_timeframe_experiment_export_completeness",
    "test_dual_timeframe_development_experiment.py::test_dual_timeframe_experiment_quantitative_metrics",
    "test_dual_timeframe_development_experiment.py::test_dual_timeframe_trade_ledger_integrity",
    "test_dual_timeframe_v2.py::test_v2_experiment_export_integrity",
    "test_dual_timeframe_v2_oos2026.py::test_2026_oos_export_completeness",
    "test_dual_timeframe_v2_oos2026.py::test_2026_btc_only_export_and_drawdown",
    "test_dual_timeframe_v2_oos2026.py::test_2026_trade_ledger_invariants",
    "test_dual_timeframe_v2_validation.py::test_2025_validation_export_completeness",
    "test_dual_timeframe_v2_validation.py::test_2025_validation_btc_persistence",
    "test_dual_timeframe_v2_validation.py::test_2025_validation_trade_ledger_integrity",
    "test_milestone_4_3_4_accounting.py::test_authoritative_manifest_file_and_schema",
    "test_milestone_4_3_4_accounting.py::test_accounting_reconciliation_bounded_aggregate_variance",
    "test_milestone_4_4_1_audit.py::test_v2_storage_parity_and_immutability",
    "test_milestone_4_4_1_audit.py::test_dataset_sqlite_manifest_provenance",
    "test_milestone_4_4_1_audit.py::test_authoritative_run_manifest_reconciliation",
    "test_milestone_4_4_research_foundation.py::test_dataset_version_isolation",
    "test_milestone_4_6_3_0_protocol.py::TestMilestone4630ChronologicalPartitions::test_split_manifest_boundary_integrity",
    "test_milestone_4_6_3_0_protocol.py::TestMilestone4630ChronologicalPartitions::test_cluster_leakage_detector",
    "test_milestone_4_6_3_0_protocol.py::TestMilestone4630StatisticalPlanAndFingerprint::test_master_reproducibility_fingerprint_integrity",
)


def pytest_collection_modifyitems(items):
    """On a machine without the local research data (fresh clone, CI), skip the tests that audit it."""
    if (_ROOT / "storage" / "datasets").is_dir():
        return
    skip = pytest.mark.skip(reason="needs local research artifacts under storage/ (not in git)")
    for item in items:
        if item.nodeid.replace("\\", "/").endswith(_NEEDS_LOCAL_DATA):
            item.add_marker(skip)
