"""x_sizing_v1 post hoc (not in the PREREG; labelled so in FINDINGS). Run after scripts/run_x_sizing.py:

    OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/x_sizing_posthoc.py   # -> results/posthoc.json

(a) crash stress: the allocator's crash wick (43.8%, scripts/allocate.py CRASH_WICK) applied to each day's net
    exposure of the mixed Kraken and Hyperliquid accounts, against their liquidation distances at 1.5, 2 and 3x;
(b) T1's books at the posterior level (1.69 bp/day, as T3's primary): one-year 95%/99% loss and P(loss);
(c) what sets the barbell sleeve's 99% one-year loss: the allocator scenarios with and without venue shocks.
Reads the same filtered rows as the runner (rows < 2026-10-01)."""
import csv
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lab import allocator as al  # noqa: E402
from lab import carry_sizing as cs  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    rx = load("run_x_sizing", ROOT / "scripts" / "run_x_sizing.py")
    ap = load("allocate", ROOT / "scripts" / "allocate.py")
    out = {}
    rows = list(csv.DictReader(open(rx.RES / "accounts_daily.csv")))
    net = np.array([(2 * int(r["kraken_longs"]) - int(r["open"])) / rx.SLOTS for r in rows])
    wick = ap.CRASH_WICK
    out["crash_stress"] = {"wick": wick, "net_kraken_share": {"mean": float(net.mean()), "p05": float(np.quantile(net, .05)),
                                                               "p95": float(np.quantile(net, .95)),
                                                               "max_abs": float(np.abs(net).max())}, "rows": []}
    for L in (1.5, 2.0, 3.0):
        dk, dh = rx.liq_dist(L)
        # a market-wide wick down hits the Kraken account's net long and the HL account's net long (= -net)
        hit_k = np.abs(np.maximum(net, 0)) * wick >= dk
        hit_h = np.abs(np.maximum(-net, 0)) * wick >= dh
        out["crash_stress"]["rows"].append({"L": L, "dist_kraken": dk, "dist_hl": dh,
                                            "days_liquidated_share": float((hit_k | hit_h).mean()),
                                            "one_direction_liquidated": bool(wick >= dk)})
    daily = rx.read_daily()
    gross = np.array([r["gross"] for r in daily])
    legs = np.array([r["legs"] for r in daily])
    r2 = cs.book_return(gross, legs, 1.0, rx.COSTS["2x"])
    rp = r2 - r2.mean() + rx.POST_BP * 1e-4
    trades = rx.read_trades({r["day"]: r["date"] for r in daily})
    acc = rx.account_paths(daily, trades, rx.symbols())
    p_k, _ = rx.cond_tail(acc["R_k"], acc["X_k"])
    p_h, _ = rx.cond_tail(acc["R_h"], acc["X_h"])
    tables = rx.jump_tables(p_k, p_h)
    tbp = rx.transfer_bp_fn()
    boot = cs.block_bootstrap_years(rp, np.random.default_rng(rx.SEED), rx.N_YEARS)
    out["t1_posterior_level"] = []
    for label, rule in (("const_1", ("const", 1.0)), ("const_1.5", ("const", 1.5)), ("const_2", ("const", 2.0)),
                        ("cppi_m3", ("cppi", 3, 3.0)), ("cppi_m4", ("cppi", 4, 3.0)), ("cppi_m20.4", ("cppi", 20.4, 3.0))):
        yr, pb, lq = rx.policy_years(boot, rule, tbp, tables, np.random.default_rng(rx.SEED + 1))
        out["t1_posterior_level"].append({"policy": label, "mean_1y": float(yr.mean()), "q95_loss_1y": float(np.quantile(-yr, .95)),
                                          "q99_loss_1y": float(np.quantile(-yr, .99)), "p_loss_1y": float((yr < 0).mean()),
                                          "p_breach_1y": pb, "liq_per_year": lq})
    # (c) barbell sleeve q99 with and without venue shocks (10k EUR, 1.5x and 2x)
    pop = ap.load_population()
    rates = json.loads(ap.RATES.read_text())
    checks = ap.load_checks(None)
    post = ap.posteriors(pop)
    args = type("A", (), {})()
    o = ap.v2_options(args)
    out["barbell_q99_drivers"] = []
    for L in (1.5, 2.0):
        books, shocks, crash, basket, *_ = ap.build_v2(pop, post, checks, rates, 10000.0, o)
        fx_sd = rates["eurusd"]["daily_sd"] * math.sqrt(rates["eurusd"]["days_per_year"])
        for label, shk in (("all shocks", shocks), ("no venue shocks", [])):
            base = al.scenario_base(books, shk, crash, basket, S=20_000, seed=ap.SEED, fx_sd_annual=fx_sd)
            r = al.book_returns(books[0], base, L)
            R = al.eur_after_tax(r[:, None], base["fx"], [o["usd_share"]["CARRY_KHL"]], ap.FLAT_TAX)[:, 0]
            out["barbell_q99_drivers"].append({"L": L, "case": label, "q95": float(np.quantile(-R, .95)),
                                               "q99": float(np.quantile(-R, .99)), "p_loss_gt_20pct": float((R < -.2).mean()),
                                               "shock_names": [getattr(s, "name", str(s)) for s in shk]})
    (rx.RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
