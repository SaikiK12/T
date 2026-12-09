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

census = Path(sys.argv[1])
lists = json.load(open(sys.argv[2]))
rows = list(csv.DictReader(open(census)))
meta = {m["address"].lower(): m for k in lists for m in lists[k]}
stable_names = {m["name"].lower() for m in meta.values() if "stables" in (m.get("categoryIds") or [])}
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


out = []
for r in rows:
    m = meta.get(r["market"])
    if m:
        cls = "stable" if "stables" in (m.get("categoryIds") or []) and not NONUSD.search(m["name"]) else "other"
        asset = m["name"]
    else:
        asset = asset_of(r["pt_symbol"] or "")
        if not r["pt_symbol"]:
            cls = "unclassed"
        elif NONUSD.search(asset):
            cls = "other"
        elif asset.lower() in stable_names or PAT.search(asset):
            cls = "stable"
        else:
            cls = "other"
    r["class"], r["asset"], r["exp_year"] = cls, asset, expiry_year(r)
    out.append(r)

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
