import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd

from scripts import fetch_release_calendar as rc

FOMC_HTML = """
<h4><a>2027 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>January</strong></div><div class="fomc-meeting__date col">26-27</div>
<div class="fomc-meeting__month col"><strong>Apr/May</strong></div><div class="fomc-meeting__date col">30-1</div>
<h4><a>2025 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>March</strong></div><div class="fomc-meeting__date col">18-19*</div>
<div class="fomc-meeting__month col"><strong>August</strong></div><div class="fomc-meeting__date col">22 (notation vote)</div>
"""
HIST_2020 = "<p>January 28-29 Meeting - 2020</p><p>March 15 (unscheduled) Meeting - 2020</p><p>April 28-29 Meeting - 2020"


def fake_alfred(release, calls):
    """Vintage CSV server: reference month m (YYYY-MM) is present from vintage release[m] on."""
    def get(url):
        calls.append(url)
        q = parse_qs(urlparse(url).query)
        series = q["id"][0].split(",")[0]
        dates = q["vintage_date"][0].split(",")
        obs = ["2019-06-01"] + [m + "-01" for m in sorted(release)]
        lines = ["observation_date," + ",".join(f"{series}_{d.replace('-', '')}" for d in dates)]
        for o in obs:
            cells = ["1.0" if o == "2019-06-01" or release[o[:7]] <= d else "" for d in dates]
            lines.append(o + "," + ",".join(cells))
        return ("\n".join(lines) + "\n").encode()
    return get


class ReleaseCalendarTest(unittest.TestCase):
    def test_first_vintage_found_by_weekly_then_daily_scan_and_cached(self):
        release = {"2020-01": "2020-02-13", "2020-02": "2020-03-11", "2020-03": "2020-04-10"}
        calls = []
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            got, n = rc.release_dates("CPIAUCSL", "2020-01-01", "2020-05-01", list(release) + ["2020-04"], out,
                                      fake_alfred(release, calls), workers=1)
            self.assertEqual(got, {**release, "2020-04": None})
            self.assertEqual(n, len(calls))
            k = len(calls)
            rc.release_dates("CPIAUCSL", "2020-01-01", "2020-05-01", list(release), out,
                             fake_alfred(release, calls), workers=1)
            self.assertEqual(len(calls), k)                     # bodies come from the raw cache

    def test_html_body_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                rc.vintages("CPIAUCSL", ["2020-01-01"], Path(d), lambda u: b"<html>Access Denied</html>")
            self.assertFalse(any(Path(d).rglob("*.csv")))

    def test_fomc_page_parsing_takes_the_statement_day_and_skips_notation_votes(self):
        pages = rc.parse_fomc(FOMC_HTML)
        self.assertEqual(rc.statement_day(2027, *pages[2027][1]), "2027-05-01")
        rows, notes, mismatch = rc.fomc_rows(pages, rc.parse_fomc_2020(HIST_2020), [])
        days = {(r["event_type"], r["release_local"][:10]) for r in rows}
        self.assertIn(("FOMC", "2027-01-27"), days)
        self.assertIn(("FOMC", "2025-03-19"), days)
        self.assertIn(("FOMC", "2020-01-29"), days)
        self.assertIn(("FOMC_UNSCHEDULED", "2020-03-15"), days)
        self.assertNotIn(("FOMC", "2025-08-22"), days)
        self.assertEqual(len(notes), 1)
        r = next(r for r in rows if r["release_local"].startswith("2027-01-27"))
        self.assertEqual(r["release_ts_utc"], "2027-01-27T19:00:00Z")   # 14:00 EST

    def test_macro_rows_use_830_et_unless_the_bls_schedule_says_otherwise(self):
        rows, skipped = rc.macro_rows("CPI", "CPIAUCSL", "Consumer Price Index",
                                      {"2024-08": "2024-09-11", "2024-09": "2024-10-10", "2025-10": None},
                                      {("Consumer Price Index", "2024-10-10"): "10:00"})
        self.assertEqual(skipped, ["2025-10"])
        self.assertEqual(rows[0]["release_ts_utc"], "2024-09-11T12:30:00Z")   # 08:30 EDT
        self.assertEqual(rows[1]["release_ts_utc"], "2024-10-10T14:00:00Z")
        self.assertIn("BLS schedule", rows[1]["source_detail"])
        self.assertEqual(list(pd.DataFrame(rows).columns), rc.COLS)


if __name__ == "__main__":
    unittest.main()
