"""R1456: Reel 36 absorption at a Deribit big-OI strike, forward read from 2027-03-27.

The runner verifies the frozen page first. It never opens a chain file before that check.
A look before 2027-03-27 is refused. If the recorder files are absent, it writes BLOCKED
and computes no return.

usage:
  python scripts/run_oi_absorb_deribit.py count [CHAIN_DIR]
  python scripts/run_oi_absorb_deribit.py read [CHAIN_DIR]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from lab import data, prereg  # noqa: E402
import run_oi_absorb as base  # noqa: E402

LANE = ROOT / "experiments" / "oi_absorb_deribit_v1"
PREREG = LANE / "PREREG.md"
DEFAULT_CHAIN = data.ROOT / "recorders" / "deribit_chain"
START, END = "2027-01-03", "2027-03-26"
LOOK = "2027-03-27"
COINS = (("BTC", "BTCUSDT"), ("ETH", "ETHUSDT"))
FRIDAYS = ("2027-01-08", "2027-01-15", "2027-01-22", "2027-01-29",
           "2027-02-05", "2027-02-12", "2027-02-19", "2027-02-26",
           "2027-03-05", "2027-03-12", "2027-03-19", "2027-03-26")


def hour_files(chain_dir):
    chain_dir = Path(chain_dir)
    if not chain_dir.exists():
        return []
    out = []
    for day in pd.date_range(START, END, freq="D"):
        folder = chain_dir / day.strftime("%Y-%m-%d")
        if folder.is_dir():
            out.extend(sorted(folder.glob("*.parquet")))
    return out


def eoh_from_chain(files, base_name):
    """Hourly OI by strike. known = snapshot ts. Does not compute a return."""
    rows = []
    for path in files:
        df = pd.read_parquet(path)
        part = df[df["base"] == base_name]
        if part.empty:
            continue
        ts = int(part["ts"].iloc[0])
        g = part.groupby("strike", as_index=False)["oi"].sum()
        for rec in g.itertuples(index=False):
            rows.append({"t": ts - 3_600_000, "strike": float(rec.strike),
                         "openinterest_contracts": float(rec.oi or 0.0), "known_ts": ts})
    return pd.DataFrame(rows)


def count(chain_dir=DEFAULT_CHAIN):
    """Dates and hour counts only. Safe before the look; opens no parquet."""
    files = hour_files(chain_dir)
    by_day = {}
    for p in files:
        by_day.setdefault(p.parent.name, 0)
        by_day[p.parent.name] += 1
    fridays = {d: by_day.get(d, 0) for d in FRIDAYS}
    counted = sum(1 for n in fridays.values() if n >= 20)
    out = {"n_hour_files": len(files), "days": by_day, "fridays": fridays,
           "counted_fridays": counted, "look_from": LOOK}
    print(json.dumps(out, indent=1))
    return out


def read(chain_dir=DEFAULT_CHAIN):
    digest = prereg.verify(PREREG)
    today = pd.Timestamp.utcnow().strftime("%Y-%m-%d")
    if today < LOOK:
        raise SystemExit(f"R1456 look is from {LOOK}; today is {today}")
    results = LANE / "results"
    results.mkdir(parents=True, exist_ok=True)
    files = hour_files(chain_dir)
    report = {"prereg_sha": digest, "chain_dir": str(chain_dir), "n_hour_files": len(files),
              "window": [START, END]}
    if not files:
        report["verdict"] = "BLOCKED"
        report["reason"] = "recorder parquet files absent; digests alone are not the chain"
        (results / "summary.json").write_text(json.dumps(report, indent=1) + "\n")
        print(json.dumps(report, indent=1))
        return report
    summaries = {}
    for base_name, coin in COINS:
        eoh = eoh_from_chain(files, base_name)
        parts = []
        agg_dir = base.OUT / "agg" / coin
        for day in base.days() if False else [d.strftime("%Y-%m-%d") for d in pd.date_range(START, END, freq="D")]:
            z = agg_dir / f"{coin}-aggTrades-{day}.zip"
            if z.exists():
                parts.append(base.load_aggtrades(z))
        if not parts or eoh.empty:
            summaries[coin] = {"n": 0, "missing": True}
            continue
        trades = pd.concat(parts, ignore_index=True)
        got = base.run_coin(trades, eoh)
        got["coin"] = coin
        got.to_csv(results / f"trades_{coin}.csv", index=False, lineterminator="\n")
        # reuse summarise but with this window's days
        old = base.days
        base.days = lambda: [d.strftime("%Y-%m-%d") for d in pd.date_range(START, END, freq="D")]
        summaries[coin] = base.summarise(got, len(base.days()))
        base.days = old
    primary = summaries.get("BTCUSDT", {"eur_day": 0.0, "t": 0.0, "without_best5_bp": 0.0})
    if primary.get("missing"):
        verdict = "BLOCKED"
    elif primary["eur_day"] <= 0:
        verdict = "LOSES"
    elif primary["t"] >= 1.67 and primary.get("without_best5_bp", 0) > 0:
        verdict = "PAYS"
    else:
        verdict = "UNDECIDED"
    report.update({"verdict": verdict, "primary": "BTCUSDT", "summaries": summaries})
    (results / "summary.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))
    return report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["count"]:
        count(argv[1] if len(argv) > 1 else DEFAULT_CHAIN)
    elif argv[:1] == ["read"]:
        read(argv[1] if len(argv) > 1 else DEFAULT_CHAIN)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
