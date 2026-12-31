"""Sample periods fixed in docs/v2/PROTOCOL.md."""
import pandas as pd

DESIGN = ("2020-07-01", "2022-12-31")
VALIDATION = ("2023-01-01", "2024-12-31")
HOLDOUT = ("2025-01-01", "2026-11-30")
DEV_END = pd.Timestamp("2024-12-31 23:59", tz="UTC")


def cut(series, period: tuple[str, str]):
    return series.loc[period[0] : period[1]]
