"""fetch_gas_costs: the growthepie body parser and the cached run, on synthetic bodies (no network)."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts import fetch_gas_costs as f


def body(rows, types=("unix", "usd", "eth")):
    return json.dumps({"last_updated_utc": "2026-12-21T00:00:00Z",
                       "details": {"timeseries": {"daily": {"types": list(types), "data": rows}}}}).encode()


class Parse(unittest.TestCase):
    def test_rows(self):
        df = f.parse("base", body([[1735689600000, 0.02, 6e-6], [1735776000000, 0.03, 7e-6]]))
        self.assertEqual(list(df.columns), ["chain", "date", "median_usd", "median_eth"])
        self.assertEqual(str(df.date.iloc[0].date()), "2025-01-01")
        self.assertEqual(df.median_usd.tolist(), [0.02, 0.03])

    def test_rejects_other_layouts(self):
        with self.assertRaises(ValueError):
            f.parse("base", body([[1735689600000, 0.02, 6e-6]], types=("unix", "eth", "usd")))
        with self.assertRaises(ValueError):
            f.parse("base", body([[1735689600000, 0.02, 6e-6], [1735689600000, 0.03, 7e-6]]))

    def test_main_uses_cached_bodies(self):
        calls = []

        def get(url):
            calls.append(url)
            return body([[1735689600000, 0.5, 1e-4]])

        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            m = f.main(out=out, get=get)
            self.assertEqual(m["requests"], 3)
            self.assertEqual(f.main(out=out, get=get)["requests"], 0)
            self.assertEqual(len(calls), 3)
            self.assertTrue((out / "gas.csv").read_text().startswith("chain,date,median_usd,median_eth"))


if __name__ == "__main__":
    unittest.main()
