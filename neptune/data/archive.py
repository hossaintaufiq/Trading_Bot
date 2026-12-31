"""Client for Binance's public data archive (data.binance.vision).

The archive keeps delisted contracts, so a universe built from it does not
silently drop the coins that died.
"""
import re
import time

import httpx

LISTING = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FILES = "https://data.binance.vision"
ROOT = "data/futures/um/monthly"


def _get(client: httpx.Client, url: str, **kw) -> httpx.Response:
    """GET with retries for transient network and server errors."""
    for attempt in range(5):
        try:
            r = client.get(url, **kw)
            if r.status_code < 500 and r.status_code != 429:
                r.raise_for_status()
                return r
        except httpx.TransportError:
            pass
        time.sleep(2**attempt)
    raise RuntimeError(f"giving up on {url}")


def list_keys(client: httpx.Client, prefix: str, folders: bool = False) -> list[str]:
    """All object keys (or sub-folders) under a prefix, following pagination."""
    out: list[str] = []
    marker = ""
    while True:
        xml = _get(client, LISTING, params={"delimiter": "/", "prefix": prefix, "marker": marker}).text
        if folders:
            page = re.findall(r"<CommonPrefixes><Prefix>([^<]+)</Prefix>", xml)
        else:
            page = re.findall(r"<Key>([^<]+)</Key>", xml)
        out.extend(page)
        if "<IsTruncated>true</IsTruncated>" not in xml:
            return out
        nxt = re.search(r"<NextMarker>([^<]+)</NextMarker>", xml)
        marker = nxt.group(1) if nxt else page[-1]


def download(client: httpx.Client, key: str) -> bytes:
    return _get(client, f"{FILES}/{key}").content
