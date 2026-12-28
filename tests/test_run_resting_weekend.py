import hashlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_weekend as r                                                  # noqa: E402

FRI = "2026-05-08"
SAT = int(pd.Timestamp("2026-05-09").value // 10 ** 6)
UP = lambda bp: 100 * np.exp(bp / 1e4)                                           # noqa: E731


def bars(coin, closes, high=None, low=None, friday=SAT):
    """Fifty flat bars at 100, then fourteen: closes in bp; high and low {bar: bp}."""
    out = [(coin, friday + (k - 51) * r.BAR, 100., 100., 100., 100., 1., 9) for k in range(50)]
    for k, c in enumerate(closes):
        h, lo = max((high or {}).get(k, c), c), min((low or {}).get(k, c), c)
        out.append((coin, friday + (k - 1) * r.BAR, UP(c), UP(h), UP(lo), UP(c), 1., 9))
    return pd.DataFrame(out, columns="coin t o h l c v n".split())


def market(*more, common=None, friday=SAT):
    flat = common or [0] * 14
    return pd.concat([bars(f"M{i}", flat, friday=friday) for i in range(6)] + list(more))


class Resting(unittest.TestCase):
    def one(self, p):
        q = r.fills(r.panel(p, [FRI]))
        return q[~q.coin.str.startswith("M")]

    def test_a_short_excursion_fills_the_buy_order_and_its_return_is_the_gain(self):
        q = self.one(market(bars("A", [0] * 14, low={3: -260})))
        self.assertEqual((len(q), q.side.iloc[0], q.bar.iloc[0]), (1, 1, 3))
        self.assertAlmostEqual(q.gain.iloc[0], 200, 6)

    def test_a_touch_without_going_beyond_does_not_fill(self):
        self.assertEqual(len(self.one(market(bars("A", [0] * 14, low={3: -204}, high={5: 204})))), 0)

    def test_news_that_stays_is_a_loss(self):
        q = self.one(market(bars("A", [0] * 6 + [900] * 8)))
        self.assertEqual((len(q), q.side.iloc[0], q.bar.iloc[0]), (1, -1, 6))
        self.assertAlmostEqual(q.gain.iloc[0], -700, 6)

    def test_the_order_follows_the_middle_contract_and_the_hedge_starts_at_the_end_of_the_bar(self):
        common = [0, 0, 150] + [150] * 5 + [350] * 6                             # the market rises in bar 2 and in bar 8
        q = self.one(market(bars("A", common, high={5: 400}), common=common))    # bar 5: 50 beyond its order at 150 + 200
        q = q[q.bar == 5]
        self.assertEqual(q.side.iloc[0], -1)
        self.assertAlmostEqual(q.bare.iloc[0], 0, 6)                             # sold at 350, bought back at 350
        self.assertAlmostEqual(q.gain.iloc[0], 200, 6)                           # the index bought at 150 made 200

    def test_a_common_jump_fills_at_a_price_that_the_market_has_left(self):
        common = [0, 0] + [400] * 12
        q = self.one(market(bars("A", common), common=common))
        self.assertAlmostEqual(q.gain.iloc[0], -200, 6)                          # sold at 200, worth 400, hedged too late

    def test_an_order_whose_price_is_already_passed_waits_at_the_last_price(self):
        q = self.one(market(bars("A", [0, 204] + [204] * 3 + [230] + [50] * 8, high={5: 260})))
        self.assertAlmostEqual(q[q.side < 0].bare.iloc[0], 204 - 50, 6)

    def test_nothing_after_monday_midnight_and_one_fill_a_side(self):
        self.assertEqual(len(self.one(market(bars("A", [0] * 14, low={13: -900})))), 0)
        self.assertEqual(len(self.one(market(bars("A", [0] * 14, low={3: -260, 7: -300}, high={9: 300})))), 2)

    def test_the_first_bar_can_fill_and_the_exit_is_the_last_trade_before_four(self):
        q = self.one(market(bars("A", [0] * 13 + [-30], low={1: -260})))
        self.assertEqual((len(q), q.bar.iloc[0]), (1, 1))
        self.assertAlmostEqual(q.bare.iloc[0], 170, 6)

    def test_a_contract_too_young_or_without_a_trade_on_friday_evening_is_left_out(self):
        a = bars("A", [0] * 14, low={3: -260})
        self.assertEqual(len(self.one(market(a[a.t > SAT - 6 * 24 * r.HOUR]))), 0)
        self.assertEqual(len(self.one(market(a.assign(n=a.n.where(a.t != SAT - r.BAR, 0))))), 0)

    def test_the_account_takes_the_first_nineteen(self):
        q = pd.DataFrame({"friday": 1, "coin": [f"{i:02d}" for i in range(25)], "side": 1, "bar": [1] * 10 + [2] * 15, "bare": [100.] * 19 + [-9999.] * 6, "gain": 0.})
        x = r.account(q.sample(frac=1, random_state=1), [1, 2])
        self.assertAlmostEqual(x[1], .15 * 19 * (100 - 7.85))
        self.assertEqual(x[2], 0)
        late = pd.DataFrame({"friday": 1, "coin": ["A"] + [f"B{i:02d}" for i in range(19)], "side": 1, "bar": [9] + [1] * 19, "bare": [-9999.] + [100.] * 19, "gain": 0.})
        self.assertAlmostEqual(r.account(late, [1])[1], .15 * 19 * (100 - 7.85))   # the first by the clock, not by the name

    def test_the_main_bet_on_the_same_account(self):
        d = pd.DataFrame({"friday": 1, "rel": [-100.] * 10 + [300.] * 10 + [-20.], "after": [30.] * 10 + [-10.] * 10 + [999.]})
        self.assertAlmostEqual(r.sunday(d, [1])[1], 1.45 * (30 - 7.85) + 1.45 * (10 - 7.85))
        self.assertAlmostEqual(r.sunday(d[d.rel != 300], [1])[1], 0)
        one = pd.DataFrame({"friday": 1, "rel": [-100., 100.], "after": [50., 0.]})
        self.assertAlmostEqual(r.sunday(one, [1])[1], .15 * (50 - 7.85) + .15 * (0 - 7.85))

    def test_the_words(self):
        x = pd.Series(np.tile([50., 150.], 13))
        self.assertEqual((r.word(x), r.word(-x), r.word(pd.Series(np.tile([-480., 500.], 13)))), ("PAYS", "LOSES", "UNDECIDED"))

    def test_the_read_runs_from_end_to_end_once_and_only_on_the_frozen_page(self):
        days = ["2025-12-12", "2025-12-19", "2026-09-18", "2026-09-25"]
        p = pd.concat([market(bars("A", [0] * 14, low={3: -260 - 10 * i}, friday=s), friday=s) for i, s in enumerate(int(pd.Timestamp(d).value // 10 ** 6) + 24 * r.HOUR for d in days)]).drop_duplicates(subset=["coin", "t"])
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            (lane / "results").mkdir()
            (lane / "PREREG.md").write_text("page")
            (lane / "PREREG.sha256").write_text("0  PREREG.md\n")
            with self.assertRaises(SystemExit):
                r.main("read", lane, lambda part: (p, days))
            (lane / "PREREG.sha256").write_text(hashlib.sha256(b"page").hexdigest() + "  PREREG.md\n")
            with redirect_stdout(StringIO()):
                r.main("read", lane, lambda part: (p, days))
            text = (lane / "results/read.txt").read_text()
            self.assertIn("4 week-ends, 7 to 7 contracts, 4 fills", text)
            self.assertIn("last winter:", text)
            with self.assertRaises(SystemExit):
                r.main("read", lane, lambda part: (p, days))


if __name__ == "__main__":
    unittest.main()
