"""R700 c_maker_lat_v1: a passive order joined at Binance USD-M's touch, posted and cancelled with latency L, gated by
L1 queue imbalance and signed aggTrade flow, scored net of the maker fee on strict trade-through fills.

Frozen entry point (hashed in experiments/c_maker_lat_v1/PREREG.md). The constants below are the PREREG's grid,
gates, fees and samples; the analysis lives in IMPL_FILES, written after the freeze and locked with `lock-impl`
(scripts/c_lane_common.py) and committed before `run`.

usage: python scripts/c_run_maker_lat.py check        # file counts and provenance hashes only, no statistic
       python scripts/c_run_maker_lat.py lock-impl    # write experiments/c_maker_lat_v1/IMPL.sha256 (once)
       python scripts/c_run_maker_lat.py run [--limit N]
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

LANE = "experiments/c_maker_lat_v1"
PREREG = ROOT / LANE / "PREREG.md"
IMPL_FILES = ["scripts/c_impl_maker_lat.py", "tests/test_c_impl_maker_lat.py"]

SYMBOLS = ["SOLUSDT", "DOGEUSDT", "XRPUSDT", "LINKUSDT", "AVAXUSDT", "ARBUSDT", "OPUSDT", "1000PEPEUSDT"]
DISCOVERY_DAYS = ["2023-07-13", "2023-07-20", "2023-07-26", "2023-08-22", "2023-09-23", "2023-10-14", "2023-11-05",
                  "2023-11-27", "2023-12-20", "2023-12-31"]
VALIDATION_DAYS = ["2024-01-01", "2024-01-12", "2024-01-21", "2024-01-31", "2024-02-12", "2024-03-11", "2024-03-16",
                   "2024-03-18"]
HOLDOUT_DAYS = ["2025-07-01", "2025-08-01", "2025-09-01", "2025-10-01", "2025-11-01", "2025-12-01"]
QUEUE_CAL_SYMBOLS = ["SOLUSDT", "DOGEUSDT", "LINKUSDT"]
QUEUE_CAL_DAYS = ["2023-07-13", "2023-07-20", "2023-07-26", "2023-08-22", "2023-09-23", "2023-10-14",
                  "2024-01-01", "2024-01-12", "2024-01-21", "2024-01-31", "2024-02-12", "2024-03-11"]

CONFIG = {
    "rid": "R700", "method": "M1000", "seed": SEED + 700,
    "latency_s": [0.25, 1.0, 2.0, 5.0], "decided_latency_s": 2.0,
    "gates": [["none", None], ["qi", 0.6], ["qi", 0.75], ["qi_flow", 0.6], ["qi_flow", 0.75]],
    "flow_window_s": 5.0, "flow_lag_s": 0.1,                # F over (t - 5.1 s, t - 0.1 s]
    "exits": ["passive_timeout", "taker"], "hold_s": [5, 30, 120],
    "markouts_s": [1, 5, 30, 120],
    "decision_every_s": 10, "max_rest_s": 30, "size_usdt": 1000.0,
    "fill_rules": ["strict_through", "queue_depletion"], "primary_fill_rule": "strict_through",
    "maker_fee_bp": 2.0, "taker_fee_bp": 5.0, "fee_status": "assumed (docs/provenance/c_fee_records.json binance_usdm)",
    "cost_multiples": [1, 2, 3], "diagnostic_fee_zero": True,
    "gates_disc": list(GATES["disc"]), "gates_val": list(GATES["val"]), "gates_hold": list(GATES["hold"]),
    "max_selected": 3, "decide_at_cost_multiple": 2,
    "null_replicas": 60, "null_shift_s": [30, 300],
    "nw_lags": 5,
}
TRIALS = len(CONFIG["latency_s"]) * len(CONFIG["gates"]) * len(CONFIG["exits"]) * len(CONFIG["hold_s"]) \
    * len(CONFIG["fill_rules"])  # 240

PROV_D1 = "docs/provenance/c_binance_um_tick.json"
PROV_D2 = "docs/provenance/c_tardis_fom.json"
PROV_D3 = "docs/provenance/c_bybit_okx.json"


def d1_files(days):
    out = []
    for day in days:
        for sym in SYMBOLS:
            for kind in ("bookTicker", "aggTrades"):
                out.append(f"data/binance_um_tick/{kind}/{sym}/{sym}-{kind}-{day}.zip")
    return out


def holdout_files():
    """Tardis binance-futures quotes and trades for the holdout days; a symbol-day counts only when both are ok."""
    ok = set(common.ok_files(PROV_D2))
    pairs = []
    for day in HOLDOUT_DAYS:
        for sym in SYMBOLS:
            q = f"data/tardis_fom/binance-futures/quotes/{day}_{sym}.csv.gz"
            t = f"data/tardis_fom/binance-futures/trades/{day}_{sym}.csv.gz"
            if q in ok and t in ok:
                pairs.append((day, sym, q, t))
    return pairs


def queue_cal_files():
    ok = set(common.ok_files(PROV_D3))
    out = []
    for day in QUEUE_CAL_DAYS:
        for sym in QUEUE_CAL_SYMBOLS:
            ob = f"data/bybit_okx/bybit_ob500/{sym}/{day}_{sym}_ob500.data.zip"
            tr = f"data/bybit_okx/bybit_trades/{sym}/{sym}{day}.csv.gz"
            if ob in ok and tr in ok:
                out.append((day, sym, ob, tr))
    return out


def inputs(check_sha=True):
    disc = common.verify_files(PROV_D1, d1_files(DISCOVERY_DAYS), check_sha=check_sha)
    val = common.verify_files(PROV_D1, d1_files(VALIDATION_DAYS), check_sha=check_sha)
    hold = holdout_files()
    common.verify_files(PROV_D2, [p for h in hold for p in h[2:]], check_sha=check_sha)
    cal = queue_cal_files()
    common.verify_files(PROV_D3, [p for c in cal for p in c[2:]], check_sha=check_sha)
    return {"discovery": sorted(disc), "validation": sorted(val), "holdout": hold, "queue_cal": cal}


def load_impl():
    spec = importlib.util.spec_from_file_location("c_impl_maker_lat", ROOT / IMPL_FILES[0])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("check", "lock-impl", "run"))
    ap.add_argument("--limit", type=int, default=None, help="plumbing only: first N symbol-days per split")
    ap.add_argument("--no-sha", action="store_true", help="check: sizes only (fast)")
    a = ap.parse_args(argv)
    sha = prereg.verify(PREREG)
    if a.cmd == "lock-impl":
        print("\n".join(common.lock_impl(LANE, IMPL_FILES)))
        return 0
    files = inputs(check_sha=not a.no_sha)
    if a.cmd == "check":
        print(json.dumps({"prereg_sha256": sha, "trials": TRIALS,
                          **{k: len(v) for k, v in files.items()}}, indent=1))
        return 0
    common.check_impl(LANE)
    out = ROOT / LANE / "results"
    out.mkdir(parents=True, exist_ok=True)
    return load_impl().run(CONFIG, files, out, prereg_sha=sha, limit=a.limit)


if __name__ == "__main__":
    sys.exit(main())
