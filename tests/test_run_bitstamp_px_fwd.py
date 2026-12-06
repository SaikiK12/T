"""R551 bitstamp_px_fwd: scripts/run_bitstamp_px_fwd.py and scripts/fetch_bitstamp_px_fwd.py, synthetic only.

Nothing here reads data/ or writes under the repository: fixtures live in temporary directories, the fetch wrapper is
driven with stub fetchers (no network, no clock but an injected one), and the mutation tests execute edited COPIES of the
runner source in memory (audit L-08): every mutant must be killed by the runner's own --selftest.
"""
import concurrent.futures
import contextlib
import importlib.util
import io
import json
import math
import multiprocessing
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "run_bitstamp_px_fwd.py"


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rf = _load("run_bitstamp_px_fwd", "scripts/run_bitstamp_px_fwd.py")
ff = _load("fetch_bitstamp_px_fwd", "scripts/fetch_bitstamp_px_fwd.py")
quiet = lambda: contextlib.redirect_stdout(io.StringIO())  # noqa: E731
PX, ENG = rf.real_modules()
G = ENG.gap


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bvn_cdf_below(c2, c3, rho, n=40001, lo=-9.0):
    """P(Z2 < c2, Z3 < c3) for a standard bivariate normal with correlation rho (trapezoid rule on the conditional form)."""
    xs = np.linspace(lo, c2, n)
    pdf = np.exp(-0.5 * xs ** 2) / math.sqrt(2.0 * math.pi)
    cdf = 0.5 * (1.0 + np.array([math.erf(((c3 - rho * x) / math.sqrt(1.0 - rho * rho)) / math.sqrt(2.0)) for x in xs]))
    return float(np.trapezoid(pdf * cdf, xs))


def utc(y, m, d, hh=0, mm=0, ss=0):
    return datetime(y, m, d, hh, mm, ss, tzinfo=timezone.utc)


def selftest_of_source(src):
    """Run --selftest of an edited copy of the runner (same __file__, so its ROOT is the real one). Raises on failure."""
    mod = type(rf)("run_bitstamp_px_fwd_mutant")
    mod.__file__ = str(RUNNER)
    exec(compile(src, str(RUNNER), "exec"), mod.__dict__)  # noqa: S102 - an in-memory test mutant
    with quiet(), contextlib.redirect_stderr(io.StringIO()):
        return mod.selftest()


def survives(args):
    """(name, True) when the mutant is NOT caught by its own selftest."""
    name, src = args
    try:
        selftest_of_source(src)
    except BaseException:  # noqa: BLE001 - any failure of the selftest kills the mutant
        return name, False
    return name, True


# (name, old text, new text). Each must occur in the runner and the edited runner must FAIL its own selftest.
MUTANTS = [
    # ids, windows, dates, day counts
    ("registry id", 'REGISTRY = "R551"', 'REGISTRY = "R550"'),
    ("method id", 'METHOD = "M575"', 'METHOD = "M574"'),
    ("lane name", 'LANE_NAME = "bitstamp_px_fwd"', 'LANE_NAME = "bitstamp_px_fwd2"'),
    ("window start +1 day", "FWD_START = date(2026, 12, 7)", "FWD_START = date(2026, 12, 8)"),
    ("window start -1 day", "FWD_START = date(2026, 12, 7)", "FWD_START = date(2026, 12, 6)"),
    ("look 1 has 89 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 89, 2: 180, 3: 365}"),
    ("look 1 has 91 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 91, 2: 180, 3: 365}"),
    ("look 2 has 179 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 90, 2: 179, 3: 365}"),
    ("look 2 has 181 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 90, 2: 181, 3: 365}"),
    ("window end off by one", "FWD_START + timedelta(days=LOOK_DAYS[look] - 1)", "FWD_START + timedelta(days=LOOK_DAYS[look])"),
    ("window end one short", "FWD_START + timedelta(days=LOOK_DAYS[look] - 1)", "FWD_START + timedelta(days=LOOK_DAYS[look] - 2)"),
    ("look 1 read date a day early", "READ_DATES = {1: date(2027, 3, 7)", "READ_DATES = {1: date(2027, 3, 6)"),
    ("look 1 read date a day late", "READ_DATES = {1: date(2027, 3, 7)", "READ_DATES = {1: date(2027, 3, 8)"),
    ("look 2 read date a day early", "2: date(2027, 6, 5),", "2: date(2027, 6, 4),"),
    ("look 2 read date a day late", "2: date(2027, 6, 5),", "2: date(2027, 6, 6),"),
    ("read date is exclusive", "return now >= datetime.combine(READ_DATES[look], dtime(0, 0), tzinfo=timezone.utc)",
     "return now > datetime.combine(READ_DATES[look], dtime(0, 0), tzinfo=timezone.utc)"),
    ("read date compared in the wrong look", "return now >= datetime.combine(READ_DATES[look], dtime(0, 0), tzinfo=timezone.utc)",
     "return now >= datetime.combine(READ_DATES[1], dtime(0, 0), tzinfo=timezone.utc)"),
    ("read date read at 01:00", "datetime.combine(READ_DATES[look], dtime(0, 0), tzinfo=timezone.utc)", "datetime.combine(READ_DATES[look], dtime(1, 0), tzinfo=timezone.utc)"),
    ("naive clock accepted", "    if now.tzinfo is None:\n        raise FwdError(\"the clock must return", "    if False:\n        raise FwdError(\"the clock must return"),
    ("clock gate removed", "    if not read_allowed(now, look):\n        raise TooEarly", "    if False:\n        raise TooEarly"),
    ("clock gate after the files are read", "    if not read_allowed(now, look):\n        raise TooEarly(f\"look {look} may be read on or after {READ_DATES[look]} 00:00 UTC; it is {iso_utc(now)}\")\n    gate_look(layout, look)\n    st = verify_before(layout, look)",
     "    gate_look(layout, look)\n    st = verify_before(layout, look)\n    if not read_allowed(now, look):\n        raise TooEarly(f\"look {look} may be read on or after {READ_DATES[look]} 00:00 UTC; it is {iso_utc(now)}\")"),
    ("axis days elapsed off by one", "(now.astimezone(timezone.utc).date() - FWD_START).days + 1)", "(now.astimezone(timezone.utc).date() - FWD_START).days)"),
    ("axis days elapsed negative", "return max(0, (now.astimezone", "return max(-5, (now.astimezone"),
    ("axis days elapsed local date", "now.astimezone(timezone.utc).date() - FWD_START", "now.date() - FWD_START"),
    ("trailing fetch 15 -> 14 days", "TRAIL_FETCH_DAYS = 15", "TRAIL_FETCH_DAYS = 14"),
    ("hl request window ends at 00:00", "day_start_iso(e, HOUR_S))}", "day_start_iso(e))}"),
    ("px request window starts 1 day late", 'day_start_iso(s - timedelta(days=2))', 'day_start_iso(s - timedelta(days=1))'),
    ("px request window ends early", '"px": (day_start_iso(s - timedelta(days=2)), day_start_iso(e)),', '"px": (day_start_iso(s - timedelta(days=2)), day_start_iso(e - timedelta(days=1))),'),
    # coverage
    ("coverage 3 % -> 4 %", "MISSING_MAX_PCT = 3", "MISSING_MAX_PCT = 4"),
    ("coverage 3 % -> 2 %", "MISSING_MAX_PCT = 3", "MISSING_MAX_PCT = 2"),
    ("coverage strict", "return missing * 100 <= MISSING_MAX_PCT * n", "return missing * 100 < MISSING_MAX_PCT * n"),
    ("coverage tolerates one more", "return missing * 100 <= MISSING_MAX_PCT * n", "return missing * 100 <= MISSING_MAX_PCT * n + 100"),
    ("coverage always true", "return missing * 100 <= MISSING_MAX_PCT * n", "return True"),
    ("coverage denominator off by one", "return missing * 100 <= MISSING_MAX_PCT * n", "return missing * 100 <= MISSING_MAX_PCT * (n + 1)"),
    ("coverage window excludes last day", '"bitstamp_price": sum(1 for d in range(s0, s1 + 1)', '"bitstamp_price": sum(1 for d in range(s0, s1)'),
    ("coverage window excludes first day", '"hyperliquid_price": sum(1 for d in range(s0, s1 + 1)', '"hyperliquid_price": sum(1 for d in range(s0 + 1, s1 + 1)'),
    ("bitstamp funding not counted", '"bitstamp_funding": sum(1 for d in range(s0, s1 + 1) if not (series[c]["bs_sum"].get(d) or (0, 0, False))[2]),',
     '"bitstamp_funding": 0,'),
    ("hyperliquid funding not counted", '"hyperliquid_funding": sum(1 for d in range(s0, s1 + 1) if not (series[c]["hl_sum"].get(d) or (0, 0, False))[2]),',
     '"hyperliquid_funding": 0,'),
    ("bitstamp price not counted", '"bitstamp_price": sum(1 for d in range(s0, s1 + 1) if d not in pxd[c]["bitstamp"]),', '"bitstamp_price": 0,'),
    ("hyperliquid price not counted", '"hyperliquid_price": sum(1 for d in range(s0, s1 + 1) if d not in pxd[c]["hyperliquid"]),', '"hyperliquid_price": 0,'),
    ("coverage tested on the first coin only", "        for kind, miss in m.items():\n            if not coverage_ok(miss, n):",
     "        for kind, miss in m.items():\n            if c == COINS[0] and not coverage_ok(miss, n):"),
    ("pooled count ignores the price leg", "leg = all(d - k in pxd[c][v] for v in VENUES for k in (0, 1))", "leg = True"),
    ("pooled count ignores funding", "gap = (series[c][\"bs_sum\"].get(d) or (0, 0, False))[2] and", "gap = True or (series[c][\"bs_sum\"].get(d) or (0, 0, False))[2] and"),
    ("scored days not required", 'if primary["portfolio"]["n_days"] != LOOK_DAYS[look]:', "if False:"),
    ("coverage failure still evaluates", "    if not coverage[\"ok\"]:\n        return build_summary(look, st, coverage, None, [], None, prior), [], []\n    s, e = window(look)",
     "    s, e = window(look)"),
    # look 1 futility
    ("futility net <= 0 -> < 0", "net2 <= FUTILITY_NET_MAX", "net2 < FUTILITY_NET_MAX"),
    ("futility net threshold 0 -> 0.001", "FUTILITY_NET_MAX = 0.0", "FUTILITY_NET_MAX = 0.001"),
    ("futility p5 < -> <=", "p5 < FUTILITY_P5_MIN", "p5 <= FUTILITY_P5_MIN"),
    ("futility p5 -5 % -> -6 %", "FUTILITY_P5_MIN = -0.05", "FUTILITY_P5_MIN = -0.06"),
    ("futility p5 -5 % -> -4 %", "FUTILITY_P5_MIN = -0.05", "FUTILITY_P5_MIN = -0.04"),
    ("futility ignores the bootstrap", "or bad(p5) or p5 < FUTILITY_P5_MIN", ""),
    ("futility ignores the net", "if bad(net2) or net2 <= FUTILITY_NET_MAX or bad(p5)", "if bad(p5)"),
    ("futility undefined net continues", "if bad(net2) or net2 <= FUTILITY_NET_MAX", "if net2 <= FUTILITY_NET_MAX"),
    ("futility uses the 95th percentile", 'futility_status(pc["2x"]["net_ann"], boot["lo"])', 'futility_status(pc["2x"]["net_ann"], boot["hi"])'),
    ("futility uses the 1x net", 'futility_status(pc["2x"]["net_ann"], boot["lo"])', 'futility_status(pc["1x"]["net_ann"], boot["lo"])'),
    ("futility uses the 3x net", 'futility_status(pc["2x"]["net_ann"], boot["lo"])', 'futility_status(pc["3x"]["net_ann"], boot["lo"])'),
    ("look 1 can say PASS", 'return futility_status(pc["2x"]["net_ann"], boot["lo"])', 'return "PASS" if pc["2x"]["net_ann"] > 0.1 else futility_status(pc["2x"]["net_ann"], boot["lo"])'),
    ("look 1 report carries the decision statistics", '"futility": {"rule":', '"decision": {"nw_t_2x": 0}, "futility": {"rule":'),
    # look 2 decision
    ("t >= 2.0 -> t > 2.0", "t2 >= T_MIN", "t2 > T_MIN"),
    ("decision on the 1x column", 'd2 = pc["2x"]\n    views', 'd2 = pc["1x"]\n    views'),
    ("decision on the 3x column", 'd2 = pc["2x"]\n    views', 'd2 = pc["3x"]\n    views'),
    ("two-leg capital not halved in the report", '"two_leg_capital_net_ann_2x": views.get("two_leg_capital_1x_margin"),', '"two_leg_capital_net_ann_2x": d2["net_ann"],'),
    ("bill not subtracted in the report", '(views.get("minus_bill") or {}).get("two_leg_capital_1x_margin")', 'views.get("two_leg_capital_1x_margin")'),
    ("bill 4.13 % -> 4.14 %", "BILL_ANN = 0.0413", "BILL_ANN = 0.0414"),
    ("NW lag 20 -> 19", "NW_LAG = 20", "NW_LAG = 19"),
    # bootstrap
    ("bootstrap block 30 -> 29", "BOOT_BLOCK = 30", "BOOT_BLOCK = 29"),
    ("bootstrap block 30 -> 10", "BOOT_BLOCK = 30", "BOOT_BLOCK = 10"),
    ("bootstrap reps 2000 -> 1000", "BOOT_REPS = 2000", "BOOT_REPS = 1000"),
    ("bootstrap seed 551 -> 550", "BOOT_SEED = 551", "BOOT_SEED = 550"),
    ("bootstrap interval 90 % -> 80 %", "BOOT_PCT = (5.0, 95.0)", "BOOT_PCT = (10.0, 90.0)"),
    ("bootstrap needs more than one block", "    if n < block:\n        return {\"n_days\": n, \"block_days\"", "    if n <= block:\n        return {\"n_days\": n, \"block_days\""),
    ("bootstrap start range off by one", "integers(0, n - block + 1,", "integers(0, n - block,"),
    ("bootstrap not cut to n", ".ravel()[:n]", ".ravel()[:n - 1]"),
    ("bootstrap block count rounds down", "nb = -(-n // block)", "nb = n // block"),
    ("bootstrap ignores the 30-day blocks", "(np.asarray(starts_row)[:, None] + np.arange(block)[None, :])", "(np.asarray(starts_row)[:, None] + np.arange(block)[None, :] // 2)"),
    ("bootstrap on the 3x series", 'return block_bootstrap([r["net_2x"] for r in daily])', 'return block_bootstrap([r["net_3x"] for r in daily])'),
    ("bootstrap on the 1x series", 'return block_bootstrap([r["net_2x"] for r in daily])', 'return block_bootstrap([r["net_1x"] for r in daily])'),
    # frozen inputs, integrity (L-01, L-02)
    ("symlinks accepted", "        if p.is_symlink():\n            raise FwdError(f\"{rel}: symlink refused\")", "        if False:\n            raise FwdError(f\"{rel}: symlink refused\")"),
    ("paths outside the repo accepted", "if not p.resolve().is_relative_to(real_root):", "if False:"),
    ("pin hash mismatch accepted", "        if got != want:\n            raise FwdError(f\"{rel}: sha256", "        if False:\n            raise FwdError(f\"{rel}: sha256"),
    ("inputs block may hold other files", "if set(block) != set(CODE_PINS):", "if False:"),
    ("inputs block may lack a pin", "if set(block) != set(CODE_PINS):", "if not set(CODE_PINS) <= set(block):"),
    ("unsafe path accepted", 'if rel.startswith("/") or ".." in parts or "\\\\" in rel or str(Path(rel)) != rel:', "if False:"),
    ("repeated path accepted", "        if rel in out:\n            raise FwdError", "        if False:\n            raise FwdError"),
    ("PREREG symlink accepted", "        if p.is_symlink():\n            raise FwdError(f\"{p.name}: symlink refused\")", "        if False:\n            raise FwdError(f\"{p.name}: symlink refused\")"),
    ("data directory symlink accepted", "    if d.is_symlink() or not d.is_dir():", "    if not d.is_dir():"),
    ("data directory outside the repo accepted", "    if not d.resolve().is_relative_to(real_root):", "    if False:"),
    ("manifest symlink accepted", "    if mp.is_symlink() or not mp.is_file():", "    if not mp.is_file():"),
    ("symlinked data directory accepted", "            if (Path(dirpath) / name).is_symlink():\n                raise FwdError(f\"{Path(dirpath) / name}: symlinked", "            if False:\n                raise FwdError(f\"{Path(dirpath) / name}: symlinked"),
    ("symlinked data file accepted", "            if p.is_symlink():\n                raise FwdError(f\"{p}: symlink refused\")", "            if False:\n                raise FwdError(f\"{p}: symlink refused\")"),
    ("unlisted data file accepted", "    if set(actual) != set(listed):", "    if not set(listed) <= set(actual):"),
    ("missing data file accepted", "    if set(actual) != set(listed):", "    if not set(actual) <= set(listed):"),
    ("data hash not compared", 'ent.get("sha256") != got or ', "False or "),
    ("data size not compared", ' or ent.get("bytes") != len(actual[rel])', ""),
    ("manifest hash not recorded", '"fwd_manifest_sha256": st.msha,\n                   "fetch_utc"', '"fwd_manifest_sha256": "",\n                   "fetch_utc"'),
    ("manifest hash of the wrong file", "return man, sha256_bytes(mbytes), actual", "return man, sha256_bytes(b'x'), actual"),
    ("fetch manifest schema not checked", '"schema": 1, "lane": LANE_NAME, "look": look,', '"lane": LANE_NAME, "look": look,'),
    ("fetch manifest look not checked", '"schema": 1, "lane": LANE_NAME, "look": look, "window_start"', '"schema": 1, "lane": LANE_NAME, "window_start"'),
    ("fetch manifest window not checked", '"window_start": s.isoformat(), "window_end": e.isoformat(),\n            "n_days": LOOK_DAYS[look]}', '"n_days": LOOK_DAYS[look]}'),
    ("fetch time before the read date accepted", "    if not read_allowed(fetched, look):\n        raise FwdError", "    if False:\n        raise FwdError"),
    ("fetch time exactly at the date refused", "    if not read_allowed(fetched, look):\n        raise FwdError", "    if fetched <= datetime.combine(READ_DATES[look], dtime(0, 0), tzinfo=timezone.utc):\n        raise FwdError"),
    ("price failures ignored", '    if px.get("failures"):', "    if False:"),
    ("HL failures ignored", '    if hl.get("failures"):', "    if False:"),
    ("recorder errors ignored", "if not isinstance(runs, list) or not runs or runs[-1].get(\"errors\"):", "if not isinstance(runs, list) or not runs:"),
    ("price window start not checked", 'str(px.get("start", "9")) <= need["px"][0] and ', ""),
    ("price window end not checked", ' and str(px.get("end_exclusive", "0")) >= need["px"][1]', ""),
    ("HL window start not checked", 'str(hl.get("start", "9")) <= need["hl"][0] and ', ""),
    ("HL window end not checked", ' and str(hl.get("end_exclusive", "0")) >= need["hl"][1]', ""),
    ("price file hash not in its manifest accepted", 'px_files.get(key, {}).get("sha256") != sha256_bytes(data[rel])', "False"),
    ("unexpected CSV accepted", "    if unexpected:\n        raise FwdError", "    if False:\n        raise FwdError"),
    ("second verification skipped", "    verify_after(layout, look, st)\n    log(", "    log("),
    ("second verification ignores the PREREG", "        if d2 != st.digest or p2 != st.pbytes:", "        if False:"),
    ("second verification ignores the code", "        if read_pinned(layout.root, st.block) != st.code:", "        if False:"),
    ("second verification ignores the fetch manifest", "        if msha2 != st.msha or data2 != st.data:", "        if False:"),
    ("changed inputs not mapped to FwdChanged", "    except (FwdError, prereg.PreregError) as e:\n        raise FwdChanged", "    except ZeroDivisionError as e:\n        raise FwdChanged"),
    ("engine not taken from the pinned bytes", "px = module_from_bytes(\"fwd_pinned_px_runner\", PX_REL, code[PX_REL])", "px = module_from_bytes(\"fwd_pinned_px_runner\", PX_REL, (ROOT / PX_REL).read_bytes())"),
    ("engine cache ignores the bytes", "key = tuple(sha256_bytes(code[r]) for r in ENGINE_PINS)", "key = 0"),
    # one run per look, receipts, writing
    ("existing results accepted", "    if layout.results(look).exists():\n        raise AlreadyRun(f\"{layout.results(look)} exists: each look runs once\")", "    if False:\n        raise AlreadyRun(f\"{layout.results(look)} exists: each look runs once\")"),
    ("gate removed", "    gate_look(layout, look)\n    st = verify_before", "    st = verify_before"),
    ("results written without temp dir", "        tmp.rename(res)", "        pass"),
    ("results exist check removed before the rename", "        if res.exists():\n            raise AlreadyRun(f\"{res} exists: each look runs once\")\n        tmp.rename(res)", "        tmp.rename(res)"),
    ("temp dir left on failure", "        shutil.rmtree(tmp, ignore_errors=True)\n        raise", "        raise"),
    ("receipt without data hashes", '"data_files": {r: sha256_bytes(b) for r, b in sorted(st.data.items())},', '"data_files": {},'),
    ("receipt without the output hashes", '"outputs": outputs,', '"outputs": {},'),
    ("receipt without the PREREG hash", '"prereg_sha256": st.digest, "fwd_manifest_sha256": st.msha,\n                   "fetch_utc"', '"prereg_sha256": "", "fwd_manifest_sha256": st.msha,\n                   "fetch_utc"'),
    ("receipt status differs from the summary", '"look": look, "status": summary["status"],', '"look": look, "status": "CONTINUE",'),
    ("receipt run time is not the clock", '"run_utc": iso_utc(now)', '"run_utc": iso_utc(utc_now())'),
    # data parsing and the clock of the prices
    ("price window start one day late", "first, last = g.day_num(s) - 1, g.day_num(e)", "first, last = g.day_num(s), g.day_num(e)"),
    ("HL file hash not in its manifest accepted", 'hl_files.get(f"{c}.csv", {}).get("sha256") != sha256_bytes(data[hl_path(c)])', "False"),
    ("Bitstamp file hash not in its manifest accepted", 'bs_files.get(f"funding/{c.lower()}usd-perp.csv", {}).get("sha256") != sha256_bytes(data[bs_path(c)])', "False"),
    ("recorder without runs accepted", "if not isinstance(runs, list) or not runs or runs[-1].get(\"errors\"):", "if runs and runs[-1].get(\"errors\"):"),
    ("look 1 status reads 3x", 'return futility_status(pc["2x"]["net_ann"], boot["lo"])', 'return futility_status(pc["3x"]["net_ann"], boot["lo"])'),
    ("scored window one day late", "    primary, daily, coin_rows = px_mod.evaluate_px(eng, series, pxd, COINS, s, e)", "    primary, daily, coin_rows = px_mod.evaluate_px(eng, series, pxd, COINS, s + timedelta(days=1), e + timedelta(days=1))"),
    ("scored window one day early", "    primary, daily, coin_rows = px_mod.evaluate_px(eng, series, pxd, COINS, s, e)", "    primary, daily, coin_rows = px_mod.evaluate_px(eng, series, pxd, COINS, s - timedelta(days=1), e)"),
    ("scored window ends a day early", "    primary, daily, coin_rows = px_mod.evaluate_px(eng, series, pxd, COINS, s, e)", "    primary, daily, coin_rows = px_mod.evaluate_px(eng, series, pxd, COINS, s, e - timedelta(days=1))"),
    ("hyperliquid time in seconds", '"time", "rate", 1000.0, hl_path(c))', '"time", "rate", 1.0, hl_path(c))'),
    ("hyperliquid needs 12 prints", "g.aggregate(t, v, g.HL_PRINTS_PER_DAY)", "g.aggregate(t, v, 12)"),
    ("bitstamp needs 2 prints", "g.aggregate(t, v, g.BS_PRINTS_PER_DAY)", "g.aggregate(t, v, 2)"),
    ("bitstamp funding read from the HL file", 'g.parse_series(data[bs_path(c)], "time_unix", "funding_rate", 1.0, bs_path(c))', 'g.parse_series(data[hl_path(c)], "time", "rate", 1000.0, bs_path(c))'),
    ("price venues swapped", "pxd[c][v_] = px_mod.axis_series(bars, first, last)", "pxd[c][VENUES[1 - VENUES.index(v_)]] = px_mod.axis_series(bars, first, last)"),
    ("coin set drops ASTER", 'COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"]', 'COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO"]'),
    ("coin set swaps DOGE for PEPE", '"XRP", "DOGE", "SUI"', '"XRP", "PEPE", "SUI"'),
    ("status days until read negative", 'max(0, (READ_DATES[k] - today).days)', '(READ_DATES[k] - today).days'),
    ("status due state inverted", 'else ("due" if read_allowed(now, k) else "not_due")', 'else ("not_due" if read_allowed(now, k) else "due")'),
    ("status opens data", "    now = (clock or utc_now)()\n    today", "    list(layout.data.glob('**/*'))\n    now = (clock or utc_now)()\n    today"),
    ("--now flag added", 'ap.add_argument("--selftest"', 'ap.add_argument("--now")\n    ap.add_argument("--selftest"'),
    ("--data flag added", 'ap.add_argument("--selftest"', 'ap.add_argument("--data")\n    ap.add_argument("--selftest"'),
    ("--out flag added", 'ap.add_argument("--selftest"', 'ap.add_argument("--out")\n    ap.add_argument("--selftest"'),
    # looks 2 and 3: the pass rule (t >= 2.0, removal of the ten best days), look 3, the look chain
    ("t minimum 2.0 -> 2.5", "T_MIN = 2.0", "T_MIN = 2.5"),
    ("t minimum 2.0 -> 1.99", "T_MIN = 2.0", "T_MIN = 1.99"),
    ("t minimum 2.0 -> 1.5", "T_MIN = 2.0", "T_MIN = 1.5"),
    ("t minimum 2.0 -> 3.0", "T_MIN = 2.0", "T_MIN = 3.0"),
    ("undefined t passes", "t2 is not None and math.isfinite(t2) and t2 >= T_MIN", "(t2 is None or t2 >= T_MIN)"),
    ("2x net not required to be > 0", "    ok = (_pos(net2) and", "    ok = (net2 is not None and"),
    ("first half not required", "_pos(half1_2x) and _pos(half2_2x)", "_pos(half2_2x)"),
    ("second half not required", "_pos(half1_2x) and _pos(half2_2x)", "_pos(half1_2x)"),
    ("positive means >= 0", "    return v is not None and math.isfinite(v) and v > 0", "    return v is not None and math.isfinite(v) and v >= 0"),
    ("removal of the best days not required", "\n          and _pos(ex_best2x))", ")"),
    ("undefined removal passes", "and _pos(ex_best2x))", "and (ex_best2x is None or ex_best2x > 0))"),
    ("removal >= 0", "and _pos(ex_best2x))", "and ex_best2x is not None and ex_best2x >= 0)"),
    ("removal of 9 best days", "BEST_DROP = 10", "BEST_DROP = 9"),
    ("removal of 11 best days", "BEST_DROP = 10", "BEST_DROP = 11"),
    ("removal drops the worst days", "np.sort(v)[:-k].mean() * ANN_DAYS", "np.sort(v)[k:].mean() * ANN_DAYS"),
    ("removal defined with exactly 10 days", "    if len(v) <= k:\n        return None", "    if len(v) < k:\n        return None"),
    ("removal defined with 11 days only from 12", "    if len(v) <= k:\n        return None", "    if len(v) <= k + 1:\n        return None"),
    ("removal averages over all days", "np.sort(v)[:-k].mean() * ANN_DAYS", "np.sort(v)[:-k].sum() / len(v) * ANN_DAYS"),
    ("removal not annualised", "np.sort(v)[:-k].mean() * ANN_DAYS", "np.sort(v)[:-k].mean() * 252"),
    ("removal counts non-finite days", "    v = np.asarray(x, dtype=float)\n    v = v[np.isfinite(v)]\n    if len(v) <= k:", "    v = np.asarray(x, dtype=float)\n    if len(v) <= k:"),
    ("removal on the 1x column", 'ex["2x"])\n    return decision', 'ex["1x"])\n    return decision'),
    ("removal on the 3x column", 'ex["2x"])\n    return decision', 'ex["3x"])\n    return decision'),
    ("removal columns swapped in the report", 'for m in ("1x", "2x", "3x")}\n    decision = {', 'for m in ("2x", "2x", "2x")}\n    decision = {'),
    ("removal of the best days of the 1x series reported as 2x", '"net_ann_2x_without_best10_days": ex["2x"]', '"net_ann_2x_without_best10_days": ex["1x"]'),
    ("halves swapped in the decision", 'd2["halves"]["first_ann"], d2["halves"]["second_ann"],\n                                           ex["2x"])',
     'd2["halves"]["first_ann"], d2["halves"]["first_ann"],\n                                           ex["2x"])'),
    ("t of the 1x column in the decision", 'decision_outcome(look, d2["net_ann"], d2["nw_t"],', 'decision_outcome(look, d2["net_ann"], pc["1x"]["nw_t"],'),
    ("net of the 1x column in the decision", 'decision_outcome(look, d2["net_ann"], d2["nw_t"],', 'decision_outcome(look, pc["1x"]["net_ann"], d2["nw_t"],'),
    ("decision block ignores the look", '"Otherwise CONTINUE (look 3 may run)" if look == 2', '"Otherwise CONTINUE (look 3 may run)" if look == 9'),
    ("a look-2 non-pass is always NULL", 'return "CONTINUE" if look == 2 and _pos(net2) else "NULL"', 'return "NULL"'),
    ("a look-3 non-pass continues", 'return "CONTINUE" if look == 2 and _pos(net2) else "NULL"', 'return "CONTINUE" if look in (2, 3) and _pos(net2) else "NULL"'),
    ("a look-2 futility continues", 'return "CONTINUE" if look == 2 and _pos(net2) else "NULL"', 'return "CONTINUE" if look == 2 else "NULL"'),
    ("a look-2 non-pass is INCONCLUSIVE", 'return "CONTINUE" if look == 2 and _pos(net2) else "NULL"', 'return "INCONCLUSIVE" if look == 2 and _pos(net2) else "NULL"'),
    ("look 3 has 364 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 90, 2: 180, 3: 364}"),
    ("look 3 has 366 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 90, 2: 180, 3: 366}"),
    ("look 3 read date a day early", "3: date(2027, 12, 7)}", "3: date(2027, 12, 6)}"),
    ("look 3 read date a day late", "3: date(2027, 12, 7)}", "3: date(2027, 12, 8)}"),
    ("look 3 read date in 2026", "3: date(2027, 12, 7)}", "3: date(2026, 12, 7)}"),
    ("look 3 gated on look 1", "PRIOR_LOOK = {2: 1, 3: 2}", "PRIOR_LOOK = {2: 1, 3: 1}"),
    ("look 3 has no gate", "PRIOR_LOOK = {2: 1, 3: 2}", "PRIOR_LOOK = {2: 1}"),
    ("look 2 has no gate", "PRIOR_LOOK = {2: 1, 3: 2}", "PRIOR_LOOK = {3: 2}"),
    ("look 2 runs without look 1", "    if prior is None:\n        raise AlreadyRun(f\"look {prev} has not run", "    if prior is None and look != 2:\n        raise AlreadyRun(f\"look {prev} has not run"),
    ("look 3 runs without look 2", "    if prior is None:\n        raise AlreadyRun(f\"look {prev} has not run", "    if prior is None and look != 3:\n        raise AlreadyRun(f\"look {prev} has not run"),
    ("a stopped lane does not stop the next look", "    if prior.get(\"status\") not in CONTINUING:\n        raise AlreadyRun", "    if False:\n        raise AlreadyRun"),
    ("a PASS does not stop the lane", 'CONTINUING = ("CONTINUE", "INCONCLUSIVE")', 'CONTINUING = ("CONTINUE", "INCONCLUSIVE", "PASS")'),
    ("a NULL does not stop the lane", 'CONTINUING = ("CONTINUE", "INCONCLUSIVE")', 'CONTINUING = ("CONTINUE", "INCONCLUSIVE", "NULL")'),
    ("a futility NULL does not stop the lane", 'CONTINUING = ("CONTINUE", "INCONCLUSIVE")', 'CONTINUING = ("CONTINUE", "INCONCLUSIVE", "FUTILITY_NULL")'),
    ("an INCONCLUSIVE look stops the lane", 'CONTINUING = ("CONTINUE", "INCONCLUSIVE")', 'CONTINUING = ("CONTINUE",)'),
    ("a CONTINUE stops the lane", 'CONTINUING = ("CONTINUE", "INCONCLUSIVE")', 'CONTINUING = ("INCONCLUSIVE",)'),
    ("the summary reads the look-1 receipt", "read_receipt(layout, PRIOR_LOOK[look]) if look in PRIOR_LOOK else None", "read_receipt(layout, 1) if look in PRIOR_LOOK else None"),
    ("look 3 writes no daily file", "        if look in DECISION_LOOKS and summary[\"status\"] != \"INCONCLUSIVE\":", "        if look == 2 and summary[\"status\"] != \"INCONCLUSIVE\":"),
    ("look 2 writes no daily file", "        if look in DECISION_LOOKS and summary[\"status\"] != \"INCONCLUSIVE\":", "        if look == 3 and summary[\"status\"] != \"INCONCLUSIVE\":"),
    ("look 1 writes the daily file", "        if look in DECISION_LOOKS and summary[\"status\"] != \"INCONCLUSIVE\":", "        if summary[\"status\"] != \"INCONCLUSIVE\":"),
    ("an INCONCLUSIVE look writes the daily file", "        if look in DECISION_LOOKS and summary[\"status\"] != \"INCONCLUSIVE\":", "        if look in DECISION_LOOKS:"),
    ("look 3 is futility-only like look 1", "DECISION_LOOKS = (2, 3)", "DECISION_LOOKS = (2,)"),
    ("look 1 can pass", "DECISION_LOOKS = (2, 3)", "DECISION_LOOKS = (1, 2, 3)"),
    ("the fourth look exists", "choices=sorted(LOOK_DAYS), help", "choices=[1, 2, 3, 4], help"),
    ("status reports the wrong next look", "        if nxt is None and not rc and not stopped:", "        if not rc and not stopped:"),
    ("status ignores a stop", "        if nxt is None and not rc and not stopped:", "        if nxt is None and not rc:"),
    ("status hides the stop reason", "        if stopped and not rc:\n            state = ", "        if False:\n            state = "),
    ("status detects only a look-1 stop", "        if rc and not stopped and rc.get(\"status\") not in CONTINUING:", "        if rc and not stopped and rc.get(\"status\") == \"FUTILITY_NULL\":"),
    ("look 3 coverage window is look 2's", "    s, e = window(look)\n    s0, s1 = g.day_num(s), g.day_num(e)", "    s, e = window(min(look, 2))\n    s0, s1 = g.day_num(s), g.day_num(e)"),
    ("look 3 request window is look 2's", "    s, e = window(look)\n    return {\"px\"", "    s, e = window(min(look, 2))\n    return {\"px\""),
    ("look 3 manifest window is look 2's", "    s, e = window(look)\n    want = {\"schema\"", "    s, e = window(min(look, 2))\n    want = {\"schema\""),
]


class SelftestTests(unittest.TestCase):
    def test_selftest_passes_and_leaves_repository_alone(self):
        watched = [ROOT / p for p in ("data/bitstamp_px", "data/bitstamp_gap", "data/bitstamp_perps", "data/bitstamp_px_fwd",
                                      "experiments/bitstamp_px_fwd/results_look1", "experiments/bitstamp_px_fwd/results_look2",
                                      "experiments/bitstamp_px_fwd/results_look3")]
        before = [rf._dir_snapshot(p) for p in watched]
        with quiet(), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(rf.main(["--selftest"]), 0)
        self.assertEqual([rf._dir_snapshot(p) for p in watched], before)

    def test_every_mutant_is_killed_by_the_selftest(self):
        src = RUNNER.read_text()
        jobs, names, not_found, same = [], set(), [], []
        for name, old, new in MUTANTS:
            self.assertNotIn(name, names, f"duplicate mutant name {name!r}")
            names.add(name)
            if old not in src:
                not_found.append(name)
            elif old == new:
                same.append(name)
            else:
                jobs.append((name, src.replace(old, new, 1)))
        self.assertEqual(not_found, [], "mutation targets not found in the runner")
        self.assertEqual(same, [], "mutants identical to the original")
        ctx = multiprocessing.get_context("fork")
        with concurrent.futures.ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 2), mp_context=ctx) as ex:
            results = list(ex.map(survives, jobs))
        survivors = [n for n, alive in results if alive]
        self.assertEqual(survivors, [], f"mutants that the selftest does not catch: {survivors}")
        self.assertGreaterEqual(len(MUTANTS), 150)


class RuleTests(unittest.TestCase):
    def test_looks_and_read_dates(self):
        self.assertEqual(rf.window(1), (date(2026, 12, 7), date(2027, 3, 6)))
        self.assertEqual(rf.window(2), (date(2026, 12, 7), date(2027, 6, 4)))
        self.assertEqual(rf.window(3), (date(2026, 12, 7), date(2027, 12, 6)))
        self.assertEqual({k: (e - s).days + 1 for k, (s, e) in ((k, rf.window(k)) for k in (1, 2, 3))}, {1: 90, 2: 180, 3: 365})
        self.assertEqual(rf.READ_DATES, {1: date(2027, 3, 7), 2: date(2027, 6, 5), 3: date(2027, 12, 7)})
        for k in (1, 2, 3):                                   # the read date is the day after the last scored axis day, at every look
            self.assertEqual(rf.READ_DATES[k] - rf.window(k)[1], timedelta(days=1))
        for look, d in ((1, date(2027, 3, 7)), (2, date(2027, 6, 5)), (3, date(2027, 12, 7))):
            self.assertFalse(rf.read_allowed(datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc) - timedelta(seconds=1), look))
            self.assertTrue(rf.read_allowed(datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc), look))
        with self.assertRaises(rf.FwdError):
            rf.read_allowed(datetime(2027, 3, 7), 1)

    def test_coverage_boundary_is_three_percent_in_integers(self):
        for miss, n, want in ((2, 90, True), (3, 90, False), (5, 180, True), (6, 180, False), (10, 365, True), (11, 365, False),
                              (3, 100, True), (4, 100, False)):
            self.assertIs(rf.coverage_ok(miss, n), want, (miss, n))

    def test_futility_matrix(self):
        self.assertEqual(rf.futility_status(0.05, -0.05), "CONTINUE")
        for net, p5 in ((0.0, 0.1), (-0.01, 0.1), (0.05, -0.0501), (None, 0.1), (0.05, None), (math.nan, 0.1), (0.05, math.nan)):
            self.assertEqual(rf.futility_status(net, p5), "FUTILITY_NULL", (net, p5))

    def test_pass_matrix_has_one_failing_condition_per_row(self):
        base = dict(net2=0.05, t2=2.0, h1=0.01, h2=0.01, ex=1e-9)
        self.assertEqual(rf.decide_pass(*base.values()), "PASS")
        for key, bad in (("net2", 0.0), ("t2", 1.99), ("t2", 1.9999999), ("h1", 0.0), ("h2", -0.1), ("ex", 0.0), ("ex", -1e-9), ("t2", None), ("ex", None),
                         ("t2", math.nan), ("ex", math.nan), ("net2", None)):
            row = dict(base)
            row[key] = bad
            with self.subTest(key=key, bad=bad):
                self.assertEqual(rf.decide_pass(*row.values()), "NULL")
        self.assertEqual(rf.decide_pass(0.05, 2.0000001, 0.01, 0.01, 1e-9), "PASS")
        self.assertEqual(rf.T_MIN, 2.0)

    def test_outcomes_by_look(self):
        pas = (0.05, 2.0, 0.01, 0.01, 0.01)
        for look in (2, 3):
            self.assertEqual(rf.decision_outcome(look, *pas), "PASS")
            for net in (0.0, -0.01, None, math.nan):                                  # futility: NULL at both looks
                self.assertEqual(rf.decision_outcome(look, net, *pas[1:]), "NULL", (look, net))
        for i, bad in ((1, 1.99), (2, -0.01), (3, 0.0), (4, 0.0), (4, None)):         # a non-pass with 2x net > 0
            row = list(pas)
            row[i] = bad
            self.assertEqual(rf.decision_outcome(2, *row), "CONTINUE", (i, bad))
            self.assertEqual(rf.decision_outcome(3, *row), "NULL", (i, bad))

    def test_net_after_removing_the_best_ten_days(self):
        x = rf.net_ex_best
        self.assertIsNone(x([1.0] * 10))
        self.assertIsNone(x([1.0] * 10 + [math.nan] * 3))
        self.assertAlmostEqual(x([5.0] * 10 + [1.0]), 365.0)                          # exactly 11 days leave one
        self.assertAlmostEqual(x([5.0] * 10 + [-1.0]), -365.0)
        self.assertEqual(x([5.0] * 10 + [0.0]), 0.0)
        self.assertAlmostEqual(x(list(range(1, 21))), 5.5 * 365)                       # removes 11..20, averages 1..10
        rr = np.random.default_rng(11).normal(1e-3, 1e-2, 180)
        self.assertAlmostEqual(x(rr), np.sort(rr)[:170].mean() * 365)
        self.assertEqual(x(rr) > 0, bool(rr.sum() > np.sort(rr)[-10:].sum()))         # positive exactly when the total beats the best ten days
        self.assertEqual(rf.BEST_DROP, 10)

    def test_the_old_top_10_share_bar_is_gone_and_the_share_is_descriptive(self):
        self.assertFalse(hasattr(rf, "TOP_MAX"))
        col = {"net_ann": 0.1, "nw_t": 3.0, "halves": {"first_ann": 0.1, "second_ann": 0.1}, "top10_day_share": 2.5, "views": {}}
        daily = [{"net_1x": 1e-3, "net_2x": 1e-3, "net_3x": 1e-3}] * 30
        dec = rf.decision_block(2, {"1x": col, "2x": col, "3x": col}, daily)
        self.assertEqual((dec["outcome"], dec["top10_day_share_2x"]), ("PASS", 2.5))

    def test_look_chain(self):
        self.assertEqual(rf.PRIOR_LOOK, {2: 1, 3: 2})
        self.assertEqual(rf.CONTINUING, ("CONTINUE", "INCONCLUSIVE"))
        self.assertEqual(rf.DECISION_LOOKS, (2, 3))
        with tempfile.TemporaryDirectory(prefix="bitstamp_px_fwd_gate_") as t:
            lay = rf.Layout(Path(t))
            lay.lane.mkdir(parents=True)

            def receipt(look, status):
                d = lay.results(look)
                d.mkdir(parents=True, exist_ok=True)
                (d / "receipt.json").write_text(json.dumps({"status": status}))

            with self.assertRaises(rf.AlreadyRun):
                rf.gate_look(lay, 2)
            with self.assertRaises(rf.AlreadyRun):
                rf.gate_look(lay, 3)
            self.assertIsNone(rf.gate_look(lay, 1))
            receipt(1, "CONTINUE")
            self.assertEqual(rf.gate_look(lay, 2), {"status": "CONTINUE"})
            with self.assertRaises(rf.AlreadyRun):
                rf.gate_look(lay, 3)                                            # look 2 has not run
            for status, allowed in (("CONTINUE", True), ("INCONCLUSIVE", True), ("NULL", False), ("PASS", False), ("FUTILITY_NULL", False)):
                receipt(2, status)
                if allowed:
                    self.assertEqual(rf.gate_look(lay, 3), {"status": status})
                else:
                    with self.assertRaises(rf.AlreadyRun):
                        rf.gate_look(lay, 3)

    def test_alpha_shared_by_looks_2_and_3(self):
        """The arithmetic stated in the PREREG: nested one-sided t >= 2.0 at 180 and 365 scored days."""
        rho = math.sqrt(180 / 365)
        a = 1 - norm_cdf(2.0)
        union = 1 - bvn_cdf_below(2.0, 2.0, rho)
        self.assertAlmostEqual(rho, 0.702, places=3)
        self.assertAlmostEqual(a, 0.02275, places=5)
        self.assertLessEqual(union, 2 * a)                                              # the union bound holds whatever the correlation
        self.assertLess(2 * a, 0.05)
        self.assertGreater(union, a)
        self.assertAlmostEqual(union, 0.0381, places=4)
        self.assertAlmostEqual(2 * a - union, 0.0074, places=4)                        # the overlap the correlation removes
        self.assertAlmostEqual(1 - (1 - a) ** 2, 0.0450, places=4)                     # independent looks would give this

    def test_bootstrap_matches_an_independent_loop_at_all_looks(self):
        for n in (90, 180, 365):
            x = np.cumsum(np.random.default_rng(n).normal(0, 1e-3, n)) * 0.01 + 1e-4
            out = rf.block_bootstrap(x)
            starts = np.random.default_rng(551).integers(0, n - 30 + 1, size=(2000, -(-n // 30)))
            means = [np.concatenate([x[s:s + 30] for s in row])[:n].mean() * 365 for row in starts]
            lo, hi = np.percentile(means, [5, 95])
            self.assertAlmostEqual(out["lo"], lo, places=9)
            self.assertAlmostEqual(out["hi"], hi, places=9)
            self.assertEqual((out["seed"], out["block_days"], out["reps"]), (551, 30, 2000))

    def test_the_rule_is_r550s_rule(self):
        self.assertEqual((G.TRAIL_DAYS, G.MIN_OBS, G.THRESH_ANN, G.COST_BS_BP, G.COST_HL_BP, G.COST_MULTS, G.SLOTS),
                         (14, 10, 0.05, 2.0, 4.5, (1, 2, 3), 10))
        self.assertEqual(PX.MISMATCH_TOL, 0.02)
        self.assertEqual(list(PX.COINS), rf.COINS)
        self.assertEqual(PX.NW_LAG, rf.NW_LAG)

    def test_status_is_read_only_and_reports_days_coins_and_next_look(self):
        lay = rf.Layout(ROOT)
        before = [rf._dir_snapshot(ROOT / p) for p in ("data", "experiments/bitstamp_px_fwd")]
        st = rf.status_report(lay, lambda: utc(2026, 12, 9, 12))
        self.assertEqual((st["axis_days_elapsed"], st["n_coins"], st["coins"]), (3, 13, rf.COINS))
        self.assertEqual(st["next_look"], {"look": 1, "read_date": "2027-03-07", "state": "not_due"})
        self.assertEqual([k["days_until_read"] for k in st["looks"]], [88, 178, 363])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(rf.main(["--status"]), 0)
        self.assertEqual(json.loads(buf.getvalue())["lane"], "bitstamp_px_fwd")
        self.assertEqual([rf._dir_snapshot(ROOT / p) for p in ("data", "experiments/bitstamp_px_fwd")], before)

    def test_cli_has_no_data_out_or_clock_override(self):
        for flag in ("--data", "--out", "--now", "--clock", "--start", "--end"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                rf._parse_args([flag, "x"])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(rf.main([]), 2)

    def test_run_before_the_date_refuses_without_reading_anything(self):
        with tempfile.TemporaryDirectory(prefix="bitstamp_px_fwd_early_") as t:
            lay = rf.Layout(Path(t))                  # empty: no PREREG, no data; the clock gate must fire first
            for look, now in ((1, utc(2027, 3, 6, 23, 59, 59)), (2, utc(2027, 6, 4, 23, 59, 59)), (3, utc(2027, 12, 6, 23, 59, 59))):
                with self.assertRaises(rf.TooEarly):
                    rf.run_pipeline(lay, look, clock=lambda now=now: now)
            self.assertEqual(list(Path(t).rglob("*")), [])


class Fakes:
    """Stub fetchers: they write what the pinned fetchers write, from one synthetic data set."""

    def __init__(self, files, meta, look, now):
        self.files, self.meta, self.look, self.now = files, meta, look, rf.iso_utc(now)
        self.calls = []
        self.subs = rf._sub_manifests(look, files, meta, fetch_utc=self.now)
        self.fail = None

    def _write(self, key, argv, prefix, sub_name):
        self.calls.append((key, list(argv)))
        if self.fail == key:
            return 1
        out = Path(argv[argv.index("--out") + 1])
        for rel, data in self.files.items():
            if rel.startswith(prefix + "/"):
                p = out / rel[len(prefix) + 1:]
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
        (out / "manifest.json").write_bytes(self.subs[f"{prefix}/manifest.json"])
        return 0

    def px_main(self, argv):
        return self._write("px", argv, rf.PX_SUB, "px")

    def hl_main(self, argv):
        return self._write("hl", argv, rf.HL_SUB, "hl")

    def rec_main(self, argv):
        out = Path(argv[argv.index("--out") + 1])
        self.seeds_in_place = all((out / "funding" / f"{c.lower()}usd-perp.csv").is_file() for c in rf.COINS)
        code = self._write("rec", argv, rf.BS_SUB, "rec")
        if code == 0:
            (Path(argv[argv.index("--out") + 1]) / ".lock").write_bytes(b"")
        return code


def wrapper_probe(m, tmp):
    """Decision checks of a fetch-wrapper module `m` (the real one, or a mutant that must fail them)."""
    tmp = Path(tmp)
    for look, d in ((1, (2027, 3, 7)), (2, (2027, 6, 5)), (3, (2027, 12, 7))):
        assert not m.read_allowed(utc(*d) - timedelta(seconds=1), look) and m.read_allowed(utc(*d), look), "read date"
    assert m.window(1) == (date(2026, 12, 7), date(2027, 3, 6)) and m.window(2) == (date(2026, 12, 7), date(2027, 6, 4)), "window"
    assert m.window(3) == (date(2026, 12, 7), date(2027, 12, 6)), "window, look 3"
    a1 = m.fetch_args(1, "/s")
    assert a1["px"] == ["--start", "2026-12-05T00:00:00Z", "--end", "2027-03-06T00:00:00Z", "--out", "/s/px"], "price args"
    assert a1["hl"] == ["--start", "2026-11-22T00:00:00Z", "--end", "2027-03-06T01:00:00Z", "--out", "/s/hl_funding"], "HL args"
    a2 = m.fetch_args(2, "/s")
    assert a2["px"][3] == "2027-06-04T00:00:00Z" and a2["hl"][3] == "2027-06-04T01:00:00Z", "look 2 args"
    a3 = m.fetch_args(3, "/s")
    assert a3["px"] == ["--start", "2026-12-05T00:00:00Z", "--end", "2027-12-06T00:00:00Z", "--out", "/s/px"], "look 3 price args"
    assert a3["hl"] == ["--start", "2026-11-22T00:00:00Z", "--end", "2027-12-06T01:00:00Z", "--out", "/s/hl_funding"], "look 3 HL args"
    assert a2["rec"] == ["--out", "/s/bs_perps", "--only", ",".join(f"{c.lower()}usd-perp" for c in rf.COINS), "--max-requests", "600"], "rec args"
    assert m.LOOK_DAYS == {1: 90, 2: 180, 3: 365} and m.COINS == rf.COINS and m.SEED_DIR == "data/bitstamp_perps/funding", "constants"
    lay = rf._make_repo(tmp / "probe")
    for c in rf.COINS:
        rf._put(lay.root / m.SEED_DIR, f"{c.lower()}usd-perp.csv", "contract,time_unix,time_utc,funding_rate\n")
    files, meta = rf._gen(PX, G, 1)
    now = utc(2027, 3, 7, 5)
    early = Fakes(files, meta, 1, now)
    with contextlib.redirect_stderr(io.StringIO()):
        assert m.fetch_look(lay.root, 3, utc(2027, 12, 6, 23, 59, 59), tools=early) == 2 and early.calls == [], "look 3 too early"
    with contextlib.redirect_stderr(io.StringIO()):
        assert m.fetch_look(lay.root, 1, utc(2027, 3, 6, 23, 59, 59), tools=early) == 2 and early.calls == [], "too early"
    fk = Fakes(files, meta, 1, now)
    with quiet():
        assert m.fetch_look(lay.root, 1, now, tools=fk) == 0, "fetch"
    assert fk.seeds_in_place and [k for k, _ in fk.calls] == ["px", "hl", "rec"], "seeds / order"
    assert lay.look_dir(1).is_dir() and not lay.look_dir(1).with_name("look1.partial").exists(), "rename"
    with contextlib.redirect_stderr(io.StringIO()):
        assert m.fetch_look(lay.root, 1, now, tools=fk) == 2, "second fetch of the same look"
    lay2 = rf._make_repo(tmp / "probe2")
    for c in rf.COINS:
        rf._put(lay2.root / m.SEED_DIR, f"{c.lower()}usd-perp.csv", "contract,time_unix,time_utc,funding_rate\n")
    (lay2.data / "look1.partial").mkdir(parents=True)
    with contextlib.redirect_stderr(io.StringIO()):
        assert m.fetch_look(lay2.root, 1, now, tools=Fakes(files, meta, 1, now)) == 2, "partial directory"
    (lay2.data / "look1.partial").rmdir()
    bad = Fakes(files, meta, 1, now)
    bad.fail = "hl"
    with quiet(), contextlib.redirect_stderr(io.StringIO()):
        assert m.fetch_look(lay2.root, 1, now, tools=bad) == 1 and not lay2.look_dir(1).exists(), "failed fetcher"
    lay3 = rf._make_repo(tmp / "probe3")
    for c in rf.COINS:
        rf._put(lay3.root / m.SEED_DIR, f"{c.lower()}usd-perp.csv", "contract,time_unix,time_utc,funding_rate\n")
    for kw in ({"start": "2026-12-06"}, {"end": "2027-03-05"}):
        with contextlib.redirect_stderr(io.StringIO()):
            assert m.fetch_look(lay3.root, 1, now, tools=Fakes(files, meta, 1, now), **kw) == 2, "window arguments"


WRAPPER_MUTANTS = [
    ("read date inclusive -> exclusive", "return now >= datetime.combine(READ_DATES[look]", "return now > datetime.combine(READ_DATES[look]"),
    ("look 1 read date a day early", "READ_DATES = {1: date(2027, 3, 7)", "READ_DATES = {1: date(2027, 3, 6)"),
    ("look 2 read date a day late", "2: date(2027, 6, 5),", "2: date(2027, 6, 6),"),
    ("look 3 read date a day early", "3: date(2027, 12, 7)}", "3: date(2027, 12, 6)}"),
    ("look 3 read date a day late", "3: date(2027, 12, 7)}", "3: date(2027, 12, 8)}"),
    ("look 3 has 364 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 90, 2: 180, 3: 364}"),
    ("look 3 has 366 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 90, 2: 180, 3: 366}"),
    ("trailing fetch 15 -> 14 days", "TRAIL_FETCH_DAYS = 15", "TRAIL_FETCH_DAYS = 14"),
    ("price start 2 days -> 1", '"--start", day_start_iso(s - timedelta(days=2))', '"--start", day_start_iso(s - timedelta(days=1))'),
    ("price end one day late", '"--end", day_start_iso(e), "--out", str(Path(staging) / PX_SUB)', '"--end", day_start_iso(e + timedelta(days=1)), "--out", str(Path(staging) / PX_SUB)'),
    ("HL end at 00:00", "day_start_iso(e, HOUR_S),", "day_start_iso(e),"),
    ("request budget 600 -> 400", "MAX_REQUESTS = 600", "MAX_REQUESTS = 400"),
    ("look 1 has 89 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 89, 2: 180, 3: 365}"),
    ("look 2 has 181 days", "LOOK_DAYS = {1: 90, 2: 180, 3: 365}", "LOOK_DAYS = {1: 90, 2: 181, 3: 365}"),
    ("window end off by one", "FWD_START + timedelta(days=LOOK_DAYS[look] - 1)", "FWD_START + timedelta(days=LOOK_DAYS[look])"),
    ("window start moved", "FWD_START = date(2026, 12, 7)", "FWD_START = date(2026, 12, 8)"),
    ("clock gate removed", "        if not read_allowed(now, look):\n            raise FetchRefused", "        if False:\n            raise FetchRefused"),
    ("existing partial accepted", "if dest.exists() or staging.exists():", "if dest.exists():"),
    ("existing look accepted", "if dest.exists() or staging.exists():", "if staging.exists():"),
    ("fetcher failure ignored", "        if code != 0:", "        if False:"),
    ("seeds not copied", '(staging / BS_SUB / "funding" / name).write_bytes(data)', "pass"),
    ("no rename on success", "    staging.rename(dest)", "    pass"),
    ("start argument not checked", "(start is not None and start != s.isoformat()) or ", ""),
    ("end argument not checked", " or (end is not None and end != e.isoformat())", ""),
    ("seed directory is the new one", 'SEED_DIR = "data/bitstamp_perps/funding"', 'SEED_DIR = "data/bitstamp_px/funding"'),
    ("recorder asked for 12 coins", '"--only", ",".join(contract(c) for c in COINS)', '"--only", ",".join(contract(c) for c in COINS[:-1])'),
]


class WrapperTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="bitstamp_px_fwd_fetch_")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def repo(self, name="repo"):
        lay = rf._make_repo(self.tmp / name)
        seed = lay.root / ff.SEED_DIR
        for c in rf.COINS:
            rf._put(seed, f"{ff.contract(c)}.csv", f"contract,time_unix,time_utc,funding_rate\n{ff.contract(c)},1,x,0\n")
        return lay

    def fake(self, look=1, hours=5, **kw):
        files, meta = rf._gen(PX, G, look, **kw)
        return Fakes(files, meta, look, rf.datetime.combine(rf.READ_DATES[look], rf.dtime(0, 0), tzinfo=timezone.utc) + timedelta(hours=hours))

    def now(self, look=1, hours=5):
        return datetime.combine(rf.READ_DATES[look], datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=hours)

    def test_arguments_and_end_to_end_with_the_runner(self):
        lay = self.repo()
        seeds_before = rf._dir_snapshot(lay.root / ff.SEED_DIR)
        fk = self.fake()
        with quiet():
            code = ff.fetch_look(lay.root, 1, self.now(), tools=fk)
        self.assertEqual(code, 0)
        dest = lay.look_dir(1)
        self.assertTrue(dest.is_dir() and not dest.with_name("look1.partial").exists())
        args = dict(fk.calls)
        st = str(dest.with_name("look1.partial"))
        self.assertEqual(args["px"], ["--start", "2026-12-05T00:00:00Z", "--end", "2027-03-06T00:00:00Z", "--out", f"{st}/px"])
        self.assertEqual(args["hl"], ["--start", "2026-11-22T00:00:00Z", "--end", "2027-03-06T01:00:00Z", "--out", f"{st}/hl_funding"])
        self.assertEqual(args["rec"][:2], ["--out", f"{st}/bs_perps"])
        self.assertEqual(args["rec"][2:], ["--only", ",".join(f"{c.lower()}usd-perp" for c in rf.COINS), "--max-requests", "600"])
        self.assertEqual([k for k, _ in fk.calls], ["px", "hl", "rec"])
        man = json.loads((dest / "fwd_manifest.json").read_text())
        self.assertEqual((man["look"], man["window_start"], man["window_end"], man["n_days"], man["fetch_utc"]),
                         (1, "2026-12-07", "2027-03-06", 90, "2027-03-07T05:00:00Z"))
        self.assertEqual(set(man["seed_sha256"]), {f"{ff.contract(c)}.csv" for c in rf.COINS})
        self.assertEqual(rf._dir_snapshot(lay.root / ff.SEED_DIR), seeds_before)             # the pinned originals are untouched
        self.assertIn("bs_perps/.lock", man["files"])
        with quiet():
            summary = rf.run_pipeline(lay, 1, clock=lambda: self.now(1, 6))
        self.assertEqual(summary["status"], "CONTINUE")
        rc = json.loads((lay.results(1) / "receipt.json").read_text())
        self.assertEqual(rc["fwd_manifest_sha256"], rf.sha256_file(dest / "fwd_manifest.json"))

    def test_look_2_arguments(self):
        lay = self.repo()
        fk = self.fake(2)
        with quiet():
            self.assertEqual(ff.fetch_look(lay.root, 2, self.now(2), tools=fk), 0)
        args = dict(fk.calls)
        self.assertEqual(args["px"][:4], ["--start", "2026-12-05T00:00:00Z", "--end", "2027-06-04T00:00:00Z"])
        self.assertEqual(args["hl"][:4], ["--start", "2026-11-22T00:00:00Z", "--end", "2027-06-04T01:00:00Z"])

    def test_look_3_arguments_and_window(self):
        lay = self.repo()
        fk = self.fake(3)
        with quiet():
            self.assertEqual(ff.fetch_look(lay.root, 3, self.now(3), tools=fk, start="2026-12-07", end="2027-12-06", out=str(lay.look_dir(3))), 0)
        args = dict(fk.calls)
        self.assertEqual(args["px"][:4], ["--start", "2026-12-05T00:00:00Z", "--end", "2027-12-06T00:00:00Z"])
        self.assertEqual(args["hl"][:4], ["--start", "2026-11-22T00:00:00Z", "--end", "2027-12-06T01:00:00Z"])
        man = json.loads((lay.look_dir(3) / "fwd_manifest.json").read_text())
        self.assertEqual((man["look"], man["window_end"], man["n_days"], man["fetch_utc"]), (3, "2027-12-06", 365, "2027-12-07T05:00:00Z"))
        for i, bad in enumerate(({"end": "2027-06-04"}, {"end": "2027-12-07"}, {"start": "2026-12-08"})):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(ff.fetch_look(self.repo(f"l3bad{i}").root, 3, self.now(3), tools=self.fake(3), **bad), 2)
        # the runner reads look 3 from the fetched directory with the same manifest checks
        rf.check_fwd_manifest(man, 3)
        self.assertEqual(rf.needed_windows(3)["px"][1], ff.fetch_args(3, "/s")["px"][3])
        self.assertEqual(rf.needed_windows(3)["hl"][1], ff.fetch_args(3, "/s")["hl"][3])
        self.assertLessEqual(13 * (-(-366 * 3 // 100) + 1), ff.MAX_REQUESTS)            # Bitstamp pages of 100 prints, 3 a day, 13 contracts

    def test_refuses_before_the_read_date_and_calls_nothing(self):
        for look, d in ((1, utc(2027, 3, 6, 23, 59, 59)), (2, utc(2027, 6, 4, 23, 59, 59)), (3, utc(2027, 12, 6, 23, 59, 59))):
            lay = self.repo(f"early{look}")
            fk = self.fake(look)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(ff.fetch_look(lay.root, look, d, tools=fk), 2)
            self.assertEqual(fk.calls, [])
            self.assertFalse(lay.data.exists())
        lay = self.repo("ontime")
        with quiet():
            self.assertEqual(ff.fetch_look(lay.root, 1, utc(2027, 3, 7), tools=self.fake()), 0)

    def test_refuses_existing_directories_and_other_windows(self):
        lay = self.repo()
        fk = self.fake()
        for existing in ("look1", "look1.partial"):
            (lay.data / existing).mkdir(parents=True)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(ff.fetch_look(lay.root, 1, self.now(), tools=fk), 2)
            (lay.data / existing).rmdir()
        for kw in ({"start": "2026-12-06"}, {"end": "2027-03-05"}, {"end": "2027-06-04"}, {"out": str(self.tmp / "elsewhere")}):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(ff.fetch_look(lay.root, 1, self.now(), tools=fk, **kw), 2)
        self.assertEqual(fk.calls, [])
        with quiet():
            self.assertEqual(ff.fetch_look(lay.root, 1, self.now(), tools=fk, start="2026-12-07", end="2027-03-06", out=str(lay.look_dir(1))), 0)

    def test_a_failed_fetcher_leaves_a_partial_directory_and_no_look_directory(self):
        for failing in ("px", "hl", "rec"):
            lay = self.repo("fail_" + failing)
            fk = self.fake()
            fk.fail = failing
            with quiet(), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(ff.fetch_look(lay.root, 1, self.now(), tools=fk), 1)
            self.assertFalse(lay.look_dir(1).exists())
            self.assertTrue(lay.look_dir(1).with_name("look1.partial").is_dir())
            with self.assertRaises(rf.FwdError):
                rf.read_data(lay, 1)

    def test_missing_seed_or_symlinked_seed_is_refused(self):
        lay = self.repo()
        (lay.root / ff.SEED_DIR / "btcusd-perp.csv").unlink()
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ff.fetch_look(lay.root, 1, self.now(), tools=self.fake()), 2)

    def test_real_tools_are_loaded_from_pinned_bytes_only(self):
        lay = self.repo()
        for rel in ff.FETCHERS.values():
            rf._put(lay.root, rel, (ROOT / rel).read_bytes())
        lines = "\n".join(f"{rf.sha256_file(lay.root / r)}  {r}" for r in rf.CODE_PINS)
        rf.prereg.sidecar(lay.prereg).unlink()
        lay.prereg.write_text(f"# PREREG synthetic\n\n```inputs\n{lines}\n```\n")
        rf.prereg.freeze(lay.prereg)
        tools = ff.load_tools(lay.root)
        self.assertTrue(all(callable(f) for f in (tools.px_main, tools.hl_main, tools.rec_main)))
        self.assertEqual(set(tools.code_sha), set(ff.FETCHERS.values()))
        (lay.root / ff.FETCHERS["rec"]).write_bytes((lay.root / ff.FETCHERS["rec"]).read_bytes() + b"\n")
        with self.assertRaises(ff.FetchRefused):
            ff.load_tools(lay.root)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ff.fetch_look(lay.root, 1, self.now()), 2)          # real tools, tampered fetcher: refused, no network

    def test_unfrozen_prereg_is_refused(self):
        lay = self.repo()
        rf.prereg.sidecar(lay.prereg).unlink()
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ff.fetch_look(lay.root, 1, self.now()), 2)

    def test_wrapper_constants_equal_the_runners(self):
        for name in ("COINS", "FWD_START", "LOOK_DAYS", "READ_DATES", "TRAIL_FETCH_DAYS", "HOUR_S", "DATA_DIR", "PX_SUB", "HL_SUB", "BS_SUB",
                     "MANIFEST_NAME", "PREREG_REL", "LANE_NAME"):
            self.assertEqual(getattr(ff, name), getattr(rf, name), name)
        self.assertEqual(ff.window(1), rf.window(1))
        self.assertEqual(ff.window(2), rf.window(2))
        for rel in ff.FETCHERS.values():
            self.assertIn(rel, rf.CODE_PINS)
        self.assertEqual(ff.SEED_DIR, "data/bitstamp_perps/funding")
        self.assertEqual(rf.needed_windows(1)["px"][0], ff.fetch_args(1, "/s")["px"][1])
        self.assertEqual(rf.needed_windows(1)["px"][1], ff.fetch_args(1, "/s")["px"][3])
        self.assertEqual(rf.needed_windows(2)["hl"][0], ff.fetch_args(2, "/s")["hl"][1])
        self.assertEqual(rf.needed_windows(2)["hl"][1], ff.fetch_args(2, "/s")["hl"][3])

    def test_wrapper_probe_passes_on_the_real_wrapper(self):
        wrapper_probe(ff, self.tmp)

    def test_every_wrapper_mutant_is_killed(self):
        src = (ROOT / "scripts" / "fetch_bitstamp_px_fwd.py").read_text()
        survivors = []
        for name, old, new in WRAPPER_MUTANTS:
            self.assertIn(old, src, f"wrapper mutation target of {name!r} not found")
            mod = type(ff)("fetch_bitstamp_px_fwd_mutant")
            mod.__file__ = str(ROOT / "scripts" / "fetch_bitstamp_px_fwd.py")
            exec(compile(src.replace(old, new, 1), mod.__file__, "exec"), mod.__dict__)  # noqa: S102 - an in-memory test mutant
            work = self.tmp / ("mut_" + str(abs(hash(name))))
            try:
                with quiet(), contextlib.redirect_stderr(io.StringIO()):
                    wrapper_probe(mod, work)
            except BaseException:  # noqa: BLE001 - any failure kills the mutant
                continue
            survivors.append(name)
        self.assertEqual(survivors, [], f"wrapper mutants that the probe does not catch: {survivors}")

    def test_wrapper_never_writes_pinned_data_directories(self):
        src = (ROOT / "scripts" / "fetch_bitstamp_px_fwd.py").read_text()
        for pinned in ("data/bitstamp_perps", "data/bitstamp_gap", "data/bitstamp_px/"):
            self.assertNotIn(f'"{pinned}', src.replace("SEED_DIR = \"data/bitstamp_perps/funding\"", ""))
        self.assertNotIn("--out\", str(ROOT", src)


class PreregTests(unittest.TestCase):
    PATH = ROOT / "experiments" / "bitstamp_px_fwd" / "PREREG.md"

    def test_prereg_pins_exactly_the_current_code(self):
        self.assertTrue(self.PATH.exists())
        block = rf.parse_block(self.PATH.read_text())
        self.assertEqual(set(block), set(rf.CODE_PINS))
        for rel, h in block.items():
            self.assertEqual(h, rf.sha256_file(ROOT / rel), f"{rel} differs from its PREREG pin (reprint with --print-inputs)")
        r550 = rf.parse_block((ROOT / "experiments" / "bitstamp_px_v1" / "PREREG.md").read_text())
        for rel in ("scripts/run_bitstamp_gap.py", "scripts/run_bitstamp_px.py", "scripts/fetch_bitstamp_hl_prices.py",
                    "scripts/fetch_hl_funding_bitstamp.py", "lab/stats.py", "lab/prereg.py"):
            self.assertEqual(block[rel], r550[rel], f"{rel} must be the byte-identical file that R550 pins")

    def test_prereg_sidecar_if_present_verifies_and_no_result_exists_before_its_look(self):
        """Authoring: no sidecar. After the freeze the sidecar must still match the PREREG. Either way, no
        FINDINGS or results directory may exist before the first look date (2027-03-07)."""
        import datetime
        from lab import prereg
        side = self.PATH.parent / "PREREG.sha256"
        if side.exists():
            self.assertEqual(prereg.verify(self.PATH), side.read_text().strip())
        if datetime.datetime.now(datetime.timezone.utc) < datetime.datetime(2027, 3, 7, tzinfo=datetime.timezone.utc):
            self.assertFalse((self.PATH.parent / "FINDINGS.md").exists())
            for look in (1, 2, 3):
                self.assertFalse((self.PATH.parent / f"results_look{look}").exists())

    def test_prereg_states_the_decision_constants_and_the_forecast(self):
        text = self.PATH.read_text()
        for needle in ("R551", "M575", "2026-12-07", "2027-03-07", "2027-06-05", "2027-12-07", "2027-03-06", "2027-06-04", "2027-12-06",
                       "90 scored axis days", "180 scored axis days", "365 scored axis days", "FUTILITY", "CONTINUE", "INCONCLUSIVE",
                       "-5%/yr", "5th percentile", "NW lag 20", "t >= 2.0", "removing the 10 largest daily nets", "top-10-day share",
                       "descriptive", "Alpha shared by looks 2 and 3", "0.0455", "0.0074", "0.038", "3%", "seed 551", "30-day", "4.13",
                       "two-leg-capital", "Pre-mortem", "earns no money", "slow lane", "fwd_manifest.json", "P(PASS by look 3)",
                       "P(PASS at look 2)", "0.35", "1.89", "2.68", "1.88", "4.32", "0.8", "0.03", "--status", "pre-window", "trailing mean",
                       "never a pass", "results_look1", "results_look3", "receipt", "seed 550", "--look 1|2|3", "2 trials"):
            self.assertIn(needle, text, needle)
        for stale in ("t >= 2.5", "share below 0.6 binds", "top-10-day share** of the 2x net **strictly below 0.6", "(1 trial, method M575)"):
            self.assertNotIn(stale, text, stale)
        self.assertRegex(text, r"(?m)^- \*\*Registry id:\*\* R551$")
        self.assertRegex(text, r"(?m)^- \*\*Method id:\*\* M575$")

    def test_prereg_forecast_arithmetic_from_the_quoted_numbers(self):
        """Recompute every number of the PREREG forecast from the numbers quoted in bitstamp_px_v1/FINDINGS.md only."""
        text = self.PATH.read_text()
        findings = (ROOT / "experiments" / "bitstamp_px_v1" / "FINDINGS.md").read_text()
        self.assertIn("+8.64%", findings)
        self.assertIn("4.58", findings)
        self.assertIn("361 days", findings)
        mu, t361, n361 = 8.64, 4.58, 361
        se361 = 1.89                                                       # 8.64 / 4.58 = 1.886, quoted as 1.89
        self.assertAlmostEqual(mu / t361, se361, delta=0.005)
        se180, se365 = se361 * math.sqrt(361 / 180), se361 * math.sqrt(361 / 365)
        self.assertAlmostEqual(se180, 2.68, delta=0.005)
        self.assertAlmostEqual(se365, 1.88, delta=0.005)
        half = mu / 2
        p180 = 1 - norm_cdf((2.0 * se180 - half) / se180)
        p365 = 1 - norm_cdf((2.0 * se365 - half) / se365)
        self.assertAlmostEqual(p180, 0.35, delta=0.005)
        self.assertAlmostEqual(p365, 0.62, delta=0.005)
        rho = math.sqrt(180 / 365)
        union = 1 - bvn_cdf_below(2.0 - half / se180, 2.0 - half / se365, rho)          # P(Z2 >= 2 or Z3 >= 2) with shifted means
        self.assertAlmostEqual(union, 0.65, delta=0.005)
        self.assertAlmostEqual(1 - (1 - p180) * (1 - p365), 0.75, delta=0.005)             # the independent-looks figure the PREREG rejects
        f, pi, size = 0.8, 0.35, 0.03
        self.assertAlmostEqual(f * p180, 0.28, delta=0.005)
        self.assertAlmostEqual(f * p365, 0.49, delta=0.005)
        self.assertAlmostEqual(f * union, 0.52, delta=0.005)
        by3 = pi * f * union + (1 - pi) * size
        self.assertAlmostEqual(by3, 0.20, delta=0.005)
        a = 1 - norm_cdf(2.0)
        at2 = pi * f * p180 + (1 - pi) * a
        self.assertAlmostEqual(at2, 0.113, delta=0.001)
        self.assertAlmostEqual(pi * 0.5 * union + (1 - pi) * size, 0.13, delta=0.005)         # sensitivities named in the PREREG
        self.assertAlmostEqual(pi * 0.9 * f * union + (1 - pi) * size, 0.18, delta=0.005)
        self.assertAlmostEqual(pi * f * union + (1 - pi) * 0.038, 0.21, delta=0.005)
        self.assertAlmostEqual(pi * f * union / (pi * f * union + (1 - pi) * size), 0.90, delta=0.005)
        for stated in ("**P(PASS by look 3) = 0.20**", "P(PASS at look 2) = 0.11", "0.35 x 0.52 + 0.65 x 0.03", "= **0.65**", "**0.35**", "**0.62**",
                       "0.0228", "0.0455", "0.0074", "**0.038**", "= 0.90"):
            self.assertIn(stated, text, stated)
        # the share-bar scale argument from the quoted shares and nets: the ten best days sum to about 4.45 % of notional
        sums = (0.44 * 10.24, 0.521 * 8.64, 0.63 * 7.04)
        self.assertTrue(all(abs(v - 4.45) < 0.1 for v in sums), sums)


if __name__ == "__main__":
    unittest.main()
