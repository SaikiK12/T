"""R550 bitstamp_px_v1: scripts/run_bitstamp_px.py and scripts/fetch_bitstamp_hl_prices.py, synthetic only.

Nothing here reads data/ or writes under the repository: fixtures live in temporary directories, the fetch script is
driven through a stub for its HTTP function (no network), and the mutation tests execute edited COPIES of the runner
source in memory (audit L-08): every mutant must be killed by the runner's own --selftest.
"""
import contextlib
import importlib.util
import io
import json
import math
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "run_bitstamp_px.py"


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rp = _load("run_bitstamp_px", "scripts/run_bitstamp_px.py")
fb = _load("fetch_bitstamp_hl_prices", "scripts/fetch_bitstamp_hl_prices.py")
quiet = lambda: contextlib.redirect_stdout(io.StringIO())  # noqa: E731
ENG = rp.real_engine()
G = ENG.gap


def _selftest_of_source(src):
    """Run --selftest of an edited copy of the runner (same __file__, so its ROOT is the real one). Raises on failure."""
    mod = type(rp)("run_bitstamp_px_mutant")
    mod.__file__ = str(RUNNER)
    exec(compile(src, str(RUNNER), "exec"), mod.__dict__)  # noqa: S102 - an in-memory test mutant
    with quiet():
        return mod.selftest()


# (name, old text, new text). Each must occur in the runner and the edited runner must FAIL its own selftest.
MUTANTS = [
    ("Newey-West lag 20 -> 19", "NW_LAG = 20", "NW_LAG = 19"),
    ("Newey-West lag used 20 -> 10", "eng.nw(x, NW_LAG)", "eng.nw(x, 10)"),
    ("t >= 2 -> t > 2", "t2 >= T_MIN", "t2 > T_MIN"),
    ("t minimum 2.0 -> 1.9", "T_MIN = 2.0", "T_MIN = 1.9"),
    ("top-10 share < 0.5 -> <= 0.5", "top2x < TOP_MAX", "top2x <= TOP_MAX"),
    ("top-10 share cap 0.5 -> 0.6", "TOP_MAX = 0.5 ", "TOP_MAX = 0.6 "),
    ("top-10 share not required", "and top2x is not None and math.isfinite(top2x) and top2x < TOP_MAX", ""),
    ("2x net > 0 -> not None", "ok = (pos(net2) and", "ok = (net2 is not None and"),
    ("first half not required", "t2 >= T_MIN and pos(half1_2x) and pos(half2_2x)", "t2 >= T_MIN and pos(half2_2x)"),
    ("second half not required", "t2 >= T_MIN and pos(half1_2x) and pos(half2_2x)", "t2 >= T_MIN and pos(half1_2x)"),
    ("1x net > 0 -> >= 0", 'return "PARTIAL" if pos(net1) else "NULL"',
     'return "PARTIAL" if (net1 is not None and net1 >= 0) else "NULL"'),
    ("mismatch > -> >=", "abs(pb - ph) > MISMATCH_TOL * ph", "abs(pb - ph) >= MISMATCH_TOL * ph"),
    ("mismatch denominator P_H -> P_B", "abs(pb - ph) > MISMATCH_TOL * ph", "abs(pb - ph) > MISMATCH_TOL * pb"),
    ("mismatch tolerance 2 % -> 2.1 %", "MISMATCH_TOL = 0.02 ", "MISMATCH_TOL = 0.021 "),
    ("axis day = bar open day (no +1)", "d = t // DAY_S + 1", "d = t // DAY_S"),
    ("axis window upper edge exclusive", "if first_axis <= d <= last_axis:", "if first_axis <= d < last_axis:"),
    ("axis window lower edge exclusive", "if first_axis <= d <= last_axis:", "if first_axis < d <= last_axis:"),
    ("window end axis day +1 kept", "day_num(WINDOW_START) - 1, day_num(WINDOW_END)", "day_num(WINDOW_START) - 1, day_num(WINDOW_END) + 1"),
    ("window start axis day - 1 -> 0", "day_num(WINDOW_START) - 1, day_num(WINDOW_END)", "day_num(WINDOW_START), day_num(WINDOW_END)"),
    ("thin volume 50k -> 50.001k", "THIN_USD = 50_000.0 ", "THIN_USD = 50_001.0 "),
    ("thin volume < -> <=", "(v < THIN_USD)", "(v <= THIN_USD)"),
    ("volume percentile 10 -> 11", "VOL_PCT = 10 ", "VOL_PCT = 11 "),
    ("volume median -> mean", "float(np.median(v))", "float(np.mean(v))"),
    ("notional = base volume, not close * volume", "VOL[i, jj - 1] = b[0] * b[1]", "VOL[i, jj - 1] = b[1]"),
    ("notional of the wrong bar (day d, not d-1)", "VOL[i, jj - 1] = b[0] * b[1]", "VOL[i, min(jj, n - 1)] = b[0] * b[1]"),
    ("price gap sign: rB + rH", "pg = rB - rH ", "pg = rB + rH "),
    ("price gap sign: rH - rB", "pg = rB - rH ", "pg = rH - rB "),
    ("simple return -> price ratio", "rB, rH = PB[:, 1:] / PB[:, :-1] - 1.0, PH[:, 1:] / PH[:, :-1] - 1.0",
     "rB, rH = PB[:, 1:] / PB[:, :-1] - 1.0, PH[:, 1:] / PH[:, :-1]"),
    ("return starts one day late", "PB[:, 1:] / PB[:, :-1] - 1.0, PH[:, 1:]", "PB[:, 1:] / PB[:, :-1] - 1.0, PH[:, 2:]"),
    ("price leg not signed by S", "fund_u, px_u = S * Gk, S * PXz", "fund_u, px_u = S * Gk, PXz"),
    ("portfolio price leg not weighted", "(Pw * PXz).sum(axis=0)", "PXz.sum(axis=0)"),
    ("portfolio price leg not signed", "(Pw * PXz).sum(axis=0)", "(w[None, :] * PXz).sum(axis=0)"),
    ("missing price leg earns -1 not 0", "PXz = np.where(pgok, pg, 0.0)", "PXz = np.where(pgok, pg, -1.0)"),
    ("without-variant ignores the day after a flag", "drop = Fw | flag[:, :-1]", "drop = Fw"),
    ("without-variant drops only the day after", "drop = Fw | flag[:, :-1]", "drop = flag[:, :-1]"),
    ("flag read at the wrong axis day", "Fw = flag[:, 1:] ", "Fw = flag[:, :-1] "),
    ("price leg left out of the net", "nets = {m: np.where(defined, ef + ep - cu[m] * Tp, math.nan) for m in g.COST_MULTS}",
     "nets = {m: np.where(defined, ef - cu[m] * Tp, math.nan) for m in g.COST_MULTS}"),
    ("cost left out of the net", "nets = {m: np.where(defined, ef + ep - cu[m] * Tp, math.nan) for m in g.COST_MULTS}",
     "nets = {m: np.where(defined, ef + ep - 0.5 * cu[m] * Tp, math.nan) for m in g.COST_MULTS}"),
    ("weights ignore the 10 slots", "w = 1.0 / np.maximum(g.SLOTS, nact)", "w = 1.0 / np.maximum(1, nact)"),
    ("no final liquidation", "Tp = g.turnover(Pw, ovl, last)", "Tp = g.turnover(Pw, ovl, [-1] * k)"),
    ("per-coin price leg not signed", "costs[f\"{m}x\"] = stats_px(eng, np.where(o, fund_u[i] + px_u[i] - cu[m] * T, math.nan))",
     "costs[f\"{m}x\"] = stats_px(eng, np.where(o, fund_u[i] + PXz[i] - cu[m] * T, math.nan))"),
    ("capital view not halved", "net_ann * CAPITAL_LEV / 2.0", "net_ann * CAPITAL_LEV"),
    ("stake view not net * 2 / 2", "net_ann * STAKE_LEV / 2.0", "net_ann * STAKE_LEV"),
    ("bill 4.13 % -> 4.14 %", "BILL_ANN = 0.0413 ", "BILL_ANN = 0.0414 "),
    ("excess over bill sign", "{k: v - BILL_ANN for k, v in base.items()}", "{k: v + BILL_ANN for k, v in base.items()}"),
    ("bootstrap block 30 -> 29", "BOOT_BLOCK = 30", "BOOT_BLOCK = 29"),
    ("bootstrap interval 90 % -> 80 %", "BOOT_PCT = (5.0, 95.0)", "BOOT_PCT = (10.0, 90.0)"),
    ("bootstrap seed 550 -> 551", "BOOT_SEED = 550", "BOOT_SEED = 551"),
    ("bootstrap reps 2000 -> 1000", "BOOT_REPS = 2000", "BOOT_REPS = 1000"),
    ("bootstrap start range off by one", "integers(0, n - block + 1,", "integers(0, n - block,"),
    ("bootstrap needs more than one block", "if n < block:", "if n <= block:"),
    ("bootstrap not cut to n", ".ravel()[:n]", ".ravel()[:n - 1]"),
    ("weekday off by one", "g.day_date(s0 + j).weekday() == wd", "g.day_date(s0 + j).weekday() == (wd + 1) % 7"),
    ("slope over y variance", "\"slope_y_on_x\": sxy / sxx if sxx > 0 else None", "\"slope_y_on_x\": sxy / syy if syy > 0 else None"),
    ("correlation not normalised", "sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else None", "sxy if sxx > 0 and syy > 0 else None"),
    ("mismatch denominator counts missing prices", "n_cd = int(both[:, 1:][ovl].sum())", "n_cd = int(ovl.sum())"),
    ("bars opened off 00:00 UTC accepted", "if t % DAY_S != 0:", "if False:"),
    ("repeated bar accepted", 'if out["t"] and t <= out["t"][-1]:', 'if out["t"] and t < out["t"][-1]:'),
    ("zero close accepted", 'if vals["close"] <= 0 or', 'if vals["close"] < 0 or'),
    ("negative volume accepted", 'or vals["volume"] < 0:', "or False:"),
    ("notional not checked", 'if abs(vals["notional"] - vals["close"] * vals["volume"])', 'if False and abs(vals["notional"] - vals["close"] * vals["volume"])'),
    ("symlinks accepted", "if p.is_symlink():\n            raise PxError(f\"{rel}: symlink refused\")",
     "if False:\n            raise PxError(f\"{rel}: symlink refused\")"),
    ("paths outside the repo accepted", "if not p.resolve().is_relative_to(real_root):", "if False:"),
    ("hash mismatch accepted", "if got != want:", "if False:"),
    ("second verification skipped", "    verify_after(layout, digest, pbytes, block, blobs)\n    log(", "    log("),
    ("second verification ignores pinned files", "if read_pinned(layout.root, block) != blobs:", "if False:"),
    ("second verification ignores the PREREG", "if d2 != digest or p2 != pbytes:", "if False:"),
    ("price manifest failures ignored", 'if man.get("failures"):', "if False:"),
    ("price manifest end not checked", 'str(man.get("end_exclusive", "0")) >= PX_END_MANIFEST', 'str(man.get("end_exclusive", "0")) >= PX_START_MANIFEST'),
    ("price manifest start not checked", 'str(man.get("start", "9")) <= PX_START_MANIFEST', 'str(man.get("start", "9")) <= PX_END_MANIFEST'),
    ("coin without prices accepted", "if key in skipped or key not in files:", "if False:"),
    ("manifest hash not compared", 'files[key].get("sha256") != block[rel]', "False"),
    ("price rows not compared with the manifest", "!= (ent[\"rows\"], ent[\"first_time\"], ent[\"last_time\"]):", "!= (len(bars[\"t\"]), bars[\"t\"][0], bars[\"t\"][-1]):"),
    ("engine not taken from the pinned bytes", 'gap = module_from_bytes("px_pinned_gap_engine", GAP_REL, blobs[GAP_REL])',
     'gap = module_from_bytes("px_pinned_gap_engine", GAP_REL, (ROOT / GAP_REL).read_bytes())'),
    ("existing results directory not refused", 'raise PxError(f"{layout.results} ', 'pass; _ = (f"{layout.results} ', "all"),
    ("result written without temp dir", "tmp.rename(layout.results)", "pass"),
    ("--data override added", 'ap.add_argument("--selftest"', 'ap.add_argument("--data")\n    ap.add_argument("--selftest"'),
    ("--out override added", 'ap.add_argument("--selftest"', 'ap.add_argument("--out")\n    ap.add_argument("--selftest"'),
    ("window start moved", "WINDOW_START = date(2025, 12, 5)", "WINDOW_START = date(2025, 12, 6)"),
    ("window end moved", "WINDOW_END = date(2026, 11, 30)", "WINDOW_END = date(2026, 12, 1)"),
    ("registry id changed", 'REGISTRY = "R550"', 'REGISTRY = "R549"'),
    # the PRIMARY missing-price rule (a missing price leg earns nothing, funding and price) and its reported-only variant
    ("missing price keeps its funding in the primary", "Gk = np.where(pgok, Gz, 0.0)", "Gk = Gz"),
    ("missing-price rule inverted", "Gk = np.where(pgok, Gz, 0.0)", "Gk = np.where(pgok, 0.0, Gz)"),
    ("missing-price rule only when P_B(d), P_B(d-1) missing", "pgok = np.isfinite(pg)", "pgok = np.isfinite(rB)"),
    ("missing-price rule only when P_H(d), P_H(d-1) missing", "pgok = np.isfinite(pg)", "pgok = np.isfinite(rH)"),
    ("missing-price rule ignores P(d-1)", "pgok = np.isfinite(pg)", "pgok = np.isfinite(PB[:, 1:] + PH[:, 1:])"),
    ("missing-price rule ignores P(d)", "pgok = np.isfinite(pg)", "pgok = np.isfinite(PB[:, :-1] + PH[:, :-1])"),
    ("portfolio funding keeps missing-price days", "ef = (Pw * Gk).sum(axis=0)", "ef = (Pw * Gz).sum(axis=0)"),
    ("portfolio net uses the kept funding", "nets = {m: np.where(defined, ef + ep - cu[m] * Tp", "nets = {m: np.where(defined, ef_all + ep - cu[m] * Tp"),
    ("per-coin funding keeps missing-price days", "fund_u, px_u = S * Gk, S * PXz", "fund_u, px_u = S * Gz, S * PXz"),
    ("costs charged only on earning days", "Tp = g.turnover(Pw, ovl, last)", "Tp = g.turnover(Pw * pgok, ovl, last)"),
    ("variant equals the primary", "nets_kf = {m: np.where(defined, ef_all + ep - cu[m] * Tp", "nets_kf = {m: np.where(defined, ef + ep - cu[m] * Tp"),
    ("variant drops the price leg", "nets_kf = {m: np.where(defined, ef_all + ep - cu[m] * Tp", "nets_kf = {m: np.where(defined, ef_all - cu[m] * Tp"),
    ("variant cost halved", "nets_kf = {m: np.where(defined, ef_all + ep - cu[m] * Tp", "nets_kf = {m: np.where(defined, ef_all + ep - 0.5 * cu[m] * Tp"),
    ("variant missing at 3x", 'stats_px(eng, nets_kf[m]) for m in g.COST_MULTS}', 'stats_px(eng, nets_kf[m]) for m in g.COST_MULTS if m != 3}'),
    ("variant 2x reports 1x", 'stats_px(eng, nets_kf[m]) for m in g.COST_MULTS}', 'stats_px(eng, nets_kf[1]) for m in g.COST_MULTS}'),
    ("without-flagged keeps funding on missing days", "(Pw * (Gk + PXz) * keep)", "(Pw * (Gz + PXz) * keep)"),
    ("funding-only net on the primary funding", "fnets = {m: np.where(defined, ef_all - cu[m] * Tp", "fnets = {m: np.where(defined, ef - cu[m] * Tp"),
    ("per-coin R549 cross-check on the primary funding", "fx = np.where(o, fund_all_u[i] - cu[m] * T", "fx = np.where(o, fund_u[i] - cu[m] * T"),
    ("portfolio daily funding keeps missing days", '"funding_earned": ef[j]', '"funding_earned": ef_all[j]'),
    ("portfolio gross funding keeps missing days", "ann(ef), \"price_gross_ann\"", "ann(ef_all), \"price_gross_ann\""),
    ("if-kept gross funding equals the primary", '"funding_gross_ann_if_kept_on_missing_price": ann(ef_all)', '"funding_gross_ann_if_kept_on_missing_price": ann(ef)'),
    ("weekday funding gross keeps missing days", '"funding_gross_ann": float(ef[m_].mean()', '"funding_gross_ann": float(ef_all[m_].mean()'),
    ("per-coin gross funding keeps missing days", 'float(fund_u[i][o].mean() * ANN_DAYS)', 'float(fund_all_u[i][o].mean() * ANN_DAYS)'),
    ("coin_days.csv price_missing inverted", '"price_missing": int(not pgok[i, j])', '"price_missing": int(pgok[i, j])'),
    ("coin_days.csv funding_if_kept is the primary", '"funding_if_kept": fund_all_u[i, j]', '"funding_if_kept": fund_u[i, j]'),
    ("portfolio missing-day count ignores the position", "int((ovl & ~pgok & (S != 0)).sum())", "int((ovl & ~pgok).sum())"),
    ("per-coin missing-day count ignores the position", "int((a_ & ~pgok[i]).sum())", "int((o & ~pgok[i]).sum())"),
    ("per-coin missing-day count ignores the overlap", "int((o & ~pgok[i]).sum()),", "int((~pgok[i]).sum()),"),
    ("missing-day funding share counts the primary funding", "float(ef_miss.sum() / fund_total)", "float(ef.sum() / fund_total)"),
    ("missing-day funding share over the primary funding", "fund_total = float(ef_all.sum())", "fund_total = float(ef.sum())"),
    ("missing-day funding counts every day", "ef_miss = (Pw * Gz * ~pgok).sum(axis=0)", "ef_miss = (Pw * Gz).sum(axis=0)"),
    ("missing-day funding not weighted", "ef_miss = (Pw * Gz * ~pgok).sum(axis=0)", "ef_miss = (S * Gz * ~pgok).sum(axis=0)"),
    ("per-coin share not weighted", "(Pw[i] * Gz[i] * ~pgok[i]).sum() / fund_total", "(S[i] * Gz[i] * ~pgok[i]).sum() / fund_total"),
    ("per-coin share over its own funding", "(Pw[i] * Gz[i] * ~pgok[i]).sum() / fund_total", "(Pw[i] * Gz[i] * ~pgok[i]).sum() / (Pw[i] * Gz[i]).sum()"),
    ("per-coin missing-day funding on observed days", "(fund_all_u[i] - fund_u[i])[o].mean()", "(fund_all_u[i])[o].mean()"),
    ("summary drops the primary-rule statement", '"missing_price": "coin-day with any of', '"missing_price_x": "coin-day with any of'),
    ("summary states the old rule", '"primary_rule": ("a coin-day whose price leg is missing (any of P_B(d), P_B(d-1), P_H(d), P_H(d-1)) earns "\n                             "nothing', '"primary_rule": ("a coin-day whose price leg is missing (any of P_B(d), P_B(d-1), P_H(d), P_H(d-1)) earns "\n                             "the funding only'),
]


class SelftestTests(unittest.TestCase):
    def test_selftest_passes_and_leaves_repository_alone(self):
        watched = [ROOT / p for p in ("data/bitstamp_px", "data/bitstamp_gap", "data/bitstamp_perps",
                                      "experiments/bitstamp_px_v1/results")]
        before = [rp._dir_snapshot(p) for p in watched]
        with quiet(), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(rp.main(["--selftest"]), 0)
        self.assertEqual([rp._dir_snapshot(p) for p in watched], before)

    def test_every_mutant_is_killed_by_the_selftest(self):
        src = RUNNER.read_text()
        survivors = []
        for m in MUTANTS:
            name, old, new = m[:3]
            with self.subTest(mutant=name):
                self.assertIn(old, src, f"mutation target of {name!r} not found")
                self.assertNotEqual(old, new)
                try:
                    _selftest_of_source(src.replace(old, new) if len(m) == 4 else src.replace(old, new, 1))
                except Exception:  # noqa: BLE001 - any failure of the selftest kills the mutant
                    continue
                survivors.append(name)
        self.assertEqual(survivors, [], f"mutants that the selftest does not catch: {survivors}")


class RuleTests(unittest.TestCase):
    def test_decision_matrix_has_one_failing_condition_per_row(self):
        base = dict(net1=0.1, net2=0.05, t2=2.0, h1=0.01, h2=0.01, top=0.4999)
        self.assertEqual(rp.decide_px(*base.values()), "DATA_PASS")
        for key, bad in (("net2", 0.0), ("t2", 1.999), ("h1", 0.0), ("h2", -0.1), ("top", 0.5), ("t2", None), ("top", None),
                         ("t2", math.nan), ("top", math.nan)):
            row = dict(base)
            row[key] = bad
            with self.subTest(key=key, bad=bad):
                self.assertEqual(rp.decide_px(*row.values()), "PARTIAL")
        self.assertEqual(rp.decide_px(0.0, -0.05, 3.0, 0.1, 0.1, 0.1), "NULL")
        self.assertEqual(rp.decide_px(None, None, None, None, None, None), "NULL")

    def test_mismatch_boundary_is_two_percent_of_hyperliquid(self):
        self.assertFalse(rp.mismatch_flag(102.0, 100.0))
        self.assertTrue(rp.mismatch_flag(102.0001, 100.0))
        self.assertFalse(rp.mismatch_flag(98.0, 100.0))
        self.assertTrue(rp.mismatch_flag(97.9999, 100.0))
        self.assertFalse(rp.mismatch_flag(100.0, 102.0))
        self.assertTrue(rp.mismatch_flag(100.0, 102.1))

    def test_axis_prices_use_the_bar_opened_the_day_before(self):
        d0 = G.day_num(date(2026, 1, 10))
        bars = rp.parse_bars(rp.synth_bars({d0: 100.0, d0 + 1: 110.0}), "t")
        self.assertEqual(rp.axis_series(bars, d0, d0 + 1), {d0: (100.0, 10.0), d0 + 1: (110.0, 10.0)})
        end = G.day_num(rp.WINDOW_END)
        late = rp.parse_bars(rp.synth_bars({end: 5.0, end + 1: 7.0}), "late")
        self.assertEqual(sorted(rp.axis_series(late, end - 5, end)), [end])

    def test_price_leg_sign_and_size_by_hand(self):
        ds = G.day_num(date(2026, 3, 1))
        days = range(-14, 20)
        pb = {ds + j: 100.0 * 1.02 ** j for j in range(-3, 14)}
        ph = {ds + j: 100.0 * 1.01 ** j for j in range(-3, 14)}
        px = rp._px_from(ENG, pb, ph)
        for gap_h, gap_b, sign in ((0.0008, 0.0, 1), (0.0, 0.0008, -1)):
            ser = G._series_from({ds + j: gap_h for j in days}, {ds + j: gap_b for j in days})
            res, daily, rows = rp.evaluate_px(ENG, ser, px, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
            for r in rows:
                self.assertEqual(r["S"], sign)
                self.assertAlmostEqual(r["earned_price"], sign * 0.01, places=12)
                self.assertAlmostEqual(r["earned_funding"], 0.0008, places=15)
            for m in (1, 2, 3):
                want = 10 * 0.1 * (0.0008 + sign * 0.01) - 0.1 * 2 * m * 6.5e-4
                self.assertAlmostEqual(sum(r[f"net_{m}x"] for r in daily), want, places=12)

    def test_report_has_all_cost_levels_and_the_three_bases(self):
        ds = G.day_num(date(2026, 3, 1))
        days = range(-14, 20)
        pb = {ds + j: 100.0 for j in range(-3, 14)}
        ser = G._series_from({ds + j: 0.0008 for j in days}, {ds + j: 0.0 for j in days})
        res, _, _ = rp.evaluate_px(ENG, ser, rp._px_from(ENG, pb, dict(pb)), ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
        costs = res["portfolio"]["costs"]
        self.assertEqual(sorted(costs), ["1x", "2x", "3x"])
        nets = [costs[k]["net_ann"] for k in ("1x", "2x", "3x")]
        self.assertGreater(nets[0], nets[1])
        self.assertGreater(nets[1], nets[2])
        self.assertAlmostEqual(nets[0] - nets[1], nets[1] - nets[2], places=9)
        v = costs["2x"]["views"]
        self.assertAlmostEqual(v["two_leg_capital_1x_margin"], nets[1] / 2)
        self.assertAlmostEqual(v["stake_2x_leverage"], nets[1])
        self.assertAlmostEqual(v["minus_bill"]["one_leg_notional"], nets[1] - 0.0413)
        for key in ("bootstrap_2x", "weekday_2x", "bitstamp_notional", "mismatch", "price_gap_vs_funding_gap", "components"):
            self.assertIn(key, res["portfolio"])

    def test_bootstrap_matches_an_independent_loop(self):
        x = np.cumsum(np.random.default_rng(1).normal(0, 1e-3, 95)) * 0.01 + 1e-4
        out = rp.block_bootstrap(x)
        starts = np.random.default_rng(550).integers(0, 95 - 30 + 1, size=(2000, 4))
        means = [sum(sum(x[s:s + 30]) for s in row[:3]) / 95 + sum(x[row[3]:row[3] + 5]) / 95 for row in starts]
        lo, hi = np.percentile(np.array(means) * 365, [5, 95])
        self.assertAlmostEqual(out["lo"], lo, places=9)
        self.assertAlmostEqual(out["hi"], hi, places=9)

    def test_parse_bars_rejects_bad_files(self):
        head = b"time_unix,open,high,low,close,volume,notional\n"
        self.assertEqual(rp.parse_bars(head + b"86400,1,2,0.5,2,3,6\n", "x")["close"], [2.0])
        for bad in (b"86401,1,1,1,1,1,1\n", b"86400,1,1,1,0,1,0\n", b"86400,1,1,1,1,-1,-1\n", b"86400,1,1,1,1,1,2\n",
                    b"86400,1,1,1,nan,1,1\n", b"86400,1,1,1,1,1,1\n86400,1,1,1,1,1,1\n"):
            with self.subTest(bad=bad), self.assertRaises(rp.PxError):
                rp.parse_bars(head + bad, "x")
        with self.assertRaises(rp.PxError):
            rp.parse_bars(b"time_unix,close\n86400,1\n", "x")


class MissingPriceRuleTests(unittest.TestCase):
    """PRIMARY rule: a coin-day with a missing price leg earns nothing (funding and price), position and costs unchanged.
    The old rule (zero price leg, funding kept) is the reported-only variant keep_funding_on_missing_price."""

    DS = G.day_num(date(2026, 3, 1))
    WIN = (date(2026, 3, 1), date(2026, 3, 10))
    FUND, PRICE = 0.0008, 0.005                      # G per day; price gap per day (Bitstamp +1 %, Hyperliquid +0.5 %)

    def setUp(self):
        ds = self.DS
        self.pb = {ds + j: 100.0 * 1.01 ** j for j in range(-3, 14)}
        self.ph = {ds + j: 100.0 * 1.005 ** j for j in range(-3, 14)}
        days = range(-14, 20)
        self.ser = G._series_from({ds + j: self.FUND for j in days}, {ds + j: 0.0 for j in days})

    def run_with(self, pb=None, ph=None, ser=None):
        pb, ph = self.pb if pb is None else pb, self.ph if ph is None else ph
        return rp.evaluate_px(ENG, self.ser if ser is None else ser, rp._px_from(ENG, pb, ph), ["AAA"], *self.WIN)

    def expect(self, res, daily, rows, miss):
        """Hand-computed nets: one coin at weight 1/10, entry and liquidation cost 2 x 0.1 x mult x 6.5 bp."""
        w, day = 0.1, 0.1 * (self.FUND + self.PRICE)
        for j, r in enumerate(rows):
            self.assertEqual(r["price_missing"], int(j in miss), j)
            self.assertEqual(r["S"], 1, j)                                       # the position is kept
            self.assertEqual(r["earned_funding"], 0.0 if j in miss else self.FUND, j)
            self.assertEqual(r["funding_if_kept"], self.FUND, j)
            self.assertAlmostEqual(r["earned_price"], 0.0 if j in miss else self.PRICE, places=12)
        for m in (1, 2, 3):
            cost = w * 2 * m * 6.5e-4
            primary = (10 * day - len(miss) * day - cost) / 10 * 365
            kept = (10 * day - len(miss) * w * self.PRICE - cost) / 10 * 365
            self.assertAlmostEqual(res["portfolio"]["costs"][f"{m}x"]["net_ann"], primary, places=9)
            self.assertAlmostEqual(res["portfolio"]["missing_price_variants"]["keep_funding_on_missing_price"][f"{m}x"]["net_ann"],
                                   kept, places=9)
            self.assertAlmostEqual(res["portfolio"]["components"]["funding_only_net_ann"][f"{m}x"],
                                   (10 * w * self.FUND - cost) / 10 * 365, places=9)
        return res["portfolio"]["price_leg_missing"]

    def test_either_venue_and_either_day_of_a_price_kills_two_days(self):
        ds = self.DS
        for venue in ("bitstamp", "hyperliquid"):
            pb = {d: v for d, v in self.pb.items() if not (venue == "bitstamp" and d == ds + 5)}
            ph = {d: v for d, v in self.ph.items() if not (venue == "hyperliquid" and d == ds + 5)}
            with self.subTest(venue=venue):
                res, daily, rows = self.run_with(pb, ph)
                info = self.expect(res, daily, rows, {5, 6})
                self.assertEqual((info["coin_days_in_overlap"], info["coin_days_with_position"]), (2, 2))
                self.assertAlmostEqual(info["share_of_funding_gross_from_missing_price_days"], 0.2, places=12)

    def test_window_edges(self):
        ds = self.DS
        for gone, miss in ((ds - 1, {0}), (ds, {0, 1}), (ds - 2, set()), (ds + 9, {9}), (ds + 10, set())):
            with self.subTest(missing_axis_day=gone - ds):
                res, daily, rows = self.run_with({d: v for d, v in self.pb.items() if d != gone})
                info = self.expect(res, daily, rows, miss)
                self.assertEqual(info["coin_days_in_overlap"], len(miss))
                self.assertAlmostEqual(info["share_of_funding_gross_from_missing_price_days"], len(miss) / 10, places=12)

    def test_dormant_listing_earns_only_its_complete_days(self):
        ds = self.DS
        four_bars = {d: v for d, v in self.pb.items() if d in (ds + 2, ds + 3, ds + 4, ds + 8)}
        res, daily, rows = self.run_with(four_bars)
        info = self.expect(res, daily, rows, {0, 1, 2, 5, 6, 7, 8, 9})
        self.assertEqual(info["coin_days_with_position"], 8)
        self.assertAlmostEqual(info["share_of_funding_gross_from_missing_price_days"], 0.8, places=12)
        self.assertAlmostEqual(res["portfolio"]["components"]["funding_gross_ann"], 2 * 0.1 * self.FUND / 10 * 365, places=9)

    def test_per_coin_report_and_share_of_the_portfolio_funding(self):
        ds = self.DS
        px = {"AAA": rp._px_from(ENG, {d: v for d, v in self.pb.items() if d != ds + 5}, self.ph)["AAA"],
              "BBB": rp._px_from(ENG, self.pb, self.ph)["AAA"]}
        ser = {"AAA": self.ser["AAA"], "BBB": self.ser["AAA"]}
        res, _, _ = rp.evaluate_px(ENG, ser, px, ["AAA", "BBB"], *self.WIN)
        a, b = res["per_coin"]["AAA"], res["per_coin"]["BBB"]
        self.assertEqual((a["price_leg_missing_days"], a["price_leg_missing_days_with_position"]), (2, 2))
        self.assertEqual((b["price_leg_missing_days"], b["price_leg_missing_days_with_position"]), (0, 0))
        self.assertAlmostEqual(a["share_of_portfolio_funding_gross_from_missing_price_days"], 0.1, places=12)
        self.assertEqual(b["share_of_portfolio_funding_gross_from_missing_price_days"], 0.0)
        self.assertAlmostEqual(res["portfolio"]["price_leg_missing"]["share_of_funding_gross_from_missing_price_days"], 0.1, places=12)
        self.assertAlmostEqual(a["funding_gross_ann"], 8 * self.FUND / 10 * 365, places=9)
        self.assertAlmostEqual(a["funding_gross_ann_on_missing_price_days"], 2 * self.FUND / 10 * 365, places=9)

    def test_missing_day_without_a_position_is_counted_apart_and_share_is_undefined_at_zero_funding(self):
        ds = self.DS
        days = range(-14, 20)
        ser = G._series_from({ds + j: 0.0001 for j in days}, {ds + j: 0.0 for j in days})      # 3.65 %/yr: below the 5 % threshold
        res, _, rows = self.run_with({d: v for d, v in self.pb.items() if d != ds + 5}, ser=ser)
        self.assertTrue(all(r["S"] == 0 for r in rows))
        info = res["portfolio"]["price_leg_missing"]
        self.assertEqual((info["coin_days_in_overlap"], info["coin_days_with_position"]), (2, 0))
        self.assertIsNone(info["share_of_funding_gross_from_missing_price_days"])
        self.assertEqual(res["per_coin"]["AAA"]["price_leg_missing_days_with_position"], 0)

    def test_missing_prices_outside_the_overlap_are_not_counted(self):
        ds = self.DS
        ser = G._series_from({ds + j: self.FUND for j in range(-14, 7)}, {ds + j: 0.0 for j in range(-14, 7)})   # overlap days 0..6
        pb = {d: v for d, v in self.pb.items() if d not in (ds + 5, ds + 8)}        # days 5, 6 inside; 8, 9 outside the overlap
        res, _, rows = self.run_with(pb, ser=ser)
        self.assertEqual(len(rows), 7)
        info = res["portfolio"]["price_leg_missing"]
        self.assertEqual((info["coin_days_in_overlap"], info["coin_days_with_position"]), (2, 2))
        self.assertEqual((res["per_coin"]["AAA"]["price_leg_missing_days"], res["per_coin"]["AAA"]["price_leg_missing_days_with_position"]), (2, 2))

    def test_flagged_coin_days_are_not_dropped_in_the_primary_and_without_does_not_double_subtract(self):
        ds = self.DS
        flat = {d: 100.0 for d in range(ds - 3, ds + 14)}
        pbc = {d: v for d, v in flat.items() if d != ds + 4}                  # missing days 4 and 5
        phc = dict(flat)
        phc[ds + 3] = 98.0                                                    # flagged day 3 (and day 4 in 'without')
        res, _, rows = self.run_with(pbc, phc)
        self.assertEqual([r["flagged"] for r in rows], [0, 0, 0, 1, 0, 0, 0, 0, 0, 0])
        earned = [r["earned_funding"] + r["earned_price"] for r in rows]
        cost = 0.1 * 2 * 2 * 6.5e-4
        variants = res["portfolio"]["mismatch_flag_variants"]
        self.assertAlmostEqual(res["portfolio"]["costs"]["2x"]["net_ann"], (0.1 * sum(earned) - cost) / 10 * 365, places=9)
        self.assertAlmostEqual(variants["without_flagged_coin_days"]["2x"]["net_ann"],
                               (0.1 * sum(e for j, e in enumerate(earned) if j not in (3, 4)) - cost) / 10 * 365, places=9)
        self.assertEqual(variants["coin_days_dropped_in_without"], 2)
        self.assertAlmostEqual(res["portfolio"]["missing_price_variants"]["keep_funding_on_missing_price"]["2x"]["net_ann"],
                               (0.1 * (sum(earned) + 2 * self.FUND) - cost) / 10 * 365, places=9)

    def test_summary_states_the_rule_and_carries_the_variant_at_all_cost_levels(self):
        res, _, _ = self.run_with({d: v for d, v in self.pb.items() if d != self.DS + 5})
        variants = res["portfolio"]["missing_price_variants"]
        self.assertEqual(sorted(variants["keep_funding_on_missing_price"]), ["1x", "2x", "3x"])
        self.assertIn("earns nothing", variants["primary_rule"])
        self.assertIn("funding is still earned", variants["rule_keep_funding_on_missing_price"])
        nets = [variants["keep_funding_on_missing_price"][f"{m}x"]["net_ann"] for m in (1, 2, 3)]
        self.assertAlmostEqual(nets[0] - nets[1], nets[1] - nets[2], places=9)

    def test_coin_days_csv_columns_carry_the_missing_flag_and_the_kept_funding(self):
        for col in ("price_missing", "earned_funding", "earned_price", "funding_if_kept"):
            self.assertIn(col, rp.COIN_COLS)


class PipelineTests(unittest.TestCase):
    H = staticmethod(lambda c, d: 0.0004)
    B = staticmethod(lambda c, d: 0.0001)
    PB = staticmethod(lambda c, d: 100.0 * 1.0005 ** (d - 20_000))
    PH = staticmethod(lambda c, d: 100.0 * 1.0003 ** (d - 20_000))

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="bitstamp_px_test_")
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.lo, self.hi = G.day_num(date(2025, 11, 20)), G.day_num(date(2026, 1, 20))

    def root(self, name, coins=("BTC", "ETH"), **kw):
        return rp._make_root(ENG, self.tmp / name, list(coins), self.lo, self.hi, self.H, self.B, self.PB, self.PH, **kw)

    def run_quiet(self, lay, **kw):
        with quiet():
            return rp.run_pipeline(lay, **kw)

    def test_clean_run_writes_three_files(self):
        lay = self.root("a")
        summary = self.run_quiet(lay)
        self.assertEqual(sorted(p.name for p in lay.results.iterdir()), ["coin_days.csv", "portfolio_daily.csv", "summary.json"])
        on_disk = json.loads((lay.results / "summary.json").read_text())
        self.assertEqual((on_disk["registry_id"], on_disk["method"], on_disk["trials"]), ("R550", "M574", 1))
        self.assertEqual(on_disk["coins_used"], ["BTC", "ETH"])
        self.assertIn(on_disk["decision"]["outcome"], ("DATA_PASS", "PARTIAL", "NULL"))
        self.assertEqual(summary["decision"], on_disk["decision"])
        header = (lay.results / "portfolio_daily.csv").read_text().splitlines()[0]
        self.assertEqual(header, ",".join(rp.DAILY_COLS))
        self.assertEqual((lay.results / "coin_days.csv").read_text().splitlines()[0], ",".join(rp.COIN_COLS))

    def test_edit_between_measurement_and_second_check_writes_nothing(self):
        for rel in (rp.px_rel("bitstamp", "BTC"), "data/bitstamp_perps/funding/dogeusd-perp.csv", rp.GAP_REL):
            with self.subTest(rel=rel):
                lay = self.root("b_" + rel.replace("/", "_"))
                target = lay.root / rel

                def edit(stage, target=target):
                    target.write_bytes(target.read_bytes() + b"\n")

                with self.assertRaises(rp.PxError):
                    self.run_quiet(lay, hook=edit)
                self.assertFalse(lay.results.exists())
                self.assertEqual(list(lay.lane.glob("results.tmp.*")), [])

    def test_edit_before_the_run_is_refused_for_every_kind_of_pinned_file(self):
        for rel in (rp.px_rel("hyperliquid", "ETH"), "data/bitstamp_perps/funding/ethusd-perp.csv", rp.GAP_REL, "lab/stats.py",
                    rp.PX_MANIFEST, "data/bitstamp_gap/hl_funding/BTC.csv", "scripts/run_bitstamp_px.py"):
            with self.subTest(rel=rel):
                lay = self.root("c_" + rel.replace("/", "_"))
                (lay.root / rel).write_bytes((lay.root / rel).read_bytes() + b"\n")
                with self.assertRaisesRegex(rp.PxError, "sha256"):
                    self.run_quiet(lay)
                self.assertFalse(lay.results.exists())

    def test_symlink_missing_and_unpinned_price_files_are_refused(self):
        lay = self.root("d")
        p = lay.root / rp.px_rel("bitstamp", "ETH")
        other = self.tmp / "copy.csv"
        other.write_bytes(p.read_bytes())
        p.unlink()
        p.symlink_to(other)
        with self.assertRaisesRegex(rp.PxError, "symlink"):
            self.run_quiet(lay)
        p.unlink()
        with self.assertRaisesRegex(rp.PxError, "missing"):
            self.run_quiet(lay)
        with self.assertRaisesRegex(rp.PxError, "no price history"):
            self.run_quiet(self.root("d2", skip_px=("bitstamp/ETH.csv",)))
        with self.assertRaisesRegex(rp.PxError, "failures"):
            self.run_quiet(self.root("d3", tamper_px_manifest=True))

    def test_second_run_does_not_replace_results(self):
        lay = self.root("e")
        self.run_quiet(lay)
        keep = (lay.results / "summary.json").read_bytes()
        with self.assertRaises(rp.PxError):
            self.run_quiet(lay)
        self.assertEqual((lay.results / "summary.json").read_bytes(), keep)

    def test_cli_has_no_data_or_out_override(self):
        for flag in ("--data", "--out"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                rp._parse_args([flag, "/tmp/x"])

    def test_print_inputs_lists_hashes_and_marks_missing_price_files(self):
        lay = self.root("f")
        for p in (lay.root / rp.PX_DIR).rglob("*"):
            if p.is_file():
                p.unlink()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rp.print_inputs(lay)
        lines = buf.getvalue().splitlines()
        self.assertIn(f"# MISSING {rp.PX_MANIFEST}", lines)
        self.assertTrue(all(len(ln.split("  ")[0]) == 64 for ln in lines if not ln.startswith("#")))
        self.assertIn(f"{rp.sha256_file(lay.root / rp.GAP_REL)}  {rp.GAP_REL}", lines)

    def test_inputs_block_parser_is_strict(self):
        h = "0" * 64
        self.assertEqual(rp.parse_block(f"```inputs\n{h}  a/b.csv\n```"), {"a/b.csv": h})
        for bad in (f"{h} a", f"{h}  /abs", f"{h}  ../up", "zz  a", f"{h}  a\n{h}  a"):
            with self.subTest(bad=bad), self.assertRaises(rp.PxError):
                rp.parse_block(f"```inputs\n{bad}\n```")


class PreregTests(unittest.TestCase):
    PATH = ROOT / "experiments" / "bitstamp_px_v1" / "PREREG.md"

    def test_prereg_pins_the_current_code_and_the_r549_inputs(self):
        self.assertTrue(self.PATH.exists())
        block = rp.parse_block(self.PATH.read_text())
        for rel in rp.GAP_BASE_PINS[:4] + rp.OWN_PINS:
            self.assertEqual(block[rel], rp.sha256_file(ROOT / rel), rel)
        r549 = rp.parse_block((ROOT / "experiments" / "bitstamp_gap_v1" / "PREREG.md").read_text())
        for rel, h in r549.items():
            if rel.startswith("data/") or rel in ("scripts/run_bitstamp_gap.py", "scripts/fetch_hl_funding_bitstamp.py"):
                self.assertEqual(block.get(rel), h, f"{rel} differs from the R549 PREREG pin")
        for c in rp.COINS:
            self.assertIn(G.bs_rel(c), block)

    def test_prereg_states_the_decision_constants(self):
        text = self.PATH.read_text()
        for needle in ("R550", "M574", "lag 20", "0.5", "2%", "50k", "30-day", "4.13", "10 slots", "2025-12-05", "2026-11-30",
                       "P(DATA_PASS)", "Pre-mortem", "close of the daily bar that OPENED on d-1",
                       "keep_funding_on_missing_price", "**earns nothing**", "P(DATA_PASS) = 0.14"):
            self.assertIn(needle, text, needle)
        for stale in ("price leg of day d is 0", "zero price leg when missing", "missing price leg is 0 for that day",
                      "0 for the day when any of four prices is missing", "missing bar = missing price leg, counted, never zero price",
                      "The position and the funding are unchanged"):
            self.assertNotIn(stale, text, stale)
        self.assertRegex(text, r"(?m)^- \*\*Registry id:\*\* R550$")


class FetchTests(unittest.TestCase):
    """The fetch script against a stubbed HTTP function. No network, nothing written outside a temp directory."""

    START = "2025-01-01T00:00:00Z"
    END = "2025-02-01T00:00:00Z"
    DAY = 86_400

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="bitstamp_px_fetch_")
        self.out = Path(self._tmp.name) / "px"
        self.addCleanup(self._tmp.cleanup)
        self.t0 = fb.epoch_s(self.START)

    def bars(self, n, base=100.0, vol=2.0, skip=()):
        return [{"t": self.t0 + k * self.DAY, "close": base + k, "vol": vol} for k in range(n) if k not in skip]

    def stub(self, bs, hl, fail=()):
        calls = []

        def http(url, body=None, tries=6):
            calls.append((url, body))
            if body is None:                                        # Bitstamp GET
                u = urlparse(url)
                q = parse_qs(u.query)
                coin = u.path.rstrip("/").split("/")[-1][:-len("usd-perp")].upper()
                if coin in fail:
                    raise RuntimeError("boom")
                rows = sorted((b for b in bs.get(coin, []) if b["t"] <= int(q["end"][0])), key=lambda b: b["t"])
                rows = rows[-int(q["limit"][0]):]
                return json.dumps({"data": {"pair": coin + "/USD", "ohlc": [
                    {"timestamp": str(b["t"]), "open": str(b["close"] - 1), "high": str(b["close"] + 1),
                     "low": str(b["close"] - 2), "close": str(b["close"]), "volume": str(b["vol"])} for b in rows]}}).encode()
            coin = body["req"]["coin"]
            if coin in fail:
                raise RuntimeError("boom")
            rows = [b for b in hl.get(coin, []) if body["req"]["startTime"] <= b["t"] * 1000 < body["req"]["endTime"]]
            return json.dumps([{"t": b["t"] * 1000, "T": b["t"] * 1000 + 86_399_999, "s": coin, "i": "1d", "o": str(b["close"] - 1),
                                "c": str(b["close"]), "h": str(b["close"] + 1), "l": str(b["close"] - 2), "v": str(b["vol"]), "n": 5}
                               for b in rows]).encode()

        return http, calls

    def run_fetch(self, bs, hl, coins, fail=(), extra=(), limit=None):
        http, calls = self.stub(bs, hl, fail)
        with mock.patch.object(fb, "http", http), mock.patch.object(fb, "COINS", coins), mock.patch.object(fb, "PACE_S", 0.0), \
                mock.patch.object(fb, "BS_LIMIT", limit or fb.BS_LIMIT), quiet(), contextlib.redirect_stderr(io.StringIO()):
            code = fb.main(["--start", self.START, "--end", self.END, "--out", str(self.out), *extra])
        return code, calls

    def test_pages_backwards_writes_notional_and_manifest(self):
        data = {"BTC": self.bars(31)}
        code, calls = self.run_fetch(data, data, ["BTC", "ZZZ"], limit=10)
        self.assertEqual(code, 0)
        man = json.loads((self.out / "manifest.json").read_text())
        self.assertEqual(man["skipped_no_data"], ["bitstamp/ZZZ.csv", "hyperliquid/ZZZ.csv"])
        for venue in ("bitstamp", "hyperliquid"):
            ent = man["files"][f"{venue}/BTC.csv"]
            self.assertEqual((ent["rows"], ent["first_time"], ent["last_time"], ent["dropped_still_forming"]),
                             (31, self.t0, self.t0 + 30 * self.DAY, 0))
            path = self.out / venue / "BTC.csv"
            self.assertEqual(ent["sha256"], fb.hashlib.sha256(path.read_bytes()).hexdigest())
            lines = path.read_text().splitlines()
            self.assertEqual(lines[0], "time_unix,open,high,low,close,volume,notional")
            first = lines[1].split(",")
            self.assertEqual((int(first[0]), first[4], first[5], float(first[6])), (self.t0, "100.0", "2.0", 200.0))
        bs_urls = [u for u, b in calls if b is None and "btcusd-perp" in u]
        self.assertEqual(len(bs_urls), 4)                                   # 31 bars, 10 per page, paged backwards
        ends = [int(parse_qs(urlparse(u).query)["end"][0]) for u in bs_urls]
        self.assertEqual(ends[0], fb.epoch_s(self.END))
        self.assertTrue(all(a > b for a, b in zip(ends, ends[1:])))
        self.assertTrue(all("step=86400" in u and "limit=10" in u for u in bs_urls))
        hl_bodies = [b for u, b in calls if b is not None]
        self.assertEqual(hl_bodies[0], {"type": "candleSnapshot", "req": {"coin": "BTC", "interval": "1d",
                                                                           "startTime": self.t0 * 1000,
                                                                           "endTime": fb.epoch_s(self.END) * 1000}})
        self.assertEqual(len((self.out / "receipts.jsonl").read_text().splitlines()), len(calls))

    def test_default_request_matches_the_specification(self):
        http, calls = self.stub({"BTC": self.bars(3)}, {"BTC": self.bars(3)})
        with mock.patch.object(fb, "http", http), mock.patch.object(fb, "COINS", ["BTC"]), mock.patch.object(fb, "PACE_S", 0.0), \
                quiet(), contextlib.redirect_stderr(io.StringIO()):
            fb.main(["--out", str(self.out)])
        url = calls[0][0]
        self.assertEqual(url, f"https://www.bitstamp.net/api/v2/ohlc/btcusd-perp/?step=86400&limit=1000&end={fb.epoch_s(fb.DEFAULT_END)}")
        self.assertEqual((fb.DEFAULT_START, fb.DEFAULT_END), ("2025-11-15T00:00:00Z", "2026-12-01T00:00:00Z"))
        self.assertEqual(fb.COINS, rp.COINS)
        self.assertEqual(fb.OUT, ROOT / "data" / "bitstamp_px")

    def test_gaps_dedupe_and_forming_bars(self):
        data = {"ETH": self.bars(20, skip={5, 6}) + self.bars(3)}              # duplicates of the first three bars
        code, _ = self.run_fetch(data, data, ["ETH"])
        self.assertEqual(code, 0)
        ent = json.loads((self.out / "manifest.json").read_text())["files"]["bitstamp/ETH.csv"]
        self.assertEqual((ent["rows"], len(ent["missing_days"])), (18, 2))
        rows = [[0], [self.DAY], [2 * self.DAY]]
        self.assertEqual(fb.complete_only(rows, 2 * self.DAY), ([[0], [self.DAY]], 1))
        self.assertEqual(fb.complete_only(rows, 2 * self.DAY - 1), ([[0]], 2))
        self.assertEqual(fb.complete_only(rows, 3 * self.DAY), (rows, 0))

    def test_failure_exits_1_and_leaves_no_csv(self):
        data = {"BTC": self.bars(5), "ETH": self.bars(5)}
        code, _ = self.run_fetch(data, data, ["BTC", "ETH"], fail=("ETH",))
        self.assertEqual(code, 1)
        self.assertTrue((self.out / "bitstamp" / "BTC.csv").exists())
        self.assertFalse((self.out / "bitstamp" / "ETH.csv").exists() or (self.out / "hyperliquid" / "ETH.csv").exists())
        man = json.loads((self.out / "manifest.json").read_text())
        self.assertEqual(sorted(f["file"] for f in man["failures"]), ["bitstamp/ETH.csv", "hyperliquid/ETH.csv"])

    def test_refuses_to_overwrite_manifest_receipts_or_csv(self):
        for existing in ("manifest.json", "receipts.jsonl", "bitstamp/BTC.csv"):
            with self.subTest(existing=existing):
                if self.out.exists():
                    import shutil
                    shutil.rmtree(self.out)
                (self.out / "bitstamp").mkdir(parents=True)
                (self.out / existing).write_text("keep")
                code, calls = self.run_fetch({"BTC": self.bars(5)}, {"BTC": self.bars(5)}, ["BTC"])
                self.assertEqual(code, 2)
                self.assertEqual(calls, [])
                self.assertEqual((self.out / existing).read_text(), "keep")

    def test_receipts_are_opened_exclusively(self):
        src = (ROOT / "scripts" / "fetch_bitstamp_hl_prices.py").read_text()
        self.assertIn('open(out / "receipts.jsonl", "x")', src)

    def test_refuses_bad_windows(self):
        for extra in (["--end", "2024-01-01T00:00:00Z"], ["--start", "2025-01-01T06:00:00Z"], ["--end", "2999-01-01T00:00:00Z"]):
            with self.subTest(extra=extra):
                code, calls = self.run_fetch({}, {}, ["BTC"], extra=extra)
                self.assertEqual(code, 2)
                self.assertEqual(calls, [])

    def test_bar_not_opened_at_midnight_and_malformed_pages_are_failures(self):
        off = {"BTC": [{"t": self.t0 + 3600, "close": 1.0, "vol": 1.0}]}
        self.assertEqual(self.run_fetch(off, {}, ["BTC"])[0], 1)
        with mock.patch.object(fb, "http", lambda url, body=None, tries=6: json.dumps({"data": {}}).encode()), \
                self.assertRaises(RuntimeError):
            fb.bitstamp_bars("BTC", self.t0, self.t0 + self.DAY, io.StringIO())

    def test_page_cap_raises_instead_of_truncating(self):
        def endless(url, body=None, tries=6):
            end = int(parse_qs(urlparse(url).query)["end"][0]) // self.DAY * self.DAY
            return json.dumps({"data": {"ohlc": [{"timestamp": str(end - k * self.DAY), "open": "1", "high": "1", "low": "1",
                                                  "close": "1", "volume": "1"} for k in range(2)]}}).encode()

        with mock.patch.object(fb, "http", endless), mock.patch.object(fb, "BS_LIMIT", 2), mock.patch.object(fb, "MAX_PAGES", 3), \
                mock.patch.object(fb, "PACE_S", 0.0), self.assertRaisesRegex(RuntimeError, "page cap"):
            fb.bitstamp_bars("BTC", 0, 10 ** 9 // self.DAY * self.DAY, io.StringIO())

    def test_valid_coin_names(self):
        self.assertTrue(all(fb.valid_coin(c) for c in fb.COINS))
        for bad in ("BTC\n", "../x", "", "a b"):
            self.assertFalse(fb.valid_coin(bad))


if __name__ == "__main__":
    unittest.main()
