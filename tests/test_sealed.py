"""lab/sealed.py on the lists the lab really holds."""
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from lab import sealed


class Sealed(unittest.TestCase):
    def test_the_four_coins_of_l178_are_refused(self):
        r = sealed.reserved("kraken")
        self.assertEqual(len(r), 31)
        for c in ("CRO", "CSPR", "MNT", "ZIG"):
            self.assertIn(f"PF_{c}USD", r)
            with self.assertRaises(PermissionError):
                sealed.check("kraken", ["PF_XBTUSD", f"PF_{c}USD"])
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(sealed.open_only("kraken", ["PF_XBTUSD", "PF_CROUSD", "PF_SOLUSD"]), ["PF_XBTUSD", "PF_SOLUSD"])
        self.assertIn("1 reserved", out.getvalue())
        sealed.check("kraken", ["PF_XBTUSD", "PF_SOLUSD"])

    def test_a_coin_with_an_open_file_may_be_read(self):
        with tempfile.TemporaryDirectory() as t:
            Path(t, "x_hist.json").write_text(json.dumps({"file_hashes": {"reserved/candles_1d/A.parquet": "", "open/candles_1d/A.parquet": "", "reserved/candles_1d/B.parquet": "", "reserved/README.md": ""}}))
            Path(t, "y_hist.json").write_text(json.dumps({"file_hashes": {"open/candles_1d/A.parquet": ""}}))
            self.assertEqual(sealed.reserved("x", t), {"B"})
            with self.assertRaises(ValueError):                                  # no list is not the same as nothing reserved
                sealed.reserved("y", t)


if __name__ == "__main__":
    unittest.main()
