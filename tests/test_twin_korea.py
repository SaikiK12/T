"""R585: Korea given to R582's rule. Numbers worked out by hand on made-up prices."""
import contextlib
import csv
import datetime as dt
import gzip
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_twin_brazil as B  # noqa: E402
import run_twin_korea as K  # noqa: E402


def weekdays(first: str, n: int) -> list[str]:
    d, out = dt.date.fromisoformat(first), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.strftime("%Y%m%d"))
        d += dt.timedelta(1)
    return out


def folder(lines: dict, breaks: dict | None = None) -> Path:
    """lines: code -> rows (day, close, volume)."""
    at = Path(tempfile.mkdtemp())
    for c, rows in lines.items():
        with gzip.open(at / f"{c}.csv.gz", "wt", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "open", "high", "low", "close", "volume"])
            w.writerows([d, "", "", "", x, v] for d, x, v in rows)
    (at / "pairs.json").write_text(json.dumps({c: dict(ordinary=c[:5] + "0") for c in lines if c[-1] != "0"}))
    (at / "meta.json").write_text(json.dumps({c: dict(breaks=[dict(date=d) for d in (breaks or {}).get(c, [])]) for c in lines}))
    return at


DAYS = weekdays("2023-03-01", 218)                                       # to 2023-12-29
SWAY = [math.exp(0.01 * (t % 2)) for t in range(218)]                       # both classes move by 1% every day, together


def plain(value=1.4e9):
    return [(d, 10_000 * s, value / (10_000 * s)) for d, s in zip(DAYS, SWAY)]


def rare(level, value=1.4e8):
    return [(d, 8_000 * s * level(t), value / (8_000 * s * level(t))) for t, (d, s) in enumerate(zip(DAYS, SWAY))]


class Costs(unittest.TestCase):
    def test_steps_of_price_before_and_after_january_2023(self):
        x = np.array([999, 1000, 4999, 5000, 10_000, 50_000, 100_000, 500_000.0])
        self.assertEqual(K.tick(x, np.zeros(8, bool)).tolist(), [1, 5, 5, 10, 50, 100, 500, 1000])
        x = np.array([1999, 2000, 5000, 19_999, 20_000, 50_000, 199_999, 200_000, 500_000.0])
        self.assertEqual(K.tick(x, np.ones(9, bool)).tolist(), [1, 5, 10, 10, 50, 100, 100, 500, 1000])

    def test_spread_of_a_share_that_moves_one_percent_and_trades_100_000_euros(self):
        x = np.array([r[1] for r in plain()])
        v = 1.4e8 / x                                                      # 0.01 x 100,000 = 1,000, whose cube root is 10: 6 x 1% / 10 = 60 bp
        w = K.spread(x, v, np.ones(218, bool))
        self.assertTrue(np.isnan(w[:20]).all() and not np.isnan(w[20:]).any())
        self.assertAlmostEqual(w[100], 60.0, places=6)
        x[80:] /= 5                                                        # a split in five: the first day of the new unit is no move
        whole = np.arange(218) != 80
        self.assertAlmostEqual(K.spread(x, 1.4e8 / x, whole)[100], 60.0, places=6)
        self.assertGreater(K.spread(x, 1.4e8 / x, np.ones(218, bool))[100], 100)                       # counted as a move, it would

    def test_a_move_counts_for_30_percent_at_most(self):
        w = []
        for up in (math.exp(0.31), 1.6):                                   # 30% once the 1% of every day is off, and 46%
            x = np.array([r[1] for r in plain()])
            x[80:] *= up
            w.append(K.spread(x, 1.4e8 / x, np.ones(218, bool))[100])
        self.assertAlmostEqual(*w, places=9)

    def test_the_new_steps_start_on_25_january_2023(self):
        step = K.guess([(d, 1500.0, 1.0) for d in ("20230120", "20230124", "20230125")], [])[4]
        self.assertEqual([round(s * 1500 / 1e4) for s in step], [5, 5, 1])

    def test_the_day_itself_does_not_help_the_guess(self):
        x, v = np.array([r[1] for r in plain()]), np.full(218, 1e4)
        y, u = x.copy(), v.copy()
        y[150], u[150] = x[150] * 1.2, 9e9
        self.assertEqual(K.spread(x, v, np.ones(218, bool))[150], K.spread(y, u, np.ones(218, bool))[150])

    def test_one_step_at_least(self):
        *_, step, w = K.guess([(d, 1000 * s, 1e12) for d, s in zip(DAYS, SWAY)], [])
        self.assertAlmostEqual(step[100], 10.0)                            # one won on 1,000
        self.assertAlmostEqual(w[100], 10.0)


class Rows(unittest.TestCase):
    def rows(self, at, **kw):
        return {(r["code"], r["date"].replace("-", "")): r for r in K.shares(at, **kw)}

    def test_quotes_tax_and_what_is_free(self):
        at = folder({"005930": plain(), "005935": rare(lambda t: 1)})
        r = self.rows(at)["05935", DAYS[100]]
        self.assertAlmostEqual(1e4 * math.log(r["ask"] / r["last"]), 30.0, places=6)
        self.assertAlmostEqual(1e4 * math.log(r["last"] / r["bid"]), 30.0 + 20.0, places=6)
        self.assertAlmostEqual(r["value"], 1.4e8 / 260, places=3)
        none = self.rows(at, scale=0.0)["05935", DAYS[100]]
        self.assertAlmostEqual(1e4 * math.log(none["last"] / none["bid"]), 20.0, places=6)
        self.assertEqual(none["ask"], none["last"])
        free = self.rows(at, free="0")
        self.assertEqual(free["05930", DAYS[100]]["bid"], free["05930", DAYS[100]]["last"])
        self.assertAlmostEqual(free["05935", DAYS[100]]["bid"], r["bid"])

    def test_no_row_without_a_trade_and_no_quote_at_the_daily_limit(self):
        up = lambda t: 1.299 / math.exp(0.01) if t >= 101 else 1.0          # day 101 closes 29.9% above day 100
        lines = {"005930": plain(), "005935": [(d, x, 0 if t == 90 else v) for t, (d, x, v) in enumerate(rare(up))]}
        r = self.rows(folder(lines))
        self.assertNotIn(("05935", DAYS[90]), r)
        self.assertEqual((r["05935", DAYS[101]]["bid"], r["05935", DAYS[101]]["ask"]), (0.0, 0.0))
        self.assertGreater(r["05935", DAYS[100]]["bid"], 0)
        self.assertGreater(r["05935", DAYS[102]]["bid"], 0)

    def test_the_limit_is_30_percent_both_ways_and_is_not_looked_at_on_the_day_of_a_new_unit(self):
        for level, cut, quoted in ((1.29, [], True), (0.70, [], False), (0.20, [DAYS[101]], True)):
            r = self.rows(folder({"005930": plain(), "005935": rare(lambda t: level / math.exp(0.01) if t >= 101 else 1.0)}, {"005935": cut}))
            self.assertEqual(r["05935", DAYS[101]]["bid"] > 0, quoted)

    def test_two_new_units_and_a_true_move_the_day_after(self):
        days = DAYS[:8]
        other = dict(zip(days, [100, 100, 100, 50, 60, 60, 6, 6.0]))        # cut in two on day 3, a true +20% on day 4, cut in ten on day 6
        by = K.joined(dict.fromkeys(days, 100.0), other, {days[3], days[6]})
        self.assertEqual([round(by[d], 9) for d in days], [1, 1, 1, 2, 2, 2, 20, 20])

    def test_after_a_new_unit_a_day_without_the_ordinary_share_and_the_value_traded(self):
        quiet = [(d, x, 0 if t == 130 else v) for t, (d, x, v) in enumerate(plain())]
        r = self.rows(folder({"005930": quiet, "005935": rare(lambda t: 0.2 if t >= 120 else 1)}, {"005935": [DAYS[120]]}))
        self.assertAlmostEqual(r["05935", DAYS[130]]["last"], 8_000 * SWAY[130], places=6)
        self.assertAlmostEqual(r["05935", DAYS[130]]["value"], 1.4e8 / 260, places=3)

    def test_a_close_without_a_trade_is_not_a_price(self):
        both = [(d, x / (5 if t >= 120 else 1), v) for t, (d, x, v) in enumerate(plain())]
        old = [(d, 8_000.0 if t == 120 else x, 0 if t == 120 else v) for t, (d, x, v) in enumerate(rare(lambda t: 0.2 if t >= 120 else 1))]       # both cut in five; the rare one, not traded, still shows its old price
        r = self.rows(folder({"005930": both, "005935": old}, {"005930": [DAYS[120]], "005935": [DAYS[120]]}))
        self.assertAlmostEqual(r["05935", DAYS[121]]["last"], 1_600 * SWAY[121], places=6)

    def test_a_new_unit_for_one_class_only_is_taken_out_of_the_gap(self):
        half = [(d, x / (2 if t >= 120 else 1), v) for t, (d, x, v) in enumerate(plain())]
        for lines, cut in (({"005930": half, "005935": rare(lambda t: 1)}, {"005930": [DAYS[120]]}), ({"005930": plain(), "005935": rare(lambda t: 0.2 if t >= 120 else 1)}, {"005935": [DAYS[120]]})):
            r = self.rows(folder(lines, cut))
            gap = [math.log(r["05935", d]["last"] / r["05930", d]["last"]) for d in DAYS]
            self.assertAlmostEqual(max(gap) - min(gap), 0.0, places=9)
        r = self.rows(folder({"005930": plain(), "005935": rare(lambda t: 0.2 if t >= 120 else 1)}))         # not announced: it stays
        self.assertAlmostEqual(math.log(r["05935", DAYS[119]]["last"] / r["05935", DAYS[121]]["last"]), math.log(5), places=9)

    def test_a_small_move_on_such_a_day_stays(self):
        r = self.rows(folder({"005930": plain(), "005935": rare(lambda t: 0.9 if t >= 120 else 1)}, {"005930": [DAYS[120]], "005935": [DAYS[120]]}))
        self.assertAlmostEqual(math.log(r["05935", DAYS[119]]["last"] / r["05935", DAYS[121]]["last"]), -math.log(0.9), places=9)

    def test_days_a_right_goes_off(self):
        days = weekdays("2023-03-01", 88)                                   # to 2023-06-30
        self.assertEqual(K.ex_days(days), ["20230330", "20230629"])
        r = self.rows(folder({"005930": plain(), "005935": rare(lambda t: 1)}, {"005935": [DAYS[60]]}))
        n = [r["05935", d]["issue"] for d in DAYS]
        self.assertEqual([DAYS[t] for t in range(1, 218) if n[t] != n[t - 1]], ["20230330", DAYS[60], "20230629", "20230928", "20231228"])

    def test_four_signs_for_a_company(self):
        self.assertEqual([K.root(c) for c in ("005930", "336260", "108675")], ["0593", "D626", "B867"])


class Rule(unittest.TestCase):
    def test_words(self):
        self.assertEqual(K.word(dict(mean=4.0, se=1.0), 2.2), "PAYS")
        self.assertEqual(K.word(dict(mean=3.2, se=1.0), 2.2), "UNDECIDED")         # above zero by 3.2 errors, not once the dead lines are paid
        self.assertEqual(K.word(dict(mean=-1.3, se=1.0), 2.2), "DOES NOT PAY")
        self.assertEqual(K.word(dict(mean=-1.1, se=1.0), 2.2), "UNDECIDED")
        self.assertEqual([K.word(dict(mean=4.0, se=1.0), 2.0, d) for d in (1.1, 3.3)], ["PAYS", "UNDECIDED"])

    def test_the_numbers_the_protocol_gives(self):
        self.assertEqual((K.SPAN, K.MARK, K.DEAD, K.WORST), ((("2020-07-01", "2026-09-30"),), 2.0, 1.1, 3.3))
        self.assertEqual((K.TAX, K.FEE, K.K, K.EURO, K.REAL, K.BEFORE, K.KNOWN, K.LIMIT), (20, 26, 6, 1400, 260, 63, 20, 0.295))

    def test_r582_is_given_back_as_it_was(self):
        before = B.play, B.FEE, B.word, B.rows, B.LANE
        with K.korean():
            self.assertEqual((B.FEE, B.word, B.LANE), (26.0, K.word, K.LANE))
            with mock.patch.object(K, "shares", lambda: "Korea"):
                self.assertEqual(B.rows(1994, 2026), "Korea")
        self.assertEqual(before, (B.play, B.FEE, B.word, B.rows, B.LANE))

    def test_one_call_by_hand(self):
        low = lambda t: 0.9 if 150 <= t < 160 else 1.0                       # the preference share loses 10% on day 150, gets it back on day 160
        at = folder({"005930": plain(), "005935": rare(low)})
        with K.korean():
            M = B.Market(K.shares(at))
            b = B.play(M, M.days[0], M.days[-1])
        self.assertEqual(M.lines, [("05930", "05935")])
        [q] = b["trades"]
        day = lambda t: f"{DAYS[t][:4]}-{DAYS[t][4:6]}-{DAYS[t][6:]}"
        self.assertEqual((q["side"], q["since"], q["to"], q["part"], q["end"]), (-1, day(153), day(163), 1.0, "back"))         # the median of five sees it on day 152 and on day 162
        self.assertAlmostEqual(q["gross"], -1e4 * math.log(0.9), places=6)

        def half(value, moves):                                              # half a spread, from the 63 moves before
            s = math.sqrt(sum(m * m for m in moves) / 63)
            return 1e4 * 6 * s * (s * value / 1400) ** (-1 / 3) / 2
        fell, rose = math.log(0.9) + 0.01 * (1 if 150 % 2 else -1), -math.log(0.9) + 0.01 * (1 if 160 % 2 else -1)
        way_in = half(1.4e8, [0.01] * 62 + [fell]) + half(1.4e9, [0.01] * 63) + 20 + 26
        way_out = half(1.4e8, [0.01] * 61 + [fell, rose]) + half(1.4e9, [0.01] * 63) + 20 + 26
        self.assertAlmostEqual(q["net"], q["gross"] - way_in - way_out, places=6)
        with K.korean(), contextlib.redirect_stdout(io.StringIO()) as said, mock.patch.object(B, "verdict", wraps=B.verdict) as judged:
            K.play(str(at))
        self.assertEqual(judged.call_args.args[1], K.MARK)
        first, call = said.getvalue().splitlines()
        self.assertEqual((json.loads(first)["trades"], call.split()[3:5]), (1, [day(153), day(163)]))

    def test_the_read_itself(self):
        """One read, with the protocol's years and mark, the word saved before anything else is looked at."""
        order, at = [], Path(tempfile.mkdtemp())
        (at / "results").mkdir()
        note = lambda name, back=None: lambda *a, **k: order.append((name, *a)) or back
        with mock.patch.multiple(B, frozen=note("frozen"), done=note("done", False), told=lambda name, work: work(), Market=lambda rows: "market", reads=note("reads", {"word": "PAYS"}), save=note("save")), \
                mock.patch.multiple(K, shares=lambda: "rows", beside=note("beside"), LANE=at):
            K.run()
        self.assertEqual([o[0] for o in order], ["frozen", "done", "reads", "save", "beside"])
        self.assertEqual(order[2], ("reads", "market", K.SPAN, K.MARK, "run"))

    def test_no_freeze_with_a_hole_in_the_page(self):
        at = Path(tempfile.mkdtemp())
        (at / "PREREG.md").write_text("power: @@")
        with mock.patch.object(K, "LANE", at), self.assertRaises(SystemExit):
            K.freeze()

    def test_what_is_read_beside(self):
        """Three calls of ten days, one a quarter, each worth 1,053.6 bp before costs. The first place goes whole; at the others the last 230 swings hold 21 of that size: 300 / (1,053.6 x root of 21/230) = 0.942."""
        days = weekdays("2023-02-01", 479)                                  # to 2024-12-03
        sway = [math.exp(0.01 * (t % 2)) for t in range(479)]
        level = lambda t: 0.9 if any(a <= t < a + 10 for a in (150, 290, 430)) else 1.0
        one = [(d, 10_000 * s, 1.4e9 / (10_000 * s)) for d, s in zip(days, sway)]
        two = [(d, 8_000 * s * level(t), 1.4e8 / (8_000 * s * level(t))) for t, (d, s) in enumerate(zip(days, sway))]
        at, real, out = folder({"005930": one, "005935": two}), K.shares, {}
        with K.korean(), contextlib.redirect_stdout(io.StringIO()), mock.patch.object(K, "shares", lambda **kw: real(at, **kw)):
            M = B.Market(K.shares())
            calls = B.play(M, *K.SPAN[0])["trades"]
            out["   the rule less that average on the same days, before costs"] = dict(mean=0.5)
            K.beside(M, out)
            with mock.patch.object(K, "WORST", 1e6):
                K.beside(M, worst := dict(out))
        self.assertEqual(worst["word if each dead line was held on its last day"], "UNDECIDED")
        w = dict(zip(days, K.guess(two, [])[5]))
        self.assertEqual([(q["end"], M.days.index(q["to"]) - M.days.index(q["since"])) for q in calls], [("back", 10)] * 3)
        up = -1e4 * math.log(0.9)
        parts = [1.0] + [300 / (up * math.sqrt(21 / 230))] * 2
        for q, p in zip(calls, parts):
            self.assertAlmostEqual(q["part"], p, places=9)
        gross, per = up * sum(parts), 10 * sum(parts)
        rare_half = sum(q["part"] * w[q[k].replace("-", "")] / 2 for q in calls for k in ("since", "to"))
        self.assertAlmostEqual(out["7. orders that fill at the closing auction's price: tax and fee only"]["mean"], (gross - 2 * 20 * sum(parts) - 6 * 26) / per, places=6)
        self.assertAlmostEqual(out["8. bought with cash and sold for cash, one order each way, gain above the ordinary share"]["mean"], (gross - rare_half - 20 * sum(parts) - 6 * 13) / per, places=6)
        whole = sum(q["part"] * q["net"] for q in calls) / per
        for key in ("9. decided the evening before, worst price written on the order", "10. decided the evening before, traded at any price"):
            self.assertAlmostEqual(out[key]["mean"], whole, places=6)
        self.assertAlmostEqual(out["size of the orders"][0], 0.02 * parts[1], places=9)           # 2,000 euros at 1,400 won in 140 million won
        self.assertEqual((out["word if each dead line was held on its last day"], out["joins the paper lane"]), ("PAYS", True))


if __name__ == "__main__":
    unittest.main()
