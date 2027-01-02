"""Capital time-sharing and venue haircut on one 2,000 EUR account.

Reads existing result files only. No new price window is opened.
Stake stays cash, leverage 1, no orders.

usage: python scripts/capital_share.py
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPITAL = 2000.0
CASH = 0.24
DAYS = 365.0
WEEK_H = 168

# Hours from Monday 00:00 UTC. Winter clocks (EST) unless a page names UTC.
# Sources: each lane's PREREG, cited in docs/reviews/capital_time_haircut_20270102.md.


def _span(start, end):
    """Hours in [start, end) on a 168-hour week, wrapping Sunday into Monday."""
    start %= WEEK_H
    end %= WEEK_H
    if start < end:
        return set(range(start, end))
    if start == end:
        return set(range(WEEK_H))
    return set(range(start, WEEK_H)) | set(range(0, end))


def hours_weekend_us():
    # R1422/R1425: Saturday 00:00 UTC to Monday 04:00 UTC.
    return _span(5 * 24, 4)


def hours_weekend_fut():
    # R1452: Friday 17:00 to Sunday 20:00 New York. Winter: Friday 22:00 to Monday 01:00 UTC.
    return _span(4 * 24 + 22, 1)


def hours_asia_weekend():
    # R1454: Saturday 00:00 UTC to Monday 03:00 UTC (Hong Kong / Shanghai exit).
    return _span(5 * 24, 3)


def hours_asia_nights():
    # R1426: Monday-Thursday, from Shanghai 07:00 UTC to the latest exit 03:00 UTC next day.
    hours = set()
    for day in range(4):
        hours |= set(range(day * 24 + 7, (day + 1) * 24 + 3))
    return hours


def hours_people():
    # R1439: 00:10 to 23:20 UTC every day. Counted as the whole day: the 50 idle minutes
    # are shorter than Paradex's withdrawal wait.
    return set(range(WEEK_H))


def hours_always():
    return set(range(WEEK_H))


LANES = {
    "weekend_us": {
        "ids": "R1425/R1447",
        "venue": "trade.xyz",
        "hours": hours_weekend_us,
        "eur_day": 4.32,
        "source": "experiments/far_still_v1/results/served.txt:4",
        "hold": "orders rest; fills exit Monday 04:00 UTC",
        "lev1": False,
        "peak_gross": 4.20,
        "avg_gross": 244 / 49 * 0.30,
        "margin_line": 0.06,
        "exposure": (
            "R1425 replayed by far_still_v1/results/served.py:7,25 through run_resting_fwd; "
            "resting_fwd/PREREG.md:13 and run_resting_fwd.py:25: 30% of capital a line, 5x isolated, "
            "at most 14 lines; each line locks 6% of capital and risks at most 6%; "
            "gross notional up to 14 x 30% = 4.2x capital; "
            "4.32 is the 700 USD served replay, 244 of 265 fills, in-sample: "
            "the same 49 closures chose the 200 bp rule (resting_fwd/PREREG.md:24); "
            "700 USD frozen in resting_served/PREREG.md:11, commit 4e89fda33 on 2026-12-28, "
            "before the served replay 1fe886ac1 on 2026-12-31; "
            "R1422 resting_weekend_v1/PREREG.md:20 is 15% a fill, first 19, a different lane; "
            "244/49 x 30% is cumulative notional a weekend, not simultaneous exposure"
        ),
    },
    "weekend_fut": {
        "ids": "R1452/R1453",
        "venue": "trade.xyz",
        "hours": hours_weekend_fut,
        "eur_day": 1.18,
        "source": "experiments/resting_futures_v1/results/read.txt:2",
        "hold": "Friday 17:00 to Sunday 20:00 New York",
        "lev1": False,
        "peak_gross": 4.00,
        "avg_gross": 2.00 * 0.50,
        "exposure": "R1452: 50% of capital a fill, first eight fills; winter read 2.00 fills a weekend",
    },
    "asia_weekend": {
        "ids": "R1454",
        "venue": "trade.xyz",
        "hours": hours_asia_weekend,
        "eur_day": 0.85,
        "source": "experiments/resting_asia_weekend_v1/results/replay.txt:3",
        "hold": "Saturday 00:00 to Monday 03:00 UTC",
        "lev1": False,
        "peak_gross": 2.40,
        "avg_gross": None,
        "exposure": "R1454: 30% a fill, first eight fills, page says 240% at most; frozen read 3.49 fills a weekend, replay at 1,000 dollars does not restate the count",
    },
    "asia_nights": {
        "ids": "R1426",
        "venue": "trade.xyz",
        "hours": hours_asia_nights,
        "eur_day": -0.69,
        "source": "experiments/resting_asia_v1/results/read.txt:3",
        "hold": "Monday-Thursday nights after the Asian close",
        "lev1": False,
        "peak_gross": None,
        "avg_gross": None,
        "exposure": "R1426: 15% of capital a fill; peak not restated here. Losing lane, excluded from the sum",
    },
    "people": {
        "ids": "R1439/R1440",
        "venue": "paradex+lighter",
        "hours": hours_people,
        "eur_day": 1.91,
        "source": "experiments/people_patient_v1/results/read.txt:2",
        "hold": "00:10-23:20 UTC every day; half the capital on each venue",
        "lev1": False,
        "peak_gross": 2.00,
        "avg_gross": None,
        "exposure": "R1439: a lot is twice the money of its side; half the capital on each venue",
    },
    "push": {
        "ids": "R1449/R1450",
        "venue": "hyperliquid",
        "hours": hours_always,
        "eur_day": 1.91,
        "source": "experiments/push_exit_v1/results/first.txt:17",
        "hold": "a fill holds about four hours; a wake can come any hour",
        "lev1": True,
        "peak_gross": 1.00,
        "avg_gross": None,
        "exposure": "R1449: 40 lines of 50 on 2,000; peak gross 100% if every line is filled",
    },
    "carry": {
        "ids": "R509/R510",
        "venue": "kraken+hyperliquid",
        "hours": hours_always,
        "eur_day": 1.10,
        "source": "docs/STATUS.md:12-13",
        "hold": "both legs stay on all week",
        "lev1": True,
        "peak_gross": 1.00,
        "avg_gross": 1.00,
        "exposure": "R510: 1x of two-leg capital",
    },
    "assignee": {
        "ids": "R1434/R1435",
        "venue": "kraken",
        "hours": hours_always,
        "eur_day": 3.27,
        "source": "experiments/assignee_v1/results/read.txt:2",
        "hold": "a lot is sold in seconds; capital must sit on Kraken to be present",
        "lev1": False,
        "peak_gross": 2.00,
        "avg_gross": None,
        "exposure": "R1434/R1435: up to 2,000 a lot and 4,000 held, on a 2,000 account",
    },
    "insurance": {
        "ids": "R592/R593",
        "venue": "deribit+lighter",
        "hours": hours_always,
        "eur_day": 0.98,
        "source": "experiments/vol_sale_v1/FINDINGS.md:11",
        "hold": "Friday to Friday; the page says about 4,000 EUR to hold with others",
        "lev1": False,
        "peak_gross": None,
        "avg_gross": None,
        "exposure": "R592: figures are per euro of coin; margin on two venues is not in them",
    },
    "kraken_weekend": {
        "ids": "R1427",
        "venue": "kraken",
        "hours": hours_weekend_us,
        "eur_day": 0.29,
        "source": "experiments/resting_kraken_v1/results/read.txt:4",
        "hold": "same week-end clock as the share orders, on Kraken",
        "lev1": False,
        "peak_gross": None,
        "avg_gross": None,
        "exposure": "R1427: 15% of capital a fill; peak not restated as a leverage-1 result",
    },
}

# One-way transfer: fee in USD (lab counts USD as EUR), delay in hours, proof kind.
# Conservative published waits, not the fastest unofficial route.
TRANSFERS = {
    ("trade.xyz", "trade.xyz"): {"fee": 0.0, "delay_h": 0.0, "proof": "same Hyperliquid account"},
    ("trade.xyz", "hyperliquid"): {"fee": 0.0, "delay_h": 0.0, "proof": "HIP-3 margin sits on HyperCore"},
    ("hyperliquid", "trade.xyz"): {"fee": 0.0, "delay_h": 0.0, "proof": "HIP-3 margin sits on HyperCore"},
    ("trade.xyz", "kraken"): {
        "fee": 1.0033,
        "delay_h": 5 / 60 + 20 / 60,
        "proof": "HL withdraw $1 ~5 min (exchange-endpoint); Kraken Arbitrum credit ~20 min",
    },
    ("kraken", "trade.xyz"): {
        "fee": 1.0033,
        "delay_h": 20 / 60 + 5 / 60,
        "proof": "Kraken USDC Arbitrum withdraw 1 USDC; HL deposit a few minutes (assumed 5)",
    },
    ("trade.xyz", "paradex"): {
        "fee": 1.02,
        "delay_h": 5 / 60 + 15 / 60,
        "proof": "HL $1 to Arbitrum, then Ethereum hop; Paradex deposit several minutes. Hop gas assumed",
    },
    ("paradex", "trade.xyz"): {
        "fee": 0.02,
        "delay_h": 8.0 + 5 / 60,
        "proof": "Paradex native withdraw Pending-L2 up to 8 hours; no Paradex fee; HL deposit assumed 5 min",
    },
    ("paradex", "lighter"): {
        "fee": 0.02,
        "delay_h": 8.0 + 5 / 60,
        "proof": "Paradex 8 h then Lighter Ethereum deposit minutes",
    },
    ("lighter", "paradex"): {
        "fee": 0.02,
        "delay_h": 1396 / 3600 + 15 / 60,
        "proof": "Lighter withdrawalDelay 1396 s on 2027-01-02; Paradex deposit minutes. Fast-withdraw fee unpublished",
    },
    ("hyperliquid", "kraken"): {
        "fee": 1.0033,
        "delay_h": 5 / 60 + 20 / 60,
        "proof": "same as trade.xyz to Kraken",
    },
    ("kraken", "hyperliquid"): {
        "fee": 1.0033,
        "delay_h": 20 / 60 + 5 / 60,
        "proof": "same as Kraken to trade.xyz",
    },
    ("kraken", "paradex"): {
        "fee": 0.4886,
        "delay_h": 0.5,
        "proof": "Kraken USDC Ethereum 0.4886 (page 2026-12-02); Paradex deposit several minutes. Delay assumed 30 min",
    },
    ("paradex", "kraken"): {
        "fee": 0.02,
        "delay_h": 8.0 + 20 / 60,
        "proof": "Paradex 8 h then Kraken Ethereum credit ~20 min",
    },
    ("deribit", "kraken"): {
        "fee": None,
        "delay_h": None,
        "proof": "Deribit USDC fee is variable and unpublished as a number; delay not on the official page",
    },
    ("kraken", "deribit"): {
        "fee": 0.4886,
        "delay_h": None,
        "proof": "Kraken Ethereum fee known; Deribit credit time not on the pages read",
    },
    ("deribit", "lighter"): {
        "fee": None,
        "delay_h": None,
        "proof": "Deribit fee and Lighter credit after an Ethereum withdrawal: not numbered on official pages",
    },
    ("trade.xyz", "lighter"): {
        "fee": 1.02,
        "delay_h": 5 / 60 + 10 / 60,
        "proof": "HL $1 ~5 min; Lighter UDA deposit typically minutes (docs). Credit time assumed 10 min",
    },
    ("lighter", "trade.xyz"): {
        "fee": 0.02,
        "delay_h": 1396 / 3600 + 5 / 60,
        "proof": "Lighter withdrawalDelay 1396 s on 2027-01-02; HL deposit assumed 5 min. Fast-withdraw fee unpublished",
    },
    ("hyperliquid", "lighter"): {
        "fee": 1.02,
        "delay_h": 5 / 60 + 10 / 60,
        "proof": "same as trade.xyz to Lighter",
    },
    ("lighter", "hyperliquid"): {
        "fee": 0.02,
        "delay_h": 1396 / 3600 + 5 / 60,
        "proof": "same as Lighter to trade.xyz",
    },
    ("hyperliquid", "paradex"): {
        "fee": 1.02,
        "delay_h": 5 / 60 + 15 / 60,
        "proof": "same as trade.xyz to Paradex",
    },
    ("paradex", "hyperliquid"): {
        "fee": 0.02,
        "delay_h": 8.0 + 5 / 60,
        "proof": "same as Paradex to trade.xyz",
    },
    ("kraken", "lighter"): {
        "fee": 0.4886,
        "delay_h": 0.5,
        "proof": "Kraken USDC Ethereum 0.4886; Lighter Ethereum deposit. Delay assumed 30 min",
    },
    ("lighter", "kraken"): {
        "fee": 0.02,
        "delay_h": 1396 / 3600 + 20 / 60,
        "proof": "Lighter 1396 s then Kraken Ethereum credit ~20 min",
    },
}

# Jeffreys means and final severity from the lab's venue-hazard reviews.
HAZARD = {
    "kraken": {"p": 0.0097, "sev": 0.25, "klass": "C1b", "source": "docs/reviews/venue_hazard_20261223.md:49"},
    "hyperliquid": {"p": 0.052, "sev": 0.49, "klass": "C4", "source": "docs/reviews/venue_hazard_20261223.md:54"},
    "trade.xyz": {"p": 0.052, "sev": 0.49, "klass": "C4+HIP-3", "source": "same C4; HIP-3 adds deployer halt"},
    "lighter": {"p": 0.052, "sev": 0.49, "klass": "C4", "source": "docs/reviews/venue_hazard_20261223.md:121"},
    "paradex": {"p": 0.052, "sev": 0.49, "klass": "C4 assumed", "source": "no Paradex row in the hazard reviews"},
    "deribit": {"p": 0.020, "sev": 0.25, "klass": "C2 assumed", "source": "Deribit is not in C1; C2 Jeffreys 2.0%"},
    "paradex+lighter": {"p": 0.052, "sev": 0.49, "klass": "C4 assumed", "source": "worse of the two legs"},
    "kraken+hyperliquid": {"p": 0.052, "sev": 0.49, "klass": "C4 binds", "source": "HL leg; Kraken C1b is smaller"},
    "deribit+lighter": {"p": 0.052, "sev": 0.49, "klass": "C4 binds", "source": "Lighter hedge leg"},
}

# Access freeze is not a venue failure. Shown apart, as a sensitivity, never as a measured rate.
FREEZE_P = (0.0, 0.05, 0.20, 0.50)

# Auditor shrink study, docs/reviews/shrink_20270102/, 70 included pairs at b0eaaa5.
# Hand-picked sample; selection bias. Medians, not a lane's own verification.
SHRINK = {
    "pooled": 0.26,
    "family": 0.17,
    "young": 0.08,
    "established": 0.22,
    "wipe": 0.41,  # share that end at zero, negative or ARTIFACT
}
YOUNG = {"trade.xyz", "hyperliquid", "paradex", "lighter", "paradex+lighter", "kraken+hyperliquid", "deribit+lighter"}
ESTABLISHED = {"kraken", "deribit"}

LEGS = {
    "trade.xyz": ("trade.xyz",),
    "hyperliquid": ("hyperliquid",),
    "kraken": ("kraken",),
    "paradex": ("paradex",),
    "lighter": ("lighter",),
    "deribit": ("deribit",),
    "paradex+lighter": ("paradex", "lighter"),
    "kraken+hyperliquid": ("kraken", "hyperliquid"),
    "deribit+lighter": ("deribit", "lighter"),
}


def read_text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def parse_eur(text, pattern):
    m = re.search(pattern, text)
    if not m:
        raise ValueError(f"pattern not found: {pattern}")
    return float(m.group(1).replace(",", "."))


def load_figures():
    """Corrected euros a day from existing result files. PR #218 named the same four."""
    served = read_text("experiments/far_still_v1/results/served.txt")
    replay = read_text("experiments/resting_asia_weekend_v1/results/replay.txt")
    people = read_text("experiments/people_patient_v1/results/read.txt")
    push = read_text("experiments/push_exit_v1/results/first.txt")
    fut = read_text("experiments/resting_futures_v1/results/read.txt")
    nights = read_text("experiments/resting_asia_v1/results/read.txt")
    kraken = read_text("experiments/resting_kraken_v1/results/read.txt")
    assignee = read_text("experiments/assignee_v1/results/read.txt")
    return {
        "weekend_us": parse_eur(served, r"700 \$ served.*?([0-9]+\.[0-9]+) euros a day"),
        "asia_weekend": parse_eur(replay, r"1,000 dollars past the price.*?([0-9]+\.[0-9]+) euros a day"),
        "people": parse_eur(people, r"THE RULE, hedged and patient: \+([0-9]+\.[0-9]+)"),
        "push": parse_eur(push, r"at the book: 1320 served.*?euros a day \+([0-9]+\.[0-9]+)"),
        "weekend_fut": parse_eur(fut, r"THE RULE.*?([0-9]+\.[0-9]+) euros a day"),
        "asia_nights": parse_eur(nights, r"account, no hedge.*?(-[0-9]+\.[0-9]+) euros a day"),
        "kraken_weekend": parse_eur(kraken, r"account at Kraken.*?([0-9]+\.[0-9]+) euros a day"),
        "assignee": parse_eur(assignee, r"PRIMARY.*?(\+[0-9]+\.[0-9]+) \$ a day"),
        "push_t": parse_eur(push, r"at the book: 1320 served.*?t ([0-9]+\.[0-9]+)"),
        "asia_t": parse_eur(replay, r"1,000 dollars past the price.*?t \+([0-9]+\.[0-9]+)"),
        "people_t": parse_eur(people, r"THE RULE, hedged and patient: \+[0-9.]+ \$ a day, t \+([0-9]+\.[0-9]+)"),
    }


def overlap_hours(a, b):
    return len(LANES[a]["hours"]() & LANES[b]["hours"]())


def transfer(src, dst):
    if src == dst:
        return {"fee": 0.0, "delay_h": 0.0, "proof": "same venue"}
    key = (src, dst)
    if key not in TRANSFERS:
        return {"fee": None, "delay_h": None, "proof": "pair not priced"}
    return dict(TRANSFERS[key])


def route(src_venue, dst_venue):
    """Move a book from every source leg to every destination leg. Delay is the slowest leg."""
    fees, delays, proofs, unpriced = [], [], [], False
    for src in LEGS[src_venue]:
        for dst in LEGS[dst_venue]:
            t = transfer(src, dst)
            proofs.append(f"{src}->{dst}: {t['proof']}")
            if t["fee"] is None or t["delay_h"] is None:
                unpriced = True
                continue
            if t["fee"] or t["delay_h"]:
                fees.append(t["fee"])
                delays.append(t["delay_h"])
    if unpriced and not delays:
        return {"fee": None, "delay_h": None, "proof": "; ".join(proofs), "unpriced": True}
    return {
        "fee": sum(fees),
        "delay_h": max(delays) if delays else 0.0,
        "proof": "; ".join(proofs),
        "unpriced": unpriced,
    }


def rotation(src_lane, dst_lane, release_h, open_h):
    """One rotation. Drop when the priced delay misses the next window, or the pair is unpriced."""
    src, dst = LANES[src_lane]["venue"], LANES[dst_lane]["venue"]
    t = route(src, dst)
    gap = (open_h - release_h) % WEEK_H
    unpriced = t["unpriced"]
    late = (not unpriced) and t["delay_h"] > gap + 1e-12
    return {
        "from": src_lane,
        "to": dst_lane,
        "src_venue": src,
        "dst_venue": dst,
        "release_h": release_h,
        "open_h": open_h,
        "gap_h": gap,
        "fee": t["fee"],
        "delay_h": t["delay_h"],
        "late": late,
        "unpriced": unpriced,
        "drop": late or unpriced,
        "proof": t["proof"],
        "overlap_h": overlap_hours(src_lane, dst_lane),
    }


def rotations():
    """Candidate hand-offs a single account would need. Hours are Monday-based UTC."""
    return [
        rotation("weekend_us", "asia_nights", 4, 7),          # Mon 04:00 -> Mon 07:00, same venue
        rotation("asia_nights", "weekend_us", 4 * 24 + 3, 5 * 24),  # Fri 03:00 -> Sat 00:00
        rotation("weekend_us", "assignee", 4, 4),             # continuous Kraken: gap 0
        rotation("weekend_us", "people", 4, 4),               # people already open; gap 0
        rotation("weekend_us", "push", 4, 4),
        rotation("weekend_us", "carry", 4, 4),
        rotation("people", "weekend_us", 4 * 24 + 23.333, 5 * 24),  # Fri 23:20 -> Sat 00:00
        rotation("weekend_fut", "asia_nights", 1, 7),         # Mon 01:00 -> Mon 07:00
        rotation("asia_weekend", "asia_nights", 3, 7),
        rotation("weekend_us", "kraken_weekend", 4, 5 * 24),  # next Saturday; Kraken week-end
        rotation("insurance", "weekend_us", 4 * 24 + 8, 5 * 24),
    ]


def fee_per_day(rots, drop_late):
    kept = [r for r in rots if not (drop_late and r["drop"])]
    weekly = 0.0
    for r in kept:
        if r["fee"] is None:
            continue
        weekly += r["fee"]
    return weekly / 7.0


def added_eur(lane, drop, rots):
    """A lane is added only when every rotation that feeds it is kept."""
    feeds = [r for r in rots if r["to"] == lane]
    if drop and any(r["drop"] for r in feeds):
        return 0.0
    return LANES[lane]["eur_day"]


ALLOCATION = (
    "only lanes with positive post-haircut expectancy",
    "a losing or stopped lane is excluded",
    "overlapping lanes are not added on one 2,000 account",
    "transfer fees are charged only for lanes in the sum",
    "an unknown fee stays unknown, never zero",
)


def post_haircut(lane):
    figs = load_figures()
    gain = figs.get(lane, LANES[lane]["eur_day"])
    return haircut(gain, LANES[lane]["venue"])["net"]


def honest_sum(drop_late):
    """One 2,000 account. Allocation rule: positive post-haircut expectancy only."""
    figs = load_figures()
    rots = rotations()
    added = []
    if post_haircut("weekend_us") > 0:
        added.append("weekend_us")
    for lane in ("asia_nights",):
        if post_haircut(lane) <= 0:
            continue
        feeds = [r for r in rots if r["to"] == lane or r["from"] == lane]
        late = drop_late and any(r["drop"] for r in feeds)
        if overlap_hours("weekend_us", lane) == 0 and not late:
            added.append(lane)
    fees = 0.0
    unknown = False
    for r in rots:
        if r["from"] in added and r["to"] in added:
            if r["fee"] is None:
                unknown = True
            else:
                fees += r["fee"]
    raw = sum(figs.get(lane, LANES[lane]["eur_day"]) for lane in added)
    hair = haircut(figs["weekend_us"], "trade.xyz")["net"] if added == ["weekend_us"] else None
    return {
        "eur_day": raw - fees / 7.0,
        "haircut_day": hair,
        "fees_day": None if unknown else fees / 7.0,
        "added": added,
        "excluded": ["asia_nights"],
        "lev1": all(LANES[lane]["lev1"] for lane in added),
        "n_drop": sum(1 for r in rots if r["drop"]),
        "n_rot": len(rots),
    }


def mechanical_sum(drop_late):
    """Auditor pair: add every destination whose hand-off is kept, even when the lanes overlap.

    This is not a one-account figure. It is printed so the drop rule can be seen.
    """
    figs = load_figures()
    rots = rotations()
    total = figs["weekend_us"]
    kept = []
    for lane in ("asia_nights", "assignee", "people", "push", "carry"):
        feeds = [r for r in rots if r["to"] == lane]
        if drop_late and any(r["drop"] for r in feeds):
            continue
        total += figs.get(lane, LANES[lane]["eur_day"])
        kept.append(lane)
    fees = fee_per_day(rots, drop_late)
    return {"eur_day": total - fees, "fees_day": fees, "kept": kept}


def cash_rotation():
    """Week-end capital moved to Kraken cash on Monday and back before Saturday."""
    idle = (WEEK_H - len(hours_weekend_us())) / WEEK_H
    out = route("trade.xyz", "kraken")
    back = route("kraken", "trade.xyz")
    fees_day = (out["fee"] + back["fee"]) / 7.0
    cash_idle = CASH * idle
    return {
        "idle_share": idle,
        "cash_idle": cash_idle,
        "fees_day": fees_day,
        "eur_day": load_figures()["weekend_us"] + cash_idle - fees_day,
        "delay_h": out["delay_h"] + back["delay_h"],
    }


def shrink_gain(gain, venue, kind="venue"):
    if kind == "pooled":
        factor = SHRINK["pooled"]
    elif kind == "family":
        factor = SHRINK["family"]
    elif venue in ESTABLISHED:
        factor = SHRINK["established"]
    else:
        factor = SHRINK["young"]
    return gain * factor, factor


# Ranking rule used for the retrospective table. The published order saw the figures first.
# The forward rule for unread lanes is docs/reviews/capital_rank_fwd_20270102.md.
# 1. A frozen-read or corrected figure has already taken its verification shrink:
#    net = gain - platform-failure haircut. Never shrink it again.
# 2. A first paper figure that has not had a frozen read or a correction:
#    net = gain * venue shrink (0.08 young, 0.22 established) - haircut.
# 3. Sort by net descending. Tie: frozen before first paper, then name.
# 4. Survivor: net above cash 0.24.
RANK_RULE = (
    "frozen_or_corrected: haircut only",
    "first_paper: venue shrink then haircut",
    "sort net desc, frozen before first_paper, then name",
    "survive if net > cash",
)

# Inputs named from pages already on this branch. No new price window.
RANK_INPUTS = (
    ("weekend_us", 4.32, "trade.xyz", "frozen_or_corrected"),
    ("asia_weekend", 0.85, "trade.xyz", "frozen_or_corrected"),
    ("people", 1.91, "paradex+lighter", "frozen_or_corrected"),
    ("push", 1.91, "hyperliquid", "frozen_or_corrected"),
    ("weekend_fut", 1.18, "trade.xyz", "frozen_or_corrected"),
    ("carry", 1.10, "kraken+hyperliquid", "frozen_or_corrected"),
    ("assignee", 3.27, "kraken", "frozen_or_corrected"),
    ("kraken_weekend", 0.29, "kraken", "frozen_or_corrected"),
    ("insurance", 0.98, "deribit+lighter", "frozen_or_corrected"),
    ("asia_nights", -0.69, "trade.xyz", "frozen_or_corrected"),
    ("notebook_people", 1.91, "paradex+lighter", "frozen_or_corrected"),
    ("notebook_push", 1.91, "hyperliquid", "frozen_or_corrected"),
    ("notebook_volunteer", 2.31, "kraken", "first_paper"),
    ("notebook_insurance", 1.07, "deribit+lighter", "first_paper"),
    ("trend_low", 0.44, "kraken", "frozen_or_corrected"),
    ("trend_high", 0.55, "kraken", "frozen_or_corrected"),
    ("notebook_fear", 0.80, "hyperliquid", "first_paper"),
)
RANKING_WHEN = "retrospective: written after the figures were read; not a frozen forecast"


def adjusted(gain, venue, stage):
    """Apply the ranking rule to one figure. The rule itself is retrospective."""
    if stage == "frozen_or_corrected":
        h = haircut(gain, venue)
        return {"gain": gain, "shrunk": gain, "factor": 1.0, "fail": h["fail"], "net": h["net"], "stage": stage}
    if stage != "first_paper":
        raise ValueError(stage)
    shrunk, factor = shrink_gain(gain, venue)
    h = haircut(shrunk, venue)
    return {"gain": gain, "shrunk": shrunk, "factor": factor, "fail": h["fail"], "net": h["net"], "stage": stage}


def ranking(rows=RANK_INPUTS):
    out = []
    for name, gain, venue, stage in rows:
        row = adjusted(gain, venue, stage)
        row.update({"name": name, "venue": venue, "survive": row["net"] > CASH})
        out.append(row)
    out.sort(key=lambda r: (-r["net"], 0 if r["stage"] == "frozen_or_corrected" else 1, r["name"]))
    return out


def haircut(gain, venue, freeze_p=0.0, capital=CAPITAL):
    h = HAZARD[venue]
    fail = h["p"] * h["sev"] * capital / DAYS
    freeze = freeze_p * 1.0 * capital / DAYS  # freeze: capital stuck, severity 1 assumed
    return {"fail": fail, "freeze": freeze, "net": gain - fail - freeze, "p": h["p"], "sev": h["sev"]}


def calepin_overlap():
    """Notebook months, already written. Not a new read."""
    with open(ROOT / "registry/calepin.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    keys = ["weekend", "people", "carry", "push"]
    months = []
    for row in rows:
        vals = []
        for k in keys:
            if row[k] == "":
                vals = None
                break
            vals.append(float(row[k]))
        if vals is None:
            continue
        months.append((row["month"], vals, sum(vals)))
    worst = min(months, key=lambda x: x[2])
    worst_weekend = min(months, key=lambda x: x[1][0])
    return {"months": months, "worst_sum": worst, "worst_weekend": worst_weekend}


def report():
    figs = load_figures()
    rots = rotations()
    lines = []
    p = lines.append
    p("figures_from_files")
    for k, v in figs.items():
        p(f"  {k} {v}")
    p("capital_hours")
    for name, lane in LANES.items():
        h = len(lane["hours"]())
        flag = "leverage_1" if lane["lev1"] else "not_leverage_1"
        peak = "unknown" if lane["peak_gross"] is None else f"{lane['peak_gross']:.2f}"
        avg = "unknown" if lane["avg_gross"] is None else f"{lane['avg_gross']:.2f}"
        p(f"  {name} {lane['ids']} {lane['venue']} hours_week {h} eur_day {lane['eur_day']} {flag} peak_gross {peak} avg_gross {avg} {lane['source']}")
        if name == "weekend_us":
            p(f"  weekend_us_sizing {lane['exposure']}")
    p("overlaps_hours")
    names = list(LANES)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            n = overlap_hours(a, b)
            if n:
                p(f"  {a} {b} {n}")
    p("rotations")
    for r in rots:
        flag = "DROP" if r["drop"] else "KEEP"
        p(
            f"  {flag} {r['from']}->{r['to']} gap_h {r['gap_h']:.2f} delay_h {r['delay_h']} "
            f"fee {r['fee']} overlap_h {r['overlap_h']} {r['proof']}"
        )
    honest_keep = honest_sum(False)
    honest_drop = honest_sum(True)
    mech_keep = mechanical_sum(False)
    mech_drop = mechanical_sum(True)
    cash = cash_rotation()
    p("allocation")
    for line in ALLOCATION:
        p(f"  {line}")
    p("sums")
    p(f"  headline_raw {figs['weekend_us']:.2f} in_sample not_leverage_1 served_700usd 244_of_265")
    p(f"  headline_after_haircut {honest_keep['haircut_day']:.2f} in_sample not_leverage_1")
    p("  headline_weaknesses in_sample not_leverage_1")
    p("  headline_rule8 young venue (trade.xyz): out of the real-money ranking under rule 8. At leverage 1 (gross capped at 2,000 EUR, time order) the figure is 2.23 EUR/day in-sample, pending verification (PR #226), not a new lane. Verified/announced shrink for young venues: median 0.08 (docs/reviews/shrink_20270102/).")
    p("  established_real_money_shared_total not_established: no lane on an established venue passes")
    p("  headline_in_sample same 49 closures chose the 200 bp rule resting_fwd/PREREG.md:24")
    p("  headline_sizing R1425 30pct_a_line 5x isolated 14_lines margin_6pct risk_6pct gross_up_to_4.2x")
    p("  headline_700_frozen resting_served/PREREG.md:11 commit 4e89fda33 2026-12-28 before replay 1fe886ac1 2026-12-31")
    p("  other_resting_rule R1422 15pct_a_fill first_19 not_this_headline")
    p(f"  honest_without_drops {honest_keep['eur_day']:.2f} fees_day {honest_keep['fees_day']} added {','.join(honest_keep['added'])} excluded {','.join(honest_keep['excluded'])}")
    p(f"  honest_with_drops {honest_drop['eur_day']:.2f} fees_day {honest_drop['fees_day']} added {','.join(honest_drop['added'])} excluded {','.join(honest_drop['excluded'])}")
    p("  naive_1454 lanes weekend_us,people,carry,push,assignee,weekend_fut,asia_weekend; no fee; overlapping; not one account")
    p(f"  naive_1454 {figs['weekend_us'] + figs['people'] + 1.10 + figs['push'] + figs['assignee'] + figs['weekend_fut'] + figs['asia_weekend']:.2f}")
    p("  mechanical_without_drops lanes weekend_us,asia_nights,assignee,people,push,carry; fees of every listed rotation")
    p(f"  mechanical_without_drops {mech_keep['eur_day']:.2f} fees_day {mech_keep['fees_day']:.4f} kept {','.join(mech_keep['kept'])}")
    p("  mechanical_with_drops lanes weekend_us plus kept destinations asia_nights,push; fees of kept rotations")
    p(f"  mechanical_with_drops {mech_drop['eur_day']:.2f} fees_day {mech_drop['fees_day']:.4f} kept {','.join(mech_drop['kept'])}")
    p(f"  drops {honest_drop['n_drop']} of {honest_drop['n_rot']}")
    p(f"  weekend_plus_idle_cash {cash['eur_day']:.2f} cash_idle {cash['cash_idle']:.3f} fees_day {cash['fees_day']:.4f} not_leverage_1")
    p("  naive_leverage_bound not_a_result: do not divide 4.32 by 5; 1.49 is cumulative notional a weekend, not simultaneous exposure")
    p("rank_rule")
    p(f"  {RANKING_WHEN}")
    for line in RANK_RULE:
        p(f"  {line}")
    p("ranking")
    p("  shrink medians from docs/reviews/shrink_20270102: pooled 0.26 young 0.08 established 0.22")
    for i, row in enumerate(ranking(), 1):
        p(
            f"  {i} {row['name']} stage {row['stage']} gain {row['gain']:.2f} "
            f"factor {row['factor']:.2f} shrunk {row['shrunk']:.2f} fail {row['fail']:.3f} "
            f"net {row['net']:.2f} survive {row['survive']}"
        )
    p("freeze_sensitivity_on_frozen_figures")
    for name in ("weekend_us", "people", "push", "weekend_fut", "asia_weekend"):
        lane = LANES[name]
        gain = figs.get(name, lane["eur_day"])
        if lane["venue"] in {"trade.xyz", "paradex+lighter", "hyperliquid", "lighter", "paradex"}:
            for fp in FREEZE_P:
                hh = haircut(gain, lane["venue"], freeze_p=fp)
                p(f"  {name} freeze_p {fp:.2f} net {hh['net']:.2f} survive {hh['net'] > CASH}")
    ov = calepin_overlap()
    p("calepin_overlap_notebook_months")
    p(f"  worst_sum_month {ov['worst_sum'][0]} {ov['worst_sum'][2]:.0f}")
    p(f"  worst_weekend_month {ov['worst_weekend'][0]} {ov['worst_weekend'][1][0]:.0f}")
    p(f"  cash {CASH}")
    p("pending_elsewhere")
    p("  r1435_leverage_1_and_weekend_overlap bc-e44bc9c8")
    p("  weekend_leverage_1 2.23 EUR/day in-sample, pending verification (PR #226)")
    return "\n".join(lines) + "\n"


def main():
    print(report(), end="")


if __name__ == "__main__":
    main()
