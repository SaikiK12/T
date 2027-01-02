import pathlib
import sys
import tempfile
import unittest

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import run_oi_absorb_deribit as r  # noqa: E402


class ChainLoad(unittest.TestCase):
    def test_missing_folder_lists_no_hours(self):
        self.assertEqual(r.hour_files(pathlib.Path(tempfile.mkdtemp()) / "absent"), [])

    def test_count_does_not_need_parquet_contents(self):
        folder = pathlib.Path(tempfile.mkdtemp())
        day = folder / "2027-01-08"
        day.mkdir()
        (day / "00.parquet").write_bytes(b"not-a-real-parquet")
        files = r.hour_files(folder)
        self.assertEqual(len(files), 1)

    def test_eoh_sums_call_and_put_oi_by_strike(self):
        folder = pathlib.Path(tempfile.mkdtemp())
        path = folder / "00.parquet"
        pd.DataFrame({
            "ts": [1_700_000_000_000] * 3,
            "base": ["BTC", "BTC", "BTC"],
            "strike": [100.0, 100.0, 110.0],
            "oi": [10.0, 5.0, 2000.0],
        }).to_parquet(path, index=False)
        eoh = r.eoh_from_chain([path], "BTC")
        by = dict(zip(eoh["strike"], eoh["openinterest_contracts"]))
        self.assertEqual(by[100.0], 15.0)
        self.assertEqual(by[110.0], 2000.0)


if __name__ == "__main__":
    unittest.main()
