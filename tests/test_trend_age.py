import importlib.util
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("trend_age", Path(__file__).resolve().parents[1] / "scripts/run_trend_age.py")
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
LOOKS = (5, 10, 20, 40)


def path(r, start="2000-01-03"):
    return pd.Series(np.cumsum(r), index=pd.bdate_range(start, periods=len(r)))


class TrendAge(unittest.TestCase):
    def test_signal_by_hand(self):
        p = path([0.01, -0.01] * 40 + [0.02] * 5)
        z, s = a.signal(p, (5, 10))
        d = p.diff()
        sd = d.iloc[-30:].std()
        want = (min(2, 0.10 / (sd * 5 ** .5)) + min(2, (0.10 - 0.01 + 0.01 - 0.01 + 0.01 - 0.01) / (sd * 10 ** .5))) / 2     # five days of +2% before which five days sum to -1%
        self.assertAlmostEqual(z.iloc[-1], want, places=9)
        self.assertAlmostEqual(s.iloc[-1], sd, places=12)

    def test_month_sum_age_and_drift(self):
        rng = np.random.default_rng(1)
        p = path(rng.normal(0, 0.005, 700))
        p.iloc[300:] += 0.2                                                          # one jump, which must not enter the drift whole
        free = pd.Series(True, index=pd.period_range("2000-01", "2002-12", freq="M"))
        free["2002-01"] = False
        born = pd.Timestamp("2000-06-01")
        x = a.market(p, p.diff().shift(-2), LOOKS, free, born)
        z, s = a.signal(p, LOOKS)
        r = p.diff()

        def by_hand(month):
            want = raw = 0.0
            for d in [d for d in p.index if d.strftime("%Y-%m") == month]:
                i, past = p.index.get_loc(d), []
                for j in range(i - 40 - 249, i - 40 + 1):                             # ends forty days before the decision
                    if j >= 0 and p.index[j] >= pd.Timestamp("2000-08-30"):           # ninety days after the birth
                        past.append(min(4 * s.iloc[j - 1], max(-4 * s.iloc[j - 1], r.iloc[j])))
                want += z.iloc[i] * max(-10, min(10, (r.iloc[i + 2] - np.mean(past)) / s.iloc[i])) if past else np.nan
                raw += z.iloc[i] * max(-10, min(10, r.iloc[i + 2] / s.iloc[i]))
            return want, raw
        for month in ("2001-06", "2002-06"):                                          # the drift on fewer than 250 moves, then on all
            want, raw = by_hand(month)
            self.assertAlmostEqual(x.y[month], want, places=9)
            self.assertAlmostEqual(x.raw[month], raw, places=9)
        self.assertAlmostEqual(x.age["2001-06"], 365 / 365.25, places=9)
        self.assertNotIn(pd.Period("2002-01"), x.index)
        first = p.index[p.index.searchsorted(pd.Timestamp("2000-08-30")) + 59 + 40]    # 90 days, 60 moves for the drift, 40 for the signal
        self.assertEqual(x.index[0], pd.Period("2001-01"))
        self.assertEqual(x.days.iloc[0], ((p.index >= first) & (p.index < "2001-02-01")).sum())
        y = a.market(p, r.shift(-2), LOOKS, free, born, drift=False)
        self.assertEqual(y.index[0], pd.Period("2000-06"))                            # born on the first of the month: age zero
        self.assertEqual(a.market(p, r.shift(-2), LOOKS, free, pd.Timestamp("2000-06-15"), drift=False).index[0], pd.Period("2000-07"))
        self.assertTrue(np.isnan(y.y["2000-12"]) and np.isnan(y.y["2001-01"]) and not np.isnan(y.y["2001-02"]))
        self.assertGreater(abs(r.iloc[300]) / s.iloc[298], 30)                        # the jump, earned by the decision of two days before, counts for ten
        month = str(p.index[298].to_period("M"))
        self.assertAlmostEqual(y.raw[month], by_hand(month)[1], places=9)

    def test_a_jump_counts_for_ten_days_at_most(self):
        p = path([0.001, -0.001] * 150 + [0.5] + [0.001, -0.001] * 20)
        x = a.market(p, p.diff().shift(-2), LOOKS, pd.Series(True, index=pd.period_range("2000-01", "2002-12", freq="M")), pd.Timestamp("1999-01-01"))
        self.assertLess(x.raw.abs().max(), 25)

    def test_constant_drift_is_not_a_gain(self):
        rng = np.random.default_rng(2)
        y = [a.market(p := path(0.0006 + rng.normal(0, 0.005, 6000)), p.diff().shift(-2), LOOKS, pd.Series(True, index=pd.period_range("2000-01", "2030-12", freq="M")), pd.Timestamp("1999-01-01")) for _ in range(12)]
        y = pd.concat(y)
        se = y.y.std() / len(y) ** .5
        self.assertLess(abs(y.y.mean()), 3 * se)
        self.assertGreater(y.raw.mean(), 4 * se)

    def test_fit_recovers_a_slope_and_ignores_the_calendar(self):
        rng = np.random.default_rng(3)
        rows = []
        for k in range(12):
            born = pd.Period("1970-01") + 30 * k
            ix = pd.period_range(born, "2010-12", freq="M")
            age = np.arange(len(ix)) / 12
            rows.append(pd.DataFrame({"age": age, "who": f"m{k}", "y": 1 - 0.3 * np.log2(1 + age) + 0.05 * (ix.year - 1970) + rng.normal(0, 0.5, len(ix))}, index=ix))
        x = pd.concat(rows)
        r = a.fit(x)
        self.assertAlmostEqual(r["b"], -0.3, delta=0.05)
        self.assertEqual((r["markets"], r["months"]), (12, 492))
        own = a.fit(x.assign(y=x.y + x.who.map({f"m{k}": 5.0 * (k % 3) for k in range(12)})), own=True)
        self.assertAlmostEqual(own["b"], -0.3, delta=0.08)                           # a constant a market takes out what belongs to the market
        x["late"] = (x.who.str[1:].astype(int) >= 6).astype(float)
        self.assertAlmostEqual(a.fit(x.assign(y=x.y + 2 * x.late), extra=("late",))["b"], -0.3, delta=0.06)
        self.assertEqual(a.word(r, 0.19), "AGE")

    def test_fit_by_hand(self):
        x = pd.DataFrame({"age": [0., 1, 0, 3, 1, 3], "who": list("abacbc"), "y": [1., 0, 2, 0, 1, 1]}, index=pd.PeriodIndex(["2000-01"] * 2 + ["2000-02"] * 2 + ["2000-03"] * 2, freq="M"))
        r = a.fit(x)
        # log2(1+age): 0,1 | 0,2 | 1,2. Inside months: x -.5,.5 | -1,1 | -.5,.5 ; y .5,-.5 | 1,-1 | 0,0. b = (-.5 -2 + 0)/(.5+2+.5) = -5/6
        self.assertAlmostEqual(r["b"], -5 / 6)
        e = np.array([.5 - 5 / 12, -.5 + 5 / 12, 1 - 5 / 6, -1 + 5 / 6, -5 / 12, 5 / 12])
        u = e * np.array([-.5, .5, -1, 1, -.5, .5])
        month = 1.5 * sum(g.sum() ** 2 for g in (u[:2], u[2:4], u[4:]))
        who = 1.5 * ((u[0] + u[2]) ** 2 + (u[1] + u[4]) ** 2 + (u[3] + u[5]) ** 2)
        self.assertAlmostEqual(r["se"], np.sqrt(max(month + who - (u ** 2).sum(), month, who)) / 3)
        self.assertAlmostEqual(r["crit"], 2.919985580, places=6)                      # two degrees of freedom, one side

    def test_fit_against_plain_loops(self):
        rng = np.random.default_rng(4)
        rows = [{"when": pd.Period("2000-01") + m, "who": k, "age": m / 12 + 3 * k, "volume": rng.normal(), "y": (k == 1) + rng.normal(0, 0.1)} for k in range(3) for m in range(9) if (m, k) != (4, 0)]
        x = pd.DataFrame(rows).set_index("when")
        r = a.fit(x, extra=("volume",))
        n = len(rows)
        full = np.zeros((n, 2 + 9))
        for i, q in enumerate(rows):
            full[i, 0], full[i, 1], full[i, 2 + (q["when"] - pd.Period("2000-01")).n] = np.log2(1 + q["age"]), q["volume"], 1
        y = np.array([q["y"] for q in rows])
        b = np.linalg.lstsq(full, y, rcond=None)[0]                                    # the constants written out
        self.assertAlmostEqual(r["b"], b[0], places=9)
        e, inv = y - full @ b, np.linalg.pinv(full.T @ full)

        def var(groups):
            s = sum(np.outer(full[g].T @ e[g], full[g].T @ e[g]) for g in groups)
            return (inv @ s @ inv)[0, 0] * len(groups) / (len(groups) - 1)
        month = var([[i for i in range(n) if rows[i]["when"] == w] for w in sorted({q["when"] for q in rows})])
        who = var([[i for i in range(n) if rows[i]["who"] == k] for k in range(3)])
        each = sum(np.outer(full[i], full[i]) * e[i] ** 2 for i in range(n))
        both = month + who - (inv @ each @ inv)[0, 0]
        self.assertGreater(who, max(month, both))                                      # here the markets' own variance is the largest: the one that must be used
        self.assertAlmostEqual(r["se"], who ** 0.5, places=9)
        self.assertAlmostEqual(r["crit"], 2.919985580, places=6)                       # three markets, nine months: two degrees of freedom

    def test_words(self):
        r = {"b": -0.30, "se": 0.10, "crit": 1.7}
        self.assertEqual(a.word({**r, "t": -3.0}, 0.19), "AGE")
        self.assertEqual(a.word({**r, "b": 0.0, "t": 0.0}, 0.19), "NOT AGE")          # -0.17 is above -0.19
        self.assertEqual(a.word({**r, "b": -0.05, "t": -0.5}, 0.19), "OPEN")


if __name__ == "__main__":
    unittest.main()
