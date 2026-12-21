"""R701 implementation on synthetic data: the lagger's catch-up exists only inside its delay, as-of joins never read
the future, fees reduce net exactly, the shifted-leader null breaks the relation, the maker fill rule is strict
trade-through on RPI = 0 prints, and the two-phase guard refuses validation before selection is committed."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("c_impl_leadlag", ROOT / "scripts" / "c_impl_leadlag.py")
im = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(im)

CFG = {"rid": "R701", "size_usdt": 1000.0, "cost_multiples": [1, 2, 3], "nw_lags": 5, "trade_mid_window_s": 5.0,
       "bybit_fee_bp": {"maker": 2.0, "taker": 5.5}, "okx_fee_bp": {"maker": 2.0, "taker": 5.0},
       "theta_bp": [2, 5, 10], "latency_s": [0.1, 0.25, 0.5, 1.0, 2.0, 5.0], "hold_s": [1, 5, 30],
       "forms": [im.TAKER, im.MAKER], "seed": 20261713, "null_replicas": 60, "null_shift_s": [30, 300],
       "gates_disc": [120, 3.5], "decided_latency_s": 1.0, "max_selected": 3,
       "year_buckets": {"2023": ["2023-01-01", "2024-01-01"]}}
DAY0 = im.day_ms("2023-07-13")
HALF = 0.5e-4          # half spread, as a fraction


def synthetic(delay_ms=2000.0, n_jumps=200, jump_bp=12.0, seed=1, okx_delay_ms=None, day="2023-07-13",
              jump_sd_bp=0.0):
    """Leader price X jumps by +-jump_bp every 60 s (random sign); a buyer print at X(1+h) and a seller print at
    X(1-h) every 100 ms, so the trade mid is X. The Bybit book quotes X(t - delay) +- h every 100 ms."""
    rng = np.random.default_rng(seed)
    day0 = im.day_ms(day)
    grid = day0 + np.arange(0, (n_jumps + 1) * 60_000, 100.0)
    jt = day0 + 30_000 + 60_000 * np.arange(n_jumps)
    signs = rng.choice([-1.0, 1.0], n_jumps)
    size = jump_bp + jump_sd_bp * rng.standard_normal(n_jumps)
    logx = np.log(20.0) + np.cumsum(np.r_[0.0, signs * size * 1e-4])

    def X(t):
        return np.exp(logx[np.searchsorted(jt, t, side="right")])

    t_tr = np.repeat(grid, 2)
    buy = np.tile([True, False], len(grid))
    x = X(t_tr)
    p = np.where(buy, x * (1 + HALF), x * (1 - HALF))
    xb = X(grid - delay_ms)
    D = {"day": day, "sym": "SYN", "day_start": day0,
         "agg": {"t": t_tr, "p": p, "buy": buy},
         "book": {"ts": grid, "bid": xb * (1 - HALF), "ask": xb * (1 + HALF), "bsz": np.full(len(grid), 1e6),
                  "asz": np.full(len(grid), 1e6)},
         "btr": {"t": grid + 50.0, "p": xb, "rpi": np.zeros(len(grid), np.int8)},
         "okx": None}
    if okx_delay_ms is not None:
        xo = X(t_tr - okx_delay_ms)
        D["okx"] = {"t": t_tr, "p": np.where(buy, xo * (1 + HALF), xo * (1 - HALF)), "buy": buy,
                    "source": np.zeros(len(t_tr), np.int8)}
    return im.prepare(D), jt, signs


def cell(form=im.TAKER, theta=10.0, L=1.0, H=5.0, lag="bybit", sig=im.SIG_TRADE):
    return (sig, lag, form, float(theta), float(L), float(H))


class DecayCurveTest(unittest.TestCase):
    def test_catchup_inside_the_delay_only(self):
        D, jt, signs = synthetic(delay_ms=2000.0)
        ev1 = im.eval_day(D, [cell(L=1.0)], CFG)
        ev3 = im.eval_day(D, [cell(L=3.0)], CFG)
        self.assertGreater(len(ev1), 150)
        self.assertAlmostEqual(np.nanmean(ev1["catch"]), 12.0, delta=0.2)      # lagger moves after t + 1 s
        self.assertAlmostEqual(np.nanmean(ev3["catch"]), 0.0, delta=0.05)      # already moved at t + 2 s
        # the taker form earns the jump minus the spread at L = 1 and pays the spread at L = 3
        self.assertAlmostEqual(np.nanmean(ev1["gross"]), 12.0 - 1.0, delta=0.3)
        self.assertAlmostEqual(np.nanmean(ev3["gross"]), -1.0, delta=0.1)
        # every event is a jump, in the jump's direction
        idx = np.searchsorted(jt, ev1["t"].to_numpy(), side="right") - 1
        np.testing.assert_array_equal(ev1["d"].to_numpy(), signs[idx])

    def test_okx_taker_and_window(self):
        D, _, _ = synthetic(delay_ms=0.0, okx_delay_ms=2000.0)
        ev = im.eval_day(D, [cell(lag="okx", L=1.0)], CFG)
        self.assertGreater(len(ev), 100)
        self.assertAlmostEqual(np.nanmean(ev["catch"]), 12.0, delta=0.2)
        self.assertTrue((ev["t"] < DAY0 + im.OKX_LAST_EVENT_MS).all())

    def test_lagger_already_moved_is_not_an_event(self):
        D, _, _ = synthetic(delay_ms=0.0)
        ev = im.eval_day(D, [cell(L=1.0)], CFG)
        self.assertEqual(len(ev), 0)

    def test_no_event_in_last_120s(self):
        D, _, _ = synthetic(delay_ms=2000.0, n_jumps=1500)          # jumps run past the end of the day
        ev = im.eval_day(D, [cell(L=0.1, H=1.0)], CFG)
        self.assertGreater(len(ev), 1000)
        self.assertTrue((ev["t"] < DAY0 + im.DAY_MS - im.END_GUARD_MS).all())

    def test_refractory(self):
        D, _, _ = synthetic(delay_ms=2000.0)
        ev = im.eval_day(D, [cell(theta=2.0, L=1.0, H=30.0)], CFG)
        t = ev["t"].to_numpy()
        self.assertTrue((np.diff(t) > 31_000).all())


class AsofTest(unittest.TestCase):
    def test_book_asof_uses_row_at_or_before_only(self):
        b = im.Book([1000.0, 2000.0, 3000.0], [10.0, 11.0, 12.0], [10.1, 11.1, 12.1])
        np.testing.assert_array_equal(b.touch(np.array([999.0, 1000.0, 1999.999, 2000.0]), False),
                                      [np.nan, 10.0, 10.0, 11.0])
        self.assertTrue(np.isnan(b.mid(np.array([500.0]))[0]))

    def test_crossed_book_is_undefined(self):
        b = im.Book([1.0, 2.0], [10.0, 10.2], [10.1, 10.1])
        self.assertTrue(np.isnan(b.mid(np.array([2.0]))[0]))
        self.assertEqual(b.n_bad, 1)

    def test_trade_mid_window_and_no_future(self):
        tm = im.TradeMid([1000.0, 1500.0, 9000.0], [10.0, 9.0, 11.0], [True, False, True], window_ms=5000.0)
        self.assertEqual(tm.mid(np.array([1500.0]))[0], 9.5)
        self.assertTrue(np.isnan(tm.mid(np.array([1499.0]))[0]))           # seller print not yet printed
        self.assertTrue(np.isnan(tm.mid(np.array([9000.0]))[0]))           # seller print older than 5 s
        self.assertTrue(np.isnan(tm.mid(np.array([6000.0]))[0]))           # buyer print at exactly t - 5 s: out

    def test_entry_ignores_a_quote_one_ms_after_t_plus_L(self):
        D, _, _ = synthetic(delay_ms=2000.0)
        ev = im.eval_day(D, [cell(L=1.0, H=5.0)], CFG)
        e = ev.iloc[0]
        t = e["t"]
        # poison every book row strictly after t + L .. t + L + 99 ms: the entry must not change
        b = D["book"]
        poison = (b["ts"] > t + 1000.0) & (b["ts"] < t + 1100.0)
        self.assertFalse(poison.any())      # 100 ms grid: rows sit at t + L and t + L + 100
        b2 = dict(b)
        b2["ts"] = np.sort(np.r_[b["ts"], t + 1001.0])
        i = np.searchsorted(b2["ts"], t + 1001.0)
        for k in ("bid", "ask", "bsz", "asz"):
            b2[k] = np.insert(b[k], i, b[k][i - 1] * (1.5 if k in ("bid", "ask") else 1.0))
        D2 = dict(D)
        D2["book"] = b2
        D2 = im.prepare(D2)
        ev2 = im.eval_day(D2, [cell(L=1.0, H=5.0)], CFG)
        self.assertAlmostEqual(ev2.iloc[0]["gross"], e["gross"], places=9)


class FeeTest(unittest.TestCase):
    def test_fees_reduce_net_exactly(self):
        D, _, _ = synthetic(delay_ms=2000.0)
        n = len(D["btr"]["p"])                              # prints 1.5 half-spreads either side: maker fills
        D["btr"]["p"] = D["btr"]["p"] * (1 + 3 * HALF * np.where(np.arange(n) % 2 == 0, 1.0, -1.0))
        D = im.prepare(D)
        for form, fee in ((im.TAKER, 11.0), (im.MAKER, 7.5)):
            self.assertEqual(im.fee_bp(CFG, "bybit", form), fee)
            ev = im.eval_day(D, [cell(form=form)], CFG)
            ev["day"] = "2023-07-13"
            s = im.cell_stats(ev, fee, CFG)
            self.assertGreater(s["n"], 50)
            self.assertAlmostEqual(s["mean_gross"] - s["mean_net_1x"], fee, places=12)
            self.assertAlmostEqual(s["mean_net_1x"] - s["mean_net_2x"], fee, places=12)
            self.assertAlmostEqual(s["mean_net_1x"] - s["mean_net_3x"], 2 * fee, places=12)
        self.assertEqual(im.fee_bp(CFG, "okx", im.TAKER), 10.0)


class NullTest(unittest.TestCase):
    def test_shifted_leader_breaks_the_relation(self):
        D, _, _ = synthetic(delay_ms=2000.0)
        real = im.eval_day(D, [cell(L=1.0)], CFG)
        sh = im.eval_day(D, [cell(L=1.0)], CFG, shift_ms=95_000.0)
        self.assertGreater(np.nanmean(real["gross"]), 10.0)
        self.assertLess(abs(np.nanmean(sh["catch"])), 1.0)
        self.assertAlmostEqual(np.nanmean(sh["gross"]), -1.0, delta=0.1)   # only the spread is left

    def test_offsets_and_signal_rule(self):
        off = im.null_offsets_ms(CFG)
        self.assertEqual(len(off), 60)
        self.assertTrue(((off >= 30_000) & (off <= 300_000)).all())
        np.testing.assert_array_equal(off, im.null_offsets_ms(CFG))
        rep = np.arange(60, dtype=float)                        # 57th sorted = 56.0
        self.assertEqual(im.null_signal(56.5, rep), (True, 56.0))
        self.assertEqual(im.null_signal(56.0, rep)[0], False)


class MakerTest(unittest.TestCase):
    def sim(self, trades_t, trades_p, book_rows, t=1000.0, d=1.0, L=100.0, H=1000.0):
        ts = np.array([r[0] for r in book_rows], float)
        bid = np.array([r[1] for r in book_rows], float)
        ask = np.array([r[2] for r in book_rows], float)
        return im.maker_sim(np.array([t]), np.array([d]), ts, bid, ask, np.array(trades_t, float),
                            np.array(trades_p, float), L, H)

    def test_strict_through_fill(self):
        book = [(0.0, 10.0, 10.1), (2000.0, 10.05, 10.15)]
        _, st, P, tf, g, _, _ = self.sim([1050.0, 1200.0, 1300.0], [9.9, 10.0, 9.99], book)
        self.assertEqual(st[0], 3)
        self.assertEqual(P[0], 10.0)
        self.assertEqual(tf[0], 1300.0)                         # 1050 before live; 1200 at the price, not through
        self.assertAlmostEqual(g[0], 1e4 * (10.05 / 10.0 - 1))  # exit at the bid of the book at tf + H + L

    def test_rejected_when_crossing_at_t_plus_L(self):
        book = [(0.0, 10.0, 10.1), (1050.0, 9.9, 10.0)]
        _, st, *_ = self.sim([1200.0], [9.0], book)
        self.assertEqual(st[0], 1)

    def test_cancel_when_touch_moves_away(self):
        # bid rises to 10.02 at 1500: cancel effective 1600; a through trade at 1700 does not fill
        book = [(0.0, 10.0, 10.1), (1500.0, 10.02, 10.1)]
        _, st, _, _, _, _, cc = self.sim([1700.0], [9.95], book)
        self.assertEqual(st[0], 2)
        self.assertEqual(cc[0], 1600.0)
        _, st, *_ = self.sim([1550.0], [9.95], book)
        self.assertEqual(st[0], 3)

    def test_sell_side_and_rpi_excluded(self):
        D, _, _ = synthetic(delay_ms=2000.0)
        D["btr"]["rpi"] = np.ones(len(D["btr"]["t"]), np.int8)
        D = im.prepare(D)
        self.assertEqual(len(D["btr_fill"]["t"]), 0)
        ev = im.eval_day(D, [cell(form=im.MAKER)], CFG)
        self.assertFalse((ev["status"] == 3).any())
        book = [(0.0, 10.0, 10.1), (2000.0, 9.9, 10.0)]
        _, st, P, _, g, _, _ = self.sim([1300.0], [10.11], book, d=-1.0)
        self.assertEqual((st[0], P[0]), (3, 10.1))
        self.assertAlmostEqual(g[0], -1e4 * (10.0 / 10.1 - 1))


class StatsTest(unittest.TestCase):
    def test_cr1_matches_formula(self):
        x = np.array([1.0, 2.0, 3.0, 4.0, 10.0, 0.0])
        g = np.array(["a", "a", "b", "b", "c", "c"])
        m = x.mean()
        s = np.array([x[:2].sum() - 2 * m, x[2:4].sum() - 2 * m, x[4:].sum() - 2 * m])
        se = np.sqrt(3 / 2 * (s ** 2).sum()) / 6
        self.assertAlmostEqual(im.cr1_t(x, g), m / se)

    def test_nw_equals_iid_t_at_zero_lags(self):
        x = np.random.default_rng(0).normal(1, 1, 500)
        self.assertAlmostEqual(im.nw_t(x, 0), x.mean() / (x.std() / np.sqrt(len(x))))

    def test_selection_rule(self):
        import pandas as pd
        rows = []
        for i, (n, mu, t) in enumerate([(200, 1.0, 5.0), (200, 1.0, 4.0), (100, 1.0, 9.0), (200, -1.0, 9.0),
                                        (200, 1.0, 3.0), (200, 2.0, 3.6), (200, 2.0, 3.7)]):
            rows.append({"signal": im.SIG_TRADE, "lagger": "bybit", "form": im.TAKER, "theta": float(i),
                         "L": 1.0, "H": 5.0, "n": n, "mean_net_1x": mu, "t_cr1": t})
        rows.append({**rows[0], "L": 2.0, "t_cr1": 50.0})
        _, sel = im.select(pd.DataFrame(rows), CFG)
        self.assertEqual(sel["theta"].tolist(), [0.0, 1.0, 6.0])

    def test_verdict(self):
        bc = {"holds": True}
        self.assertEqual(im.verdict({"a": True}, {"a": True}, bc), "PASS")
        self.assertEqual(im.verdict({"a": True}, {"a": False}, bc), "WEAK")
        self.assertEqual(im.verdict({"a": False}, {}, bc), "BELOW_COST")
        self.assertEqual(im.verdict({}, {}, {"holds": False}), "NULL")

    def test_270_cells(self):
        self.assertEqual(len(im.all_cells(CFG)), 270)
        self.assertEqual(len(set(im.all_cells(CFG))), 270)


class EndToEndTest(unittest.TestCase):
    """Both phases through run(), worker pool included, on synthetic symbol-days with a planted 2 s lag."""

    def test_planted_lead_passes_and_phase_order_is_enforced(self):
        days = {"discovery": ["2023-07-13", "2023-07-20", "2023-07-26"],
                "validation": ["2024-01-01", "2024-01-12", "2024-01-21"],
                "holdout": ["2025-07-01", "2025-09-01", "2025-11-01"]}
        files = {k: [{"day": d, "sym": "SYN", "usable": True, "leader_book": None, "tardis_quotes": None,
                      "okx_trades": None} for d in v] for k, v in days.items()}

        def fake_load(r, want_bt=True, want_tardis=False):
            D, _, _ = synthetic(delay_ms=2000.0, n_jumps=300, jump_bp=30.0, jump_sd_bp=5.0, day=r["day"],
                                seed=hash(r["day"]) % 1000)
            return D

        cfg = dict(CFG, null_replicas=20, gates_val=[60, 2.0], gates_hold=[40, 2.0], decide_at_cost_multiple=2,
                   theta_bp=[10], latency_s=[1.0], hold_s=[5], forms=[im.TAKER],
                   year_buckets={"2023": ["2023-01-01", "2024-01-01"], "2024": ["2024-01-01", "2025-01-01"],
                                 "2025H2-26": ["2025-07-01", "2027-01-01"]})
        cells = [c for c in im.all_cells(cfg) if c[0] == im.SIG_TRADE and c[1] == "bybit"]
        with tempfile.TemporaryDirectory() as d:
            out, cache = Path(d) / "results", Path(d) / "cache"
            out.mkdir()
            committed = {"v": False}
            with mock.patch.object(im, "check_pin"), mock.patch.object(im, "_git_head", return_value="x"), \
                    mock.patch.object(im, "load_day", side_effect=fake_load), \
                    mock.patch.object(im, "CACHE", cache), \
                    mock.patch.object(im, "all_cells", return_value=cells), \
                    mock.patch.object(im.common, "committed", side_effect=lambda *a, **k: committed["v"]):
                self.assertEqual(im._phase1(cfg, files, out, {"rid": "R701"}, cells), 0)
                sel = json.loads((out / "selection.json").read_text())
                self.assertEqual(len(sel["selected"]), 1)
                self.assertTrue(sel["below_cost_stat"]["holds"])
                self.assertFalse((out / "validation_cells.csv").exists())
                with self.assertRaises(im.common.LaneError):              # selection not committed yet
                    im._phase2_selection(out)
                committed["v"] = True
                self.assertEqual(im._phase2_selection(out), sel)
                self.assertEqual(im._phase2(cfg, files, out, {"rid": "R701"}, cells, sel), 0)
                v = json.loads((out / "verdict.json").read_text())
                self.assertEqual(v["verdict"], "PASS")
                self.assertTrue(v["holdout_read"])
                dc = (out / "decay_curve.csv").read_text()
                for b in ("2023", "2024", "2025H2-26"):
                    self.assertIn(b, dc)


class PhaseGuardTest(unittest.TestCase):
    def test_phase2_refused_while_selection_uncommitted(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "selection.json").write_text(json.dumps({"selected": []}))
            with mock.patch.object(im, "check_pin"), \
                    mock.patch.object(im.common, "committed", return_value=False), \
                    mock.patch.object(im, "_phase2") as p2, mock.patch.object(im, "_phase1") as p1, \
                    mock.patch.object(im, "_git_head", return_value="x"), \
                    mock.patch.object(Path, "read_text", side_effect=lambda *a, **k: json.dumps({"selected": []})):
                with self.assertRaises(im.common.LaneError):
                    im.run(CFG, {"discovery": [], "validation": [], "holdout": []}, out, prereg_sha="s")
                p2.assert_not_called()
                p1.assert_not_called()

    def test_verdict_present_refuses(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "verdict.json").write_text("{}")
            with mock.patch.object(im, "check_pin"):
                with self.assertRaises(im.common.LaneError):
                    im.run(CFG, {}, out, prereg_sha="s")

    def test_limit_refused(self):
        with self.assertRaises(im.common.LaneError):
            im.run(CFG, {}, Path("."), prereg_sha="s", limit=2)

    def test_pin_matches_committed_parser(self):
        im.check_pin(require_git=False)


if __name__ == "__main__":
    unittest.main()
