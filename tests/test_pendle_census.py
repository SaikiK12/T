import csv
import tempfile
import unittest
from pathlib import Path

from scripts import pendle_census as pc

M1 = "0x" + "a" * 40
M2 = "0x" + "b" * 40
PT1 = "0x" + "c" * 40
PT2 = "0x" + "d" * 40


def log(market, pt, block, ts):
    return {"topics": ["0xtopic", "0x" + "0" * 24 + market[2:], "0x" + "0" * 24 + pt[2:]],
            "blockNumber": hex(block), "timeStamp": hex(ts), "transactionHash": "0xtx"}


class Fake:
    def __init__(self):
        self.urls = []

    def __call__(self, url, pause=0):
        self.urls.append(url)
        if "getLogs" in url:
            if pc.FACTORIES[0][1] in url:
                return 200, {"status": "1", "result": [log(M1, PT1, 10, 1669200563)]}
            if pc.FACTORIES[4][1] in url:
                return 200, {"status": "1", "result": [log(M2, PT2, 20, 1700000000)]}
            return 200, {"status": "0", "message": "No logs found", "result": []}
        if "isActive=false" in url:
            return 200, {"markets": [{"chainId": 1, "address": M1, "name": "X", "expiry": "2023-01-01T00:00:00.000Z"},
                                     {"chainId": 42161, "address": M2, "name": "other chain", "expiry": ""}]}
        if "isActive=true" in url:
            return 200, {"markets": []}
        if "/tokens/" in url:
            return 200, {"name": "PT Y 25DEC2025", "symbol": "PT-Y-25DEC2025"}
        if M1 in url:
            return 200, {"total": 3, "timestamp_start": "2022-12-01T00:00:00.000Z",
                         "timestamp_end": "2022-12-31T00:00:00.000Z", "results": [{"impliedApy": 0.1}] * 3}
        return 404, {"message": "market is unsafe", "error": "Not Found", "statusCode": 404}


class CensusTests(unittest.TestCase):
    def test_frame_without_series(self):
        with tempfile.TemporaryDirectory() as d:
            fake = Fake()
            path, rows = pc.run(Path(d), pause=0, get=fake)
            with open(path, newline="") as f:
                got = list(csv.DictReader(f))
            self.assertEqual([r["market"] for r in got], [M1, M2])
            a, b = got
            self.assertEqual((a["factory"], a["pt"], a["listed"], a["hist_days"], a["hist_end"]),
                             ("v1", PT1, "active=false", "3", "2022-12-31"))
            self.assertEqual(a["created_utc"], "2022-11-23T10:49:23Z")
            # the other chain's listing of M2 is not Ethereum's: M2 counts as unlisted
            self.assertEqual((b["listed"], b["hist_status"], b["hist_message"], b["pt_symbol"]),
                             ("no", "404", "market is unsafe", "PT-Y-25DEC2025"))
            # no rate or price column is kept
            self.assertNotIn("impliedApy", path.read_text())
            # a token name is asked only for the unlisted market
            self.assertEqual(sum("/tokens/" in u for u in fake.urls), 1)

    def test_page_cap_refuses(self):
        rows = [log(M1, PT1, 1, 1)] * pc.LOG_CAP
        with self.assertRaises(RuntimeError):
            pc.parse_logs("v5", rows)

    def test_market_in_two_factories_refuses(self):
        def get(url, pause=0):
            if "getLogs" in url:
                return 200, {"result": [log(M1, PT1, 1, 1)]}
            return 200, {"markets": []}
        with tempfile.TemporaryDirectory() as d, self.assertRaises(RuntimeError):
            pc.run(Path(d), pause=0, get=get)


if __name__ == "__main__":
    unittest.main()
