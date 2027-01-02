"""Keeps the four-hour candles of the 51 share contracts of R1429 (experiments/resting_okx_fwd/universe.csv), because OKX stops serving a contract it has closed. Public data, no key.
The first run takes everything since June 2026, the next ones the last twenty days. Prints counts, never a price: nobody opens these files before R1429's look.

usage: python3 scripts/record_okx_share_4h.py --out DIR      (writes DIR/YYYY-MM.csv: instId, ts, o, h, l, c, dollars)"""
import argparse
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_okx_xperp as okx                                                   # noqa: E402

UNIVERSE = okx.ROOT / "experiments/resting_okx_fwd/universe.csv"
START, COLS = 1780272000000, ["instId", "ts", "o", "h", "l", "c", "dollars"]     # 1 June 2026


def bars(inst, start, ask=okx.get, more=""):
    """Closed four-hour candles from `start` on, newest first. None: OKX no longer knows the contract. Any other error goes up."""
    out, after = [], ""
    while True:
        try:
            d = ask(f"market/history-candles?instId={inst}&bar=4H&limit=300{more}{after}")
        except RuntimeError as e:
            if "code 51001" in str(e):
                return None
            raise
        out += [[inst, *x[:5], x[7]] for x in d if x[8] == "1" and int(x[0]) >= start]
        if not d or int(d[-1][0]) < start:
            return out
        after = f"&after={d[-1][0]}"


def main(out, ask=okx.get, universe=UNIVERSE):
    out, gone, failed, months = Path(out), [], [], {}
    start = int(time.time() * 1000) - 20 * okx.DAY if any(out.glob("*.csv")) else START
    with open(universe, newline="") as f:
        for r in csv.DictReader(f):
            try:
                got = bars(r["instId"], start, ask)
            except RuntimeError:
                failed.append(r["coin"])
                continue
            gone += [r["coin"]] * (not got)
            for x in got or []:
                months.setdefault(okx.day_of(x[1])[:7], []).append(dict(zip(COLS, x)))
    n = sum(okx.merge_rows(out / f"{m}.csv", rows, COLS, ("instId", "ts")) for m, rows in months.items())
    print(f"{n} candles added; no longer served: {', '.join(gone) or 'none'}; failed: {', '.join(failed) or 'none'}")
    return bool(failed)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    raise SystemExit(main(ap.parse_args().out))
