"""Lookahead spot-check of lab/daily.py and lab/panel.py: change every input known after time t (every numeric column
of every file, or drop those rows altogether, as a delisting would) and assert that every output at or before t is
unchanged. tests/test_daily.py already doubles prices and shifts funding after a cut; this changes every column of
every source the fixtures hold (volumes, counts, marks, premiums, Gate, KuCoin, macro) and also truncates the future.
"""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from lab import daily, panel
from tests import test_daily as td

H, DAY = 3_600_000, 86_400_000


def bar_ms(path):
    """How long after its stamp t a row of this file is known: a bar ends one bar length after its open; a
    settlement or a dated value is known at t."""
    s = str(path)
    return H if "_1h" in s else DAY if "_1d" in s else 0


def perturb_tree(root, cut, mode, seed=11):
    """Every parquet under root: rows known after `cut` get every numeric column but t changed (mode 'values') or are
    dropped (mode 'drop')."""
    rng = np.random.default_rng(seed)
    n = 0
    for p in sorted(Path(root).rglob("*.parquet")):
        d = pd.read_parquet(p)
        if "t" not in d:
            continue
        t = d.t.astype("int64")
        if not bar_ms(p):                                            # settlements count at the minute (daily.settle_row)
            t = (t + 30_000) // 60_000 * 60_000
        late = t + bar_ms(p) > cut
        if not late.any():
            continue
        n += int(late.sum())
        if mode == "drop":
            d = d[~late]
        else:
            for c in d.columns:
                if c == "t" or not np.issubdtype(d[c].dtype, np.number):
                    continue
                x = d[c].to_numpy(np.float64).copy()
                x[late.to_numpy()] = x[late.to_numpy()] * np.exp(rng.normal(0, 0.5, int(late.sum()))) + rng.normal(
                    0, 1e-3, int(late.sum()))
                d[c] = x.astype(d[c].dtype) if np.issubdtype(d[c].dtype, np.floating) else x
        d.to_parquet(p)
    return n


class DailyLookahead(unittest.TestCase):
    CUT = td.ms("2021-02-01")                                       # the decision instant of the last row checked

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            td.fixture(tmp)
            cls.base = daily.build(tmp, end="2021-02-15", workers=2, log=lambda *a: None)

    def check(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            td.fixture(tmp)
            self.assertGreater(perturb_tree(tmp, self.CUT, mode), 1000)
            other = daily.build(tmp, end="2021-02-15", workers=2, log=lambda *a: None)
        last = pd.Timestamp(self.CUT, unit="ms").date()            # row D is the decision at 00:00 of day D
        for a, b in ((self.base[0], other[0]), (self.base[1], other[1])):
            a = a.set_index([c for c in ("day", "perp") if c in a])
            b = b.set_index([c for c in ("day", "perp") if c in b])
            ka = a.index.get_level_values(0) <= last
            kb = b.index.get_level_values(0) <= last
            self.assertGreater(int(ka.sum()), 30)
            pd.testing.assert_frame_equal(a[ka], b[kb])
        self.assertFalse(self.base[0].equals(other[0]))            # the change reached later rows

    def test_every_future_value_changed(self):
        self.check("values")

    def test_the_future_removed(self):
        self.check("drop")


def panel_root(root, symbols=("AAAUSDT", "BBBUSDT", "CCCUSDT"), days=20, seed=4):
    rng = np.random.default_rng(seed)
    t0 = panel.ms(panel.START)
    n = days * 24
    t = t0 + np.arange(n) * H
    for j, s in enumerate(symbols):
        px = (10 + j) * np.exp(np.cumsum(rng.normal(0, 0.004, n)))
        keep = np.ones(n, bool)
        if j == 2:
            keep[:40] = False                                        # listed later
        d = pd.DataFrame({"t": t, "open": px, "high": px * 1.002, "low": px * 0.998, "close": px,
                          "volume": rng.uniform(1, 9, n), "quote_volume": rng.uniform(10, 90, n) * (j + 1),
                          "count": rng.integers(1, 50, n).astype(float), "taker_buy_volume": rng.uniform(0, 1, n),
                          "taker_buy_quote_volume": rng.uniform(0, 9, n)})[keep]
        td.write(root, f"klines_1h/{s}.parquet", d)
        td.write(root, f"premiumIndexKlines_1h/{s}.parquet",
                 pd.DataFrame({"t": t[keep], "close": rng.normal(0, 1e-4, int(keep.sum()))}))
        ft = np.arange(t0, t0 + n * H, 8 * H) + 2
        td.write(root, f"fundingRate/{s}.parquet", pd.DataFrame({"t": ft, "rate": rng.normal(1e-4, 1e-4, len(ft))}))
    return t0, symbols


def panel_outputs(root, symbols, end="2021-01-20"):
    p = panel.load_panel(list(symbols), root=root, end=end)
    out = {f"f:{k}": v for k, v in p.f.items()}
    out["liquidity_rank"] = panel.liquidity_rank(p, window=48)
    for k in (4, 8, 24):
        for name, x in panel.resample(p, k).items():
            out[f"align{k}:{name}"] = panel.align(x, k)
    return p, out


class PanelLookahead(unittest.TestCase):
    I = 250                                                          # hour row 250: mid 4h, 8h and daily bars

    def check(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            t0, syms = panel_root(tmp)
            p0, base = panel_outputs(tmp, syms)
            cut = int(p0.t[self.I]) + H                              # row I may use data through the end of bar I
            self.assertGreater(perturb_tree(tmp, cut, mode), 500)
            p1, other = panel_outputs(tmp, syms)
        np.testing.assert_array_equal(p0.t, p1.t)
        changed = 0
        for k, x in base.items():
            np.testing.assert_array_equal(x[: self.I + 1], other[k][: self.I + 1], err_msg=k)
            changed += not np.array_equal(x[self.I + 1:], other[k][self.I + 1:], equal_nan=True)
        self.assertGreater(changed, 10)                              # the change reached later rows

    def test_every_future_value_changed(self):
        self.check("values")

    def test_the_future_removed(self):
        self.check("drop")


if __name__ == "__main__":
    unittest.main()
