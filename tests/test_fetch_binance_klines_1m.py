import datetime as dt
import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import fetch_binance_klines_1m as f


def zipped(text, name="BTCUSDT-1m-2024-01.csv"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(name, text)
    return b.getvalue()


class Resp:
    def __init__(self, status, content):
        self.status_code, self.content = status, content

    def raise_for_status(self):
        if self.status_code >= 400:
            raise IOError(self.status_code)


class Session:
    def __init__(self, by_url):
        self.by_url = by_url

    def get(self, u, **kw):
        return self.by_url[u]


class KlinesTests(unittest.TestCase):
    def test_url_build(self):
        self.assertEqual(f.url("um", "BTCUSDT", "2024-01"),
                         "https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2024-01.zip")
        self.assertEqual(f.url("spot", "ETHUSDT", "2026-12-03"),
                         "https://data.binance.vision/data/spot/daily/klines/ETHUSDT/1m/ETHUSDT-1m-2026-12-03.zip")
        with self.assertRaises(ValueError):
            f.url("um", "BTCUSDT", "2020-12")

    def test_periods_monthly_then_daily(self):
        p = f.periods("2026-10", dt.date(2026, 12, 3))
        self.assertEqual(p, ["2026-10", "2026-11", "2026-12-01", "2026-12-02"])
        with self.assertRaises(ValueError):
            f.periods("2020-06", dt.date(2021, 1, 2))

    def test_checksum_parsing(self):
        h = "21EEAC04a76a7a35b10467e5e752fb2f8cff77cdeb57df6b50a23ce8d69bb190"
        self.assertEqual(f.parse_checksum(f"{h}  BTCUSDT-1m-2024-01.zip\n"), (h.lower(), "BTCUSDT-1m-2024-01.zip"))
        with self.assertRaises(ValueError):
            f.parse_checksum("<html>not found</html>")

    def test_count_rows_skips_header(self):
        data = zipped("open_time,open,high,low,close\n1704067200000,1,2,0,1\n1704067260000,1,2,0,1\n")
        self.assertEqual(f.count_rows(data), (2, 1704067200000, 1704067260000))
        self.assertEqual(f.time_unit(1735689600000000), "us")
        self.assertEqual(f.time_unit(1704067200000), "ms")

    def test_job_verifies_checksum(self):
        data = zipped("1704067200000,1,2,0,1\n")
        u = f.url("um", "BTCUSDT", "2024-01")
        good = f"{hashlib.sha256(data).hexdigest()}  BTCUSDT-1m-2024-01.zip".encode()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "data" / "binance_1m"
            old, f.ROOT = f.ROOT, Path(d)
            try:
                e = f.job("um", "BTCUSDT", "2024-01", Session({u: Resp(200, data), u + ".CHECKSUM": Resp(200, good)}),
                          root)
                self.assertEqual((e["status"], e["checksum_ok"], e["rows"]), ("ok", True, 1))
                self.assertTrue(f.is_done(e, Path(d)))
                bad = Session({u: Resp(200, data), u + ".CHECKSUM": Resp(200, ("0" * 64 + "  x").encode())})
                e2 = f.job("um", "BTCUSDT", "2024-01", bad, Path(d) / "other")
                self.assertEqual((e2["status"], e2["checksum_ok"]), ("error", False))
                e3 = f.job("um", "BTCUSDT", "2024-01", Session({u: Resp(404, b"")}), root)
                self.assertEqual(e3["status"], "missing")
            finally:
                f.ROOT = old


if __name__ == "__main__":
    unittest.main()
