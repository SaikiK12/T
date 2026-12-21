"""R701 c_leadlag_v1: does Binance USD-M lead Bybit linear (and OKX swap) for SOL/DOGE/LINK by enough that an actor
with latency L can act on the lagger, as a taker on the lagger's book or as a gate for a passive lagger quote?

Frozen entry point (hashed in experiments/c_leadlag_v1/PREREG.md). The constants below are the PREREG's grid, gates,
fees and samples; the analysis lives in IMPL_FILES, written after the freeze and locked with `lock-impl`
(scripts/c_lane_common.py) and committed before `run`.

usage: python scripts/c_run_leadlag.py check [--no-sha]
       python scripts/c_run_leadlag.py lock-impl
       python scripts/c_run_leadlag.py run [--limit N]
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from lab import prereg  # noqa: E402
from lab.config import GATES, SEED  # noqa: E402
import c_lane_common as common  # noqa: E402

LANE = "experiments/c_leadlag_v1"
PREREG = ROOT / LANE / "PREREG.md"
IMPL_FILES = ["scripts/c_impl_leadlag.py", "tests/test_c_impl_leadlag.py"]

SYMBOLS = ["SOLUSDT", "DOGEUSDT", "LINKUSDT"]
SAMPLE_D3 = "docs/provenance/c_micro_sample_d3.json"

CONFIG = {
    "rid": "R701", "method": "M1001", "seed": SEED + 701,
    "leader": "binance_um", "decided_leader_signal": "trade_mid",
    "trade_mid_window_s": 5.0,
    "diagnostic_leader_signals": ["bookticker_mid"],        # discovery and validation only (bookTicker ends 2024-03)
    "theta_bp": [2, 5, 10], "leader_window_s": 1.0, "lagger_max_frac": 0.5,
    "latency_s": [0.1, 0.25, 0.5, 1.0, 2.0, 5.0], "decided_latency_s": 1.0, "also_reported_latency_s": 2.0,
    "hold_s": [1, 5, 30],
    "forms": ["taker_lagger", "maker_gate_lagger"],
    "laggers": {"bybit": {"book": "ob500/ob200 reconstructed", "forms": ["taker_lagger", "maker_gate_lagger"],
                          "decided": True},
                "okx": {"book": None, "forms": ["taker_lagger"], "decided": False}},
    "bybit_fee_bp": {"maker": 2.0, "taker": 5.5, "status": "read (docs/provenance/c_fee_records.json bybit)"},
    "okx_fee_bp": {"maker": 2.0, "taker": 5.0, "status": "assumed (docs/provenance/c_fee_records.json okx)"},
    "size_usdt": 1000.0,
    "cost_multiples": [1, 2, 3],
    "gates_disc": list(GATES["disc"]), "gates_val": list(GATES["val"]), "gates_hold": list(GATES["hold"]),
    "max_selected": 3, "decide_at_cost_multiple": 2,
    "null_replicas": 60, "null_shift_s": [30, 300],
    "year_buckets": {"2023": ["2023-01-01", "2024-01-01"], "2024": ["2024-01-01", "2025-01-01"],
                     "2025H2-26": ["2025-07-01", "2027-01-01"]},
    "nw_lags": 5,
}
# decided: Bybit, trade_mid leader, 3 theta x 6 L x 3 H x 2 forms = 108; OKX taker diagnostic 54; bookTicker leader
# diagnostic on Bybit 108. All counted.
TRIALS = 3 * 6 * 3 * 2 + 3 * 6 * 3 + 3 * 6 * 3 * 2  # 270

PROV_D1 = "docs/provenance/c_binance_um_tick.json"
PROV_D2 = "docs/provenance/c_tardis_fom.json"
PROV_D3 = "docs/provenance/c_bybit_okx.json"


def sample():
    return json.loads((ROOT / SAMPLE_D3).read_text())


def bybit_book(sym, day, ok):
    for depth in ("ob500", "ob200"):
        p = f"data/bybit_okx/bybit_ob500/{sym}/{day}_{sym}_{depth}.data.zip"
        if p in ok:
            return p
    return None


def files():
    s = sample()
    ok3 = set(common.ok_files(PROV_D3))
    ok1 = set(common.ok_files(PROV_D1))
    ok2 = set(common.ok_files(PROV_D2))
    out = {}
    for split in ("discovery", "validation", "holdout"):
        rows = []
        for day in s[f"{split}_days"]:
            for sym in SYMBOLS:
                base = sym[:-4]
                r = {"day": day, "sym": sym,
                     "leader_trades": f"data/binance_um_tick/aggTrades/{sym}/{sym}-aggTrades-{day}.zip",
                     "leader_book": f"data/binance_um_tick/bookTicker/{sym}/{sym}-bookTicker-{day}.zip",
                     "tardis_quotes": f"data/tardis_fom/binance-futures/quotes/{day}_{sym}.csv.gz",
                     "bybit_book": bybit_book(sym, day, ok3),
                     "bybit_trades": f"data/bybit_okx/bybit_trades/{sym}/{sym}{day}.csv.gz",
                     "okx_trades": f"data/bybit_okx/okx_trades/{base}-USDT-SWAP/{base}-USDT-SWAP-trades-{day}.zip"}
                if r["leader_book"] not in ok1:
                    r["leader_book"] = None
                if r["tardis_quotes"] not in ok2:
                    r["tardis_quotes"] = None
                if r["leader_trades"] not in ok1 or r["bybit_book"] is None or r["bybit_trades"] not in ok3:
                    r["usable"] = False
                else:
                    r["usable"] = True
                if r["okx_trades"] not in ok3:
                    r["okx_trades"] = None
                rows.append(r)
        out[split] = rows
    return out


def verify(fs, check_sha=True):
    p1, p2, p3 = [], [], []
    for rows in fs.values():
        for r in rows:
            if not r["usable"]:
                continue
            p1 += [x for x in (r["leader_trades"], r["leader_book"]) if x]
            p2 += [r["tardis_quotes"]] if r["tardis_quotes"] else []
            p3 += [x for x in (r["bybit_book"], r["bybit_trades"], r["okx_trades"]) if x]
    common.verify_files(PROV_D1, p1, check_sha=check_sha)
    common.verify_files(PROV_D2, p2, check_sha=check_sha)
    common.verify_files(PROV_D3, p3, check_sha=check_sha)


def load_impl():
    spec = importlib.util.spec_from_file_location("c_impl_leadlag", ROOT / IMPL_FILES[0])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("check", "lock-impl", "run"))
    ap.add_argument("--limit", type=int, default=None, help="plumbing only: first N symbol-days per split")
    ap.add_argument("--no-sha", action="store_true")
    a = ap.parse_args(argv)
    sha = prereg.verify(PREREG)
    if a.cmd == "lock-impl":
        print("\n".join(common.lock_impl(LANE, IMPL_FILES)))
        return 0
    fs = files()
    verify(fs, check_sha=not a.no_sha)
    if a.cmd == "check":
        print(json.dumps({"prereg_sha256": sha, "trials": TRIALS,
                          **{k: {"symbol_days": len(v), "usable": sum(r["usable"] for r in v),
                                 "with_bookticker": sum(bool(r["leader_book"]) for r in v),
                                 "with_tardis_quotes": sum(bool(r["tardis_quotes"]) for r in v),
                                 "with_okx": sum(bool(r["okx_trades"]) for r in v)} for k, v in fs.items()}},
                         indent=1))
        return 0
    common.check_impl(LANE)
    out = ROOT / LANE / "results"
    out.mkdir(parents=True, exist_ok=True)
    return load_impl().run(CONFIG, fs, out, prereg_sha=sha, limit=a.limit)


if __name__ == "__main__":
    sys.exit(main())
