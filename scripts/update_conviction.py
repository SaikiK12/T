"""R945's updates: move a bet's written probability with the data its lane has published (lab/predictive.py).

One rule for every bet, chosen on 2026-12-26 and independent of the probabilities written by hand:
  start   the share of a gain that the lab measured to survive on new data (truth_math 2026-12-22: 0.18 on ten carry
          pairs, 0.15 on all nineteen), with its spread. Until R946's audit the same day it was "half", a habit;
  noise   the parent's, as the lane's PREREG computes its power;
  usure   a measured half-life when there is one (the carry: 5.6 months, R943);
  data    everything the lane has published; then the lane's own frozen rule.
A row `R945-<bet>` is appended to registry/forecasts.csv only when the probability moves by at least 5 points from the
latest written one. Two bets have published data today: R509 (the carry journal, day by day) and R1406 (the Seoul
night, look by look). No lane's rule, journal or decision is touched.

usage: python scripts/update_conviction.py [--write] [--range]
"""
import argparse
import csv
import datetime as dt
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import predictive as pp  # noqa: E402
import run_x_conviction as conviction  # noqa: E402

FORECASTS = ROOT / "registry" / "forecasts.csv"
IDS = range(1056, 1100)  # forecast row ids claimed for this on issue #7
MOVE = 0.05
HALF_LIFE = 170          # days; the carry's persistent gap halved in 5.6 months in 2026 (R943)
FITS = ROOT / "docs" / "reviews" / "truth_math_20261222" / "shrink_fits.csv"


def measured(kind: str) -> tuple[float, float]:
    """(share of the built-on gain that survives, its spread) for a kind of bet, from truth_math's fits."""
    f = pd.read_csv(FITS).set_index("set").loc[kind]
    return float(f.beta), float(np.hypot(f.tau, (f.beta_hi - f.beta_lo) / 3.92))


def carry(start: float | None = None, noise: str = "parent"):
    """R509's look 1: the frozen reader on 90 scored days. None when the look is due."""
    import read_xfund_eea_fwd as q
    s = q.series()
    n, need = len(s), q.LOOKS[1]
    if n >= need:
        return None, "look 1 is due: no update once the read can be opened"
    x, x2 = s.net_book.to_numpy(float), s.net_book_2x.to_numpy(float)
    parent = pd.read_csv(ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv").net_1x.to_numpy(float)
    base = parent if noise == "parent" else x
    gain = 0.000665                                    # R508: 6.65 bp a day
    drag = float((s.net_book - s.net_book_2x).mean())  # what doubling the measured costs takes away each day
    later = 0.5 ** ((np.arange(n, need) - (n - 1) / 2) / HALF_LIFE)
    share, spread = measured("registered, carry/structural") if start is None else (start, 0.5)

    def complete(theta, rng):
        y = theta * later + pp.resample(base, need - n, 10, rng)
        full = np.concatenate([x, y])
        frame = pd.DataFrame({"day": range(need), "kind": "ontime", "net": full, "net_book": full,
                              "net_book_2x": np.concatenate([x2, y - drag])})
        return q.read(frame, 1)["verdict"].startswith("PASS")

    p = pp.probability(share * gain, spread * gain, float(x.mean()), pp.mean_error(base, n, 10), complete)
    return p, f"{n} scored days to {s.day.iloc[-1]}, mean {x.mean() * 1e4:+.1f} bp a day"


def seoul_nights() -> tuple[pd.Series, int, str]:
    """Nights after costs printed by the looks already read, the last look read and its word."""
    results = ROOT / "experiments" / "two_clocks_fwd" / "results"
    nights, look, word = {}, 0, "CONTINUE"
    for k in (1, 2, 3):
        path = results / f"look{k}.txt"
        if not path.exists():
            break
        text = path.read_text(encoding="utf-8")
        nights.update({d: float(v) for d, v in re.findall(r"^\s+(\d{4}-\d\d-\d\d) distance.*after costs\s+([+-][\d.]+)",
                                                          text, re.M)})
        look, word = k, re.search(rf"^look {k}, [^:]*: (\w+)", text, re.M).group(1)
    return pd.Series(nights, dtype=float).rename(index=pd.Timestamp).sort_index(), look, word


def seoul(start: float | None = None, noise: str = "parent"):
    """R1406: PAYS at a look still to come (run_two_clocks_fwd.word), 60 bp a night as its PREREG states."""
    import run_two_clocks_fwd as f
    seen, done, said = seoul_nights()
    if said != "CONTINUE":
        return None, f"decided at look {done}: {said}"
    gain, traded = 22.6, 13 / 27  # June to September's bp a night; openings traded at look 1
    sigma = 60.0 if noise == "parent" else float(seen.std())
    added = {1: f.openings(f.CANDLES[0], f.CANDLES[1]), 2: f.openings(f.QUOTES, f.LOOKS[2][0]),
             3: f.openings("2027-02-08", f.LOOKS[3][0])}

    def complete(theta, rng):
        x = seen
        for k in range(done + 1, 4):
            days = pd.DatetimeIndex([d for d, _ in added[k]])
            keep = rng.random(len(days)) < traded
            x = pd.concat([x, pd.Series(theta + sigma * rng.standard_normal(len(days)), index=days)[keep]])
            word = f.word(x, k)
            if word != "CONTINUE":
                return word == "PAYS"
        return False

    mean, se = (float(seen.mean()), sigma / len(seen) ** 0.5) if len(seen) else (None, None)
    share, spread = measured("registered, all") if start is None else (start, 0.5)
    p = pp.probability(share * gain, spread * gain, mean, se, complete)
    return p, f"look {done} read: {len(seen)} nights, mean {seen.mean():+.1f} bp"


ADAPTERS = {"R509": carry, "R1406": seoul}
STARTS, NOISES = (None, 0.0, 0.5, 1.0), ("parent", "forward")


def append(path: Path, bet: str, p: float, event: str, note: str, now: dt.datetime) -> str:
    used = {r["row_id"] for r in conviction.read_csv(path)}
    rid = next(f"F{i}" for i in IDS if f"F{i}" not in used)
    ends = path.read_bytes().endswith(b"\n")
    with path.open("a", newline="", encoding="utf-8") as f:
        if not ends:
            f.write("\n")
        csv.writer(f, lineterminator="\n").writerow(
            [rid, "forecast", f"R945-{bet}", now.strftime("%Y-%m-%dT%H:%MZ"), event, f"{p:.2f}",
             "scripts/update_conviction.py", "", note])
    return rid


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="append the rows that moved")
    ap.add_argument("--range", action="store_true", help="also print the lowest and highest over other assumptions")
    a = ap.parse_args(argv)
    lane = conviction.LANE
    bets = conviction.read_csv(lane / "bets.csv")
    forecasts = conviction.read_csv(FORECASTS)
    read = {r["bet"] for r in conviction.read_csv(lane / "reads.csv")} if (lane / "reads.csv").exists() else set()
    latest = conviction.probabilities(bets, forecasts, {})
    by_row = {r["row_id"]: r for r in forecasts}
    for b in bets:
        bet = b["bet"]
        if bet not in ADAPTERS or bet in read:
            continue
        p, note = ADAPTERS[bet]()
        if p is None:
            print(f"{bet}: {note}")
            continue
        p0, was = latest[bet]
        moved = abs(round(p, 2) - was) >= MOVE - 1e-9
        print(f"{bet}: frozen {p0:.2f}, latest {was:.2f}, computed {p:.2f} ({note}){'' if moved else ' -> unchanged'}")
        if a.range:
            every = [ADAPTERS[bet](start, noise)[0] for start in STARTS for noise in NOISES]
            print(f"  other assumptions: {min(every):.2f} to {max(every):.2f}")
        if moved and a.write:
            event = by_row[b["forecast_row"]]["event"].split(" (update")[0] + " (updated)"
            print("  appended", append(FORECASTS, bet, p, event, note, dt.datetime.now(dt.UTC)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
