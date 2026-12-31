"""Stack per-contract bars into (time x symbol) matrices."""
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from neptune.data.bars import funding_between_fills, funding_known_at, to_bars

FIELDS = ("close", "high", "low", "quote_volume", "taker_quote", "trades", "fill")


@dataclass
class Panel:
    """Each attribute is a DataFrame indexed by decision time, one column per symbol."""

    close: pd.DataFrame
    high: pd.DataFrame
    low: pd.DataFrame
    quote_volume: pd.DataFrame
    taker_quote: pd.DataFrame
    trades: pd.DataFrame
    fill: pd.DataFrame
    funding: pd.DataFrame
    known_funding: pd.DataFrame
    hours: int = 24

    @property
    def index(self) -> pd.DatetimeIndex:
        return self.close.index

    def forward_returns(self) -> pd.DataFrame:
        """Price return earned by a position opened at fill t until fill t+1.

        A contract that stops trading is closed at its last price, so the final
        fall of a delisted coin is not dropped from the results.
        """
        exit_price = self.fill.shift(-1).fillna(self.close.shift(-1))
        ret = exit_price / self.fill - 1
        if len(ret):
            ret.iloc[-1] = float("nan")
        return ret.where(ret.notna(), 0.0).where(self.fill.notna())

    def until(self, end) -> "Panel":
        """Only the information available up to `end` (used by look-ahead tests)."""
        cut = {f: getattr(self, f).loc[:end] for f in (*FIELDS, "funding", "known_funding")}
        return Panel(**cut, hours=self.hours)


def build_panel(data: dict[str, tuple[pd.DataFrame, pd.DataFrame]], hours: int = 24) -> Panel:
    """`data` maps symbol -> (hourly klines, funding)."""
    bars = {s: to_bars(k, hours) for s, (k, _) in data.items()}
    start = min(b.index.min() for b in bars.values())
    end = max(b.index.max() for b in bars.values())
    index = pd.date_range(start, end, freq=f"{hours}h")
    mats = {
        f: pd.DataFrame({s: b[f] for s, b in bars.items()}, index=index).astype("float64") for f in FIELDS
    }
    funding = pd.DataFrame({s: funding_between_fills(data[s][1], index, hours) for s in bars}, index=index)
    known = pd.DataFrame({s: funding_known_at(data[s][1], index, hours) for s in bars}, index=index)
    return Panel(**mats, funding=funding, known_funding=known, hours=hours)


def load_panel(lake: Path, hours: int = 24, symbols: list[str] | None = None) -> Panel:
    """Read the downloaded lake. Contracts without funding history get zero funding."""
    data = {}
    for path in sorted((lake / "klines").glob("*.parquet")):
        symbol = path.stem
        if symbols and symbol not in symbols:
            continue
        fpath = lake / "funding" / f"{symbol}.parquet"
        funding = pd.read_parquet(fpath) if fpath.exists() else pd.DataFrame(columns=["time", "rate"])
        data[symbol] = (pd.read_parquet(path), funding)
    if not data:
        raise FileNotFoundError(f"no data under {lake}; run python -m neptune.data.download")
    return build_panel(data, hours)
