import io
import zipfile

import pandas as pd

from neptune.data import download, parse
from neptune.data.universe import is_crypto_perp


def make_zip(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.csv", text)
    return buf.getvalue()


ROW = "1700000000000,1,2,0.5,1.5,10,1700003599999,15,7,6,9,0\n"
HEADER = "open_time,open,high,low,close,volume,close_time,quote_volume,count,tbv,tbqv,ignore\n"


def test_klines_with_and_without_header_match():
    a = parse.klines(make_zip(ROW))
    b = parse.klines(make_zip(HEADER + ROW))
    pd.testing.assert_frame_equal(a, b)
    assert str(a["open_time"].dt.tz) == "UTC"
    assert a["taker_quote"].iloc[0] == 9


def test_funding_parse():
    df = parse.funding(make_zip("calc_time,funding_interval_hours,last_funding_rate\n1700000000000,8,0.0001\n"))
    assert df["rate"].iloc[0] == 0.0001


def test_universe_filter():
    assert is_crypto_perp("BTCUSDT")
    assert not is_crypto_perp("BTCUSDT_240329")
    assert not is_crypto_perp("TSLAUSDT")
    assert not is_crypto_perp("BTCBUSD")


def test_month_filter():
    keys = ["a/X-1h-2019-12.zip", "a/X-1h-2020-01.zip", "a/X-1h-2026-12.zip", "a/X-1h-2020-01.zip.CHECKSUM"]
    assert download.months_in_range(keys, "2026-11") == ["a/X-1h-2020-01.zip"]
