"""R702 c_zerofee_hedge_v1: a passive touch quote on a zero or near-zero maker-fee venue (Lighter Standard, MEXC USDT-M),
filled only by public trades strictly through the limit, held to a markout or hedged by a Binance USD-M taker order
L seconds after the fill, scored on a bounded live recording started after the freeze.

Frozen entry point (hashed in experiments/c_zerofee_hedge_v1/PREREG.md). The constants below are the PREREG's
symbols, grid, gates, fees and split; the analysis lives in IMPL_FILES, written after the freeze and locked with
`lock-impl` (scripts/c_lane_common.py) and committed before `run`. The recording's files are checked against
docs/provenance/c_live.json, written when the recording ends (FEAT-006).

usage: python scripts/c_run_zerofee.py check [--no-sha]
       python scripts/c_run_zerofee.py lock-impl
       python scripts/c_run_zerofee.py run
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
from lab.config import SEED  # noqa: E402
import c_lane_common as common  # noqa: E402

LANE = "experiments/c_zerofee_hedge_v1"
PREREG = ROOT / LANE / "PREREG.md"
IMPL_FILES = ["scripts/c_impl_zerofee.py", "tests/test_c_impl_zerofee.py"]
LIVE = "data/c_live"
PROV_LIVE = "docs/provenance/c_live.json"

CORE_SYMBOLS = ["SOLUSDT", "DOGEUSDT", "XRPUSDT", "LINKUSDT", "AVAXUSDT", "ARBUSDT", "OPUSDT", "1000PEPEUSDT"]
# MEXC ticker snapshot 2026-12-21T19:48:50Z (data/c_manifest/snap, docs/provenance/c_r702_universe.json): MEXC USDT
# perps with a Binance USD-M aggTrades file for 2026-12-19, the 8 core symbols removed, ranked by MEXC amount24;
# ranks 40, 44, 48, 52, 56, 60.
THIN_SYMBOLS = ["VVVUSDT", "TQQQUSDT", "POWERUSDT", "LITUSDT", "JELLYJELLYUSDT", "KASUSDT"]
SYMBOLS = CORE_SYMBOLS + THIN_SYMBOLS

CONFIG = {
    "rid": "R702", "method": "M1002", "seed": SEED + 702,
    "symbols": SYMBOLS,
    "maker_venues": {
        "lighter": {"maker_bp": 0.0, "taker_bp": 0.0, "cancel_delay_s": 0.3, "status": "read (c_fee_records lighter)"},
        "mexc": {"maker_bp": 6.0, "taker_bp": 8.0, "cancel_delay_s": 0.0,
                 "status": "API schedule since 2026-06-01 (docs/VENUE_STRUCTURE.md:44)",
                 "diagnostic_maker_bp": 0.0},
    },
    "hedge_venue": {"binance": {"taker_bp": 5.0, "status": "assumed (c_fee_records binance_usdm)"}},
    "post_latency_s": 0.25, "cancel_latency_s": 0.25,
    "decision_every_s": 10, "max_rest_s": 30, "size_usdt": 1000.0, "sides": ["buy", "sell"],
    "unhedged_hold_s": [5, 30, 120], "hedge_latency_s": [1, 2, 5], "basis_window_s": 60,
    "cost_multiples": [1, 2, 3], "friction_bp_per_extra_multiple": 0.5,
    "split": {"discovery_frac": 0.5, "unit": "recorded seconds with every needed stream connected"},
    "min_hours": 4.0, "hard_stop_hours": 6.0,
    "disc_min_fills": 40, "max_selected": 3,
    "hold_min_fills": 40, "hold_min_t": 2.0, "decide_at_cost_multiple": 2, "cluster": "utc_hour",
    "secondary_leadlag": {"leader": "binance", "followers": ["mexc", "lighter", "hyperliquid"],
                          "theta_bp": [2, 5], "latency_s": [0.1, 0.25, 0.5, 1, 2, 5], "hold_s": [1, 5, 30]},
}
TRIALS = len(CONFIG["maker_venues"]) * (len(CONFIG["unhedged_hold_s"]) + len(CONFIG["hedge_latency_s"]))  # 12


def live_files():
    return [p for p in common.ok_files(PROV_LIVE) if p.startswith(LIVE + "/")]


def load_impl():
    spec = importlib.util.spec_from_file_location("c_impl_zerofee", ROOT / IMPL_FILES[0])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("check", "lock-impl", "run"))
    ap.add_argument("--no-sha", action="store_true")
    a = ap.parse_args(argv)
    sha = prereg.verify(PREREG)
    if a.cmd == "lock-impl":
        print("\n".join(common.lock_impl(LANE, IMPL_FILES)))
        return 0
    files = live_files()
    common.verify_files(PROV_LIVE, files, check_sha=not a.no_sha)
    if a.cmd == "check":
        print(json.dumps({"prereg_sha256": sha, "trials": TRIALS, "files": len(files)}, indent=1))
        return 0
    common.check_impl(LANE)
    out = ROOT / LANE / "results"
    out.mkdir(parents=True, exist_ok=True)
    return load_impl().run(CONFIG, files, out, prereg_sha=sha, live_dir=ROOT / LIVE)


if __name__ == "__main__":
    sys.exit(main())
