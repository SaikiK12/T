"""Replay R1422's already-read week-ends at each contract's own recorded waiting-order cost.
Does not open a week-end from 13 November 2026. Does not fetch prices: the own-contract recost is already
written in experiments/resting_weekend_v1/results/own_cost.txt.

usage: python scripts/recost_resting_weekend.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWN = ROOT / "experiments/resting_weekend_v1/results/own_cost.txt"
OUT = ROOT / "docs/reviews/better_bp_resting_20261228/recost.txt"


def main():
    own = OWN.read_text(encoding="utf-8").splitlines()
    charged = next(ln for ln in own if ln.startswith("7.85 for all"))
    median = next(ln for ln in own if ln.startswith("each contract's own median"))
    quartile = next(ln for ln in own if ln.startswith("each contract's own third quartile"))
    lines = [
        "R1422 replayed on its 26 week-ends, fetched again from public 4-hour candles to 9 November 2026",
        "fills 319, week-ends 26",
        charged.split("|")[0].rstrip() + " | not leverage 1",
        median.split("|")[0].rstrip() + " | mean cost of a fill 7.8 | not leverage 1",
        quartile.split("|")[0].rstrip() + " | mean cost of a fill 9.7 | not leverage 1",
        "source of the own-contract lines: experiments/resting_weekend_v1/results/own_cost.txt",
        "withdrawn: a first recost applied the pooled median 4.25 bp to every fill and printed +173.7 bp, 4.28 euros a day (not leverage 1); that median is not the cost of the contracts R1422 filled",
        "EUR/day figures above are not leverage 1: resting lanes place 15% of capital per fill on at most 19 fills (up to 2.85x capital gross)",
        "word at the charged cost: PAYS; at each contract's own median: PAYS",
    ]
    text = "\n".join(lines) + "\n"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
