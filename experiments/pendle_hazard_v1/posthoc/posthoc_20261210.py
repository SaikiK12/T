"""Post hoc, descriptive (after R556's one run): unjudged tokens, and each failing token's series around its failure."""
import csv, json, sys
from datetime import timedelta
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import run_pendle_hazard as h
lane = h.LANE
s = json.load(open(lane / "results/summary.json"))
for p in ("E", "A"):
    print(p, "unjudged:", s["coverage"][p]["unjudged"])
    print(p, "not dollar-scaled (par only):", s["coverage"][p]["not_dollar_scaled"])
uni = h.load_universe(lane)
rows = list(csv.DictReader(open(lane / "results/tokens.csv")))
fails = [r for r in rows if r["peak_fail_main"] == "1" or r["peak_fail_carry"] == "1"]
seen = set()
for r in fails:
    if r["address"] in seen:
        continue
    seen.add(r["address"])
    px, _ = h.parse_chart([json.loads(f.read_text()) for f in sorted((lane / "results/probe").glob(r["address"] + "_*.json"))])
    from datetime import date
    fd = date.fromisoformat(r["peak_fail_day_main"] or r["peak_fail_day_carry"])
    norm = h.peak_normalise(px, date.fromisoformat(r["listed"]))
    win = [d for d in sorted(px) if fd - timedelta(days=3) <= d <= fd + timedelta(days=30)]
    after = [px[d] for d in sorted(px) if d >= fd]
    print(f"{r['symbol']} {r['issuer']} pop {r['population']} fail {fd} listed {r['listed']} last_expiry {r['last_expiry']}: "
          f"price day-3 {px.get(fd - timedelta(days=3))}, at fail {px.get(fd)}, +30d {px.get(fd + timedelta(days=30))}, "
          f"min after {min(after):.4f}, last {after[-1]:.4f}; norm min {min(norm[d] for d in win if d in norm):.3f}; "
          f"days >= 0.90 of peak after the failure {sum(1 for d in norm if d >= fd and norm[d] >= 0.9)} of {sum(1 for d in norm if d >= fd)}")

# Added after the FINDINGS critic (item 11): where the peak was set for yUSD and vyUSD, and how long the price held it.
import statistics
for addr, name in (("0x19ebd191f7a24ece672ba13a302212b5ef7f35cb", "yUSD"), ("0x2e3c5e514eef46727de1fe44618027a9b70d92fc", "vyUSD")):
    r = next(x for x in rows if x["address"] == addr and x["population"] == "E")
    px, _ = h.parse_chart([json.loads(f.read_text()) for f in sorted((lane / "results/probe").glob(addr + "_*.json"))])
    start, fd = date.fromisoformat(r["listed"]), date.fromisoformat(r["peak_fail_day_main"])
    days = sorted(d for d in px if start <= d < fd)
    med = {d: statistics.median(px[s] for s in px if d - timedelta(days=6) <= s <= d) for d in days}
    pk = max(days, key=lambda d: med[d])
    held = sum(1 for d in days if px[d] >= 0.98 * med[pk])
    print(f"{name}: peak median {med[pk]:.4f} set {pk}; quotes before failure {len(days)}, of which >= 0.98 of peak {held}; "
          f"price 30d before failure {px.get(fd - timedelta(days=30))}")
