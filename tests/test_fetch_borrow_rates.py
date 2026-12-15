import importlib.util
import json
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("fbr", Path(__file__).resolve().parent.parent / "scripts" / "fetch_borrow_rates.py")
fbr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fbr)


class Parse(unittest.TestCase):
    def test_aave_rows_and_utilization(self):
        body = json.dumps({"status": "success", "data": [
            {"timestamp": "2023-02-06T23:01:24.670Z", "totalSupplyUsd": 200, "totalBorrowUsd": 150, "apyBase": 1.8,
             "apyBaseBorrow": 3.0},
            {"timestamp": "2023-02-07T23:01:03.756Z", "totalSupplyUsd": 0, "totalBorrowUsd": 0, "apyBase": None,
             "apyBaseBorrow": None}]}).encode()
        rows = fbr.parse_aave(body)
        self.assertEqual(rows[0], {"date": "2023-02-06", "supply_apy": 1.8, "borrow_apy": 3.0, "supply_usd": 200,
                                   "borrow_usd": 150, "utilization": 0.75})
        self.assertIsNone(rows[1]["utilization"])

    def test_bfx_sorted_and_cut_at_the_seal(self):
        after = int(fbr.BFX_END.timestamp() * 1000) + 1
        body = json.dumps([[1700006400000, 2e-4, 3e-4, 4e-4, 1e-4, 10.0], [1699920000000, 1e-4, 2e-4, 3e-4, 1e-5, 5.0],
                           [after, 9.0, 9.0, 9.0, 9.0, 9.0]]).encode()
        rows = fbr.parse_bfx(body)
        self.assertEqual([r["date"] for r in rows], ["2023-11-14", "2023-11-15"])
        self.assertEqual(rows[1]["close"], 3e-4)

    def test_bfx_url_ends_at_the_seal(self):
        self.assertIn("end=1795046399000", fbr.bfx_url("fUSD", 0))


if __name__ == "__main__":
    unittest.main()
