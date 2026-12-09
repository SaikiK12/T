import csv
import tempfile
import unittest
from pathlib import Path

from scripts import pendle_accounting_assets as pa

MKT = "0x" + "a" * 40
SY, PT, YT, USDC = ("0x" + c * 40 for c in "bcde")


def w_addr(a):
    return "0" * 24 + a[2:]


def w_int(n):
    return f"{n:064x}"


def abi_string(s):
    b = s.encode().hex()
    return "0x" + w_int(32) + w_int(len(s)) + b.ljust(64, "0")


def fake(to, data):
    if to == MKT and data == pa.SEL["readTokens"]:
        return "0x" + w_addr(SY) + w_addr(PT) + w_addr(YT), ""
    if to == SY and data == pa.SEL["assetInfo"]:
        return "0x" + w_int(0) + w_addr(USDC) + w_int(6), ""
    if to == USDC and data == pa.SEL["symbol"]:
        return abi_string("USDC"), ""
    if to == SY and data == pa.SEL["yieldToken"]:
        return "0x" + w_addr(USDC), ""
    if to == USDC and data == pa.SEL["name"]:
        return "0x" + "USD Coin".encode().hex().ljust(64, "0"), ""  # bytes32 form
    return None, "execution reverted"


class AccountingTests(unittest.TestCase):
    def test_reads_chain_and_checks_api(self):
        with tempfile.TemporaryDirectory() as d:
            census = Path(d) / "c.csv"
            census.write_text("market\n" + MKT + "\n" + "0x" + "f" * 40 + "\n")
            lists = {"false": [{"address": MKT, "accountingAsset": "1-" + USDC}]}
            out = Path(d) / "o.csv"
            pa.run(census, lists, out, call=fake)
            got = list(csv.DictReader(open(out)))
        a, b = got
        self.assertEqual((a["sy"], a["pt"], a["asset"], a["asset_type"], a["asset_decimals"]), (SY, PT, USDC, "0", "6"))
        self.assertEqual((a["asset_symbol"], a["asset_name"], a["api_match"], a["listed"]), ("USDC", "USD Coin", "yes", "yes"))
        self.assertEqual((a["yield_token"], a["yield_symbol"]), (USDC, "USDC"))
        self.assertEqual((b["listed"], b["error"][:10]), ("no", "readTokens"))

    def test_decode_string_forms(self):
        self.assertEqual(pa.decode_string(abi_string("sUSDe")), "sUSDe")
        self.assertEqual(pa.decode_string("0x" + b"DAI".hex().ljust(64, "0")), "DAI")
        self.assertEqual(pa.decode_string("0x"), "")


if __name__ == "__main__":
    unittest.main()
