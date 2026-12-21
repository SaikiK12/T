import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd

from scripts import fetch_deribit_daily_windows as fw

MS = 1_000_000


def tr(i, ts, block=False):
    x = {"trade_id": str(i), "timestamp": ts, "instrument_name": "BTC-27DEC24-100000-C", "direction": "buy",
         "amount": 1.0, "contracts": 1.0, "iv": 50.0, "price": 0.01, "mark_price": 0.0101, "index_price": 1e5,
         "trade_seq": i, "tick_direction": 1}
    if block:
        x.update(block_trade_id=f"BLOCK-{i}", block_trade_leg_count=2, block_rfq_id=7)
    return x


def pager(all_trades, size, calls):
    def get(url):
        q = parse_qs(urlparse(url).query)
        calls.append(url)
        a, b = int(q["start_timestamp"][0]), int(q["end_timestamp"][0])
        hit = [x for x in all_trades if a <= x["timestamp"] <= b]
        return {"trades": hit[:size], "has_more": len(hit) > size}
    return get


def ts(s):
    return int(pd.Timestamp(s).value // MS)


class DailyWindowsTest(unittest.TestCase):
    def test_window_is_seven_to_eleven_utc_with_an_inclusive_api_end(self):
        a, b = fw.window("2025-01-02")
        self.assertEqual(a, ts("2025-01-02 07:00"))
        self.assertEqual(b, ts("2025-01-02 11:00") - 1)

    def test_month_days_clip_to_start_and_end(self):
        self.assertEqual(fw.month_days("2024-11", "2024-11-21", "2026-12-20")[0], "2024-11-21")
        self.assertEqual(len(fw.month_days("2024-11", "2024-11-21", "2026-12-20")), 10)
        self.assertEqual(fw.month_days("2026-12", "2024-11-21", "2026-12-20")[-1], "2026-12-20")

    def test_month_keeps_window_trades_once_with_every_field_and_resumes(self):
        rows = [tr(1, ts("2025-01-01 06:59:59.999")), tr(2, ts("2025-01-01 07:00")), tr(3, ts("2025-01-01 07:00")), tr(7, ts("2025-01-01 09:00")),
                tr(4, ts("2025-01-01 10:59:59.999"), block=True), tr(5, ts("2025-01-01 11:00")),
                tr(6, ts("2025-01-02 08:00"))]
        calls = []
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            left = fw.main(["--currencies", "BTC", "--start", "2025-01-01", "--end", "2025-01-03"], out=out,
                           get=pager(rows, 3, calls))
            self.assertEqual(left, 0)
            df = pd.read_parquet(out / "BTC" / "2025-01.parquet")
            self.assertEqual(df.trade_id.tolist(), ["2", "3", "7", "4", "6"])
            self.assertEqual(df.block_trade_id.dropna().tolist(), ["BLOCK-4"])
            self.assertIn("mark_price", df.columns)
            man = json.loads((out / "manifest.json").read_text())
            days = man["months"]["BTC/2025-01"]["days"]
            self.assertEqual({k: v["trades"] for k, v in days.items()},
                             {"2025-01-01": 4, "2025-01-02": 1, "2025-01-03": 0})
            n = len(calls)
            fw.main(["--currencies", "BTC", "--start", "2025-01-01", "--end", "2025-01-03"], out=out,
                    get=pager(rows, 3, calls))
            self.assertEqual(len(calls), n)                    # a written month is not fetched again

    def test_frame_has_a_fixed_schema_on_an_empty_month(self):
        df = fw.frame([])
        self.assertEqual(list(df.columns), list(fw.COLS))
        self.assertEqual(len(df), 0)


if __name__ == "__main__":
    unittest.main()
