"""What `claude-vol-books.yml` runs each hour: the frozen `scripts/record_vol_books.py` (R597 pins it), except that Hyperliquid's `mkts:BVIV`, closed to orders on 28 December 2026, leaves its date and blanks instead of a failure. Bitfinex's rows are the frozen program's, one by one.

usage: python3 scripts/record_vol_books_live.py --out DIR      (appends to DIR/vol_books.csv)"""
import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_vol_books as frozen  # noqa: E402

CONTRACTS = (("mkts:BVIV", "hyperliquid"), ("BVIV", "bitfinex"), ("EVIV", "bitfinex"))


def one(name, venue):
    """The frozen program's row; for Hyperliquid's contract with an empty book, the date and blanks."""
    try:
        return getattr(frozen, venue)(name)
    except IndexError:
        if venue != "hyperliquid":
            raise
        return [f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}", venue, name] + [""] * (len(frozen.FIELDS) - 3)


def main(folder):
    f, rows, failed = Path(folder) / "vol_books.csv", [], []
    for name, venue in CONTRACTS:
        try:
            rows.append(one(name, venue))
        except (OSError, LookupError, ValueError) as e:
            failed.append(f"{venue} {name}: {type(e).__name__}")
    new = not f.exists()
    with f.open("a", newline="") as h:
        csv.writer(h, lineterminator="\n").writerows(([frozen.FIELDS] if new else []) + rows)
    print(f"{sum(r[3] != '' for r in rows)} books kept, {sum(r[3] == '' for r in rows)} closed to orders" + (f"; missing: {', '.join(failed)}" if failed else ""))
    return bool(failed)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    raise SystemExit(main(ap.parse_args().out))
