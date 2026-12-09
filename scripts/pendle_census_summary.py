"""Summarise the Pendle census (scripts/pendle_census.py): classes (stable or not) by the rule written in
docs/methods/pendle_pt.md before any series is read, and counts by expiry year, list and history status.
Reads no price or rate.

Usage: python scripts/pendle_census_summary.py data/pendle_census/census_YYYYMMDD.csv data/pendle_census/lists_YYYYMMDD.json
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

PAT = re.compile(r"USD|DAI|GHO|FRAX", re.I)
NONUSD = re.compile(r"EUR|CHF|GBP|JPY|SGD|CNH|XAU", re.I)  # non-dollar pegs are out (rule of 2026-12-09)
DATE = re.compile(r"(\d{1,2}[A-Z]{3}\d{4})")


def asset_of(sym):
    s = sym[3:] if sym.upper().startswith("PT-") else sym
    s = re.sub(r"^SY[- ]", "", s)  # "PT-SY USDe-…", "PT-SY-mMEV-…": the asset is after the SY prefix
    m = DATE.search(s)
    return s[: m.start()].rstrip("-") if m else s


def expiry_year(r):
    if r["list_expiry"]:
        return r["list_expiry"][:4]
    m = DATE.search(r["pt_symbol"] or "")
    return m.group(1)[-4:] if m else "?"


def class_of_name(asset, stable_names):
    """The unlisted rule on an asset name: non-dollar pegs out; a listed stables name or USD|DAI|GHO|FRAX in."""
    if NONUSD.search(asset):
        return "other"
    return "stable" if asset.lower() in stable_names or PAT.search(asset) else "other"


def classify(rows, lists):
    """Each census row gains class, asset and exp_year (the rule in docs/methods/pendle_pt.md); reads no series."""
    meta = {m["address"].lower(): m for k in lists for m in lists[k]}
    stable_names = {m["name"].lower() for m in meta.values() if "stables" in (m.get("categoryIds") or [])}
    out = []
    for r in rows:
        m = meta.get(r["market"])
        if m:
            cls = "stable" if "stables" in (m.get("categoryIds") or []) and not NONUSD.search(m["name"]) else "other"
            asset = m["name"]
        else:
            asset = asset_of(r["pt_symbol"] or "")
            cls = class_of_name(asset, stable_names) if r["pt_symbol"] else "unclassed"
        r["class"], r["asset"], r["exp_year"] = cls, asset, expiry_year(r)
        out.append(r)
    return out, meta, stable_names


def main(census, lists_path):
    out, _, _ = classify(list(csv.DictReader(open(census))), json.load(open(lists_path)))
    report(out)


def report(out):
    print("markets", len(out))
    print("by class and list:", Counter((r["class"], r["listed"] != "no") for r in out))
    print("history status by list:", Counter((r["listed"] != "no", r["hist_status"], r["hist_message"]) for r in out))
    st = [r for r in out if r["class"] == "stable"]
    print("stable: by expiry year:", sorted(Counter(r["exp_year"] for r in st).items()))
    print("stable: flagged (404) by expiry year:",
          sorted(Counter(r["exp_year"] for r in st if r["hist_status"] == "404").items()))
    print("stable flagged assets (case-folded):",
          Counter(r["asset"].lower() for r in st if r["hist_status"] == "404").most_common(40))
    print("listed stables without USD|DAI|GHO|FRAX in the name (peg not shown by the name):",
          sum(1 for r in st if r["listed"] != "no" and not PAT.search(r["asset"])))
    print("unclassed:", [(r["market"], r["hist_status"], r["hist_message"]) for r in out if r["class"] == "unclassed"])
    other_flag = Counter(r["asset"] for r in out if r["class"] == "other" and r["hist_status"] == "404")
    print("non-stable flagged assets:", other_flag.most_common(25))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
