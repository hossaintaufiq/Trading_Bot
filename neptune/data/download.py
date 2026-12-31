"""Download hourly klines and funding history into storage/lake.

Usage: python -m neptune.data.download [--end 2026-11] [SYMBOL ...]
Re-running skips symbols already on disk.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pandas as pd

from neptune.data import archive, parse
from neptune.data.universe import is_crypto_perp

LAKE = Path(__file__).resolve().parents[2] / "storage" / "lake"
START = "2020-01"


def months_in_range(keys: list[str], end: str) -> list[str]:
    """Zip keys whose YYYY-MM suffix lies within [START, end]."""
    return [k for k in keys if k.endswith(".zip") and START <= k[-11:-4] <= end]


def fetch_dataset(client, pool, symbol: str, kind: str, end: str) -> pd.DataFrame | None:
    prefix = f"{archive.ROOT}/klines/{symbol}/1h/" if kind == "klines" else f"{archive.ROOT}/fundingRate/{symbol}/"
    keys = months_in_range(archive.list_keys(client, prefix), end)
    if not keys:
        return None
    parser = parse.klines if kind == "klines" else parse.funding
    frames = list(pool.map(lambda k: parser(archive.download(client, k)), keys))
    time_col = "open_time" if kind == "klines" else "time"
    df = pd.concat(frames, ignore_index=True)
    return df.drop_duplicates(time_col).sort_values(time_col).reset_index(drop=True)


def fetch_symbol(client, pool, symbol: str, end: str) -> None:
    for kind in ("klines", "funding"):
        path = LAKE / kind / f"{symbol}.parquet"
        if path.exists():
            continue
        df = fetch_dataset(client, pool, symbol, kind, end)
        if df is None:
            continue
        tmp = path.with_suffix(".part")
        df.to_parquet(tmp, compression="zstd", index=False)
        tmp.replace(path)


def all_symbols(client) -> list[str]:
    folders = archive.list_keys(client, f"{archive.ROOT}/klines/", folders=True)
    names = [f.rstrip("/").rsplit("/", 1)[-1] for f in folders]
    return [s for s in names if is_crypto_perp(s)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--end", default="2026-11", help="last month to include, YYYY-MM")
    ap.add_argument("symbols", nargs="*")
    args = ap.parse_args()
    for kind in ("klines", "funding"):
        (LAKE / kind).mkdir(parents=True, exist_ok=True)
    limits = httpx.Limits(max_connections=32)
    with httpx.Client(timeout=60, limits=limits) as client, ThreadPoolExecutor(24) as pool:
        symbols = args.symbols or all_symbols(client)
        print(f"{len(symbols)} symbols", flush=True)
        for i, symbol in enumerate(symbols, 1):
            try:
                fetch_symbol(client, pool, symbol, args.end)
            except Exception as exc:  # report and carry on; a re-run fills gaps
                print(f"FAILED {symbol}: {exc!r}", flush=True)
            if i % 25 == 0:
                print(f"{i}/{len(symbols)}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
