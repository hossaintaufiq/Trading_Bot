"""Which contracts count as crypto perpetuals."""
import re

# Stablecoin, index and non-crypto (equity, metal, FX, commodity) contracts.
EXCLUDED = {
    "USDCUSDT", "BUSDUSDT", "TUSDUSDT", "FDUSDUSDT", "USDPUSDT", "EURUSDT", "GBPUSDT",
    "BTCDOMUSDT", "DEFIUSDT", "BLUEBIRDUSDT", "FOOTBALLUSDT",
    "XAUUSDT", "XAGUSDT", "XPTUSDT", "XPDUSDT", "PAXGUSDT", "XAUTUSDT", "COPPERUSDT",
    "CLUSDT", "BZUSDT", "NATGASUSDT",
    "TSLAUSDT", "AAPLUSDT", "NVDAUSDT", "MSFTUSDT", "AMZNUSDT", "GOOGLUSDT", "METAUSDT",
    "COINUSDT", "MSTRUSDT", "HOODUSDT", "INTCUSDT", "PLTRUSDT", "CRCLUSDT", "AMDUSDT",
    "QQQUSDT", "SPYUSDT", "EWYUSDT", "EWJUSDT", "SNDKUSDT", "MUUSDT", "TSMUSDT",
}


def is_crypto_perp(symbol: str) -> bool:
    """USDT-margined perpetual on a crypto asset; dated futures carry an underscore."""
    return bool(re.fullmatch(r"[A-Z0-9]+USDT", symbol)) and symbol not in EXCLUDED
