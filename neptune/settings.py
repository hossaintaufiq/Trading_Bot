"""Configuration from the environment (and a local .env that is never committed)."""
import os
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_env(path: Path = ROOT / ".env") -> None:
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.strip().startswith("#"):
                os.environ.setdefault(key.strip(), value.strip())


def journal(mode: str) -> Path:
    """Paper, testnet and live keep separate journals."""
    return Path(os.environ.get("NEPTUNE_STATE_DIR", ROOT / "storage" / "state")) / f"{mode}.db"


def starting_cash() -> Decimal:
    return Decimal(os.environ.get("NEPTUNE_PAPER_CASH", "1000"))
