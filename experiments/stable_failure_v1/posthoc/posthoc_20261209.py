"""R550 post-hoc numbers asked by the FINDINGS critic (2026-12-09). Not pre-registered: descriptive, after the one run.
Reads the hashed probe and the run's coins.csv; writes nothing but its printout (posthoc_20261209.txt)."""
import csv, json, sys
from collections import defaultdict
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import run_stable_failure as sf
from scipy.stats import chi2
L = ROOT / "experiments/stable_failure_v1"
rows = list(csv.DictReader(open(L / "results/coins.csv")))
meas = [r for r in rows if r["entry"] and r["measured"] == "1"]
def garwood(k, t):
    lo = 0 if k == 0 else chi2.ppf(.025, 2 * k) / 2 / t
    return lo, chi2.ppf(.975, 2 * k + 2) / 2 / t
def agg(rs, rd):
    y = sum(float(r[f"years_{rd}"]) for r in rs); k = sum(int(r[f"fail_{rd}"]) for r in rs)
    lo, hi = garwood(k, y)
    return f"{k}/{y:.2f} = {k / y:.2%} (Poisson {lo:.1%}-{hi:.1%}, {len(rs)} coins)"
book = [r for r in meas if r["book"] == "1"]
extra = [r for r in meas if r["id"] in ("268", "286")]
print("1. Book with the two prefixed addresses (YU 268 ethereum:, USDG 286 ink:):")
for rd in ("main", "carry"):
    print(f"   {rd}: {agg(book + extra, rd)}   (frozen: {agg(book, rd)})")
print("   YU alone added:", {rd: agg(book + [r for r in extra if r['id'] == '268'], rd) for rd in ('main', 'carry')})
print("2. By first quote (book):")
for rd in ("main", "carry"):
    print(f"   {rd}: before 2024 {agg([r for r in book if r['first_quote'] < '2024-01-01'], rd)}; "
          f"2024 on {agg([r for r in book if r['first_quote'] >= '2024-01-01'], rd)}")
print("   all coins by first quote:")
for rd in ("main", "carry"):
    print(f"   {rd}: before 2024 {agg([r for r in meas if r['first_quote'] < '2024-01-01'], rd)}; "
          f"2024 on {agg([r for r in meas if r['first_quote'] >= '2024-01-01'], rd)}")
print("3. All coins without UST (id 3):", agg([r for r in meas if r["id"] != "3"], "main"))
sp = [r for r in meas if r["fail_main"] == "1" and r["fail_day_main"] == r["last_quote"]]
print("4. Single-print quote-stop failures (main):", [(r["symbol"], r["id"], r["fail_day_main"]) for r in sp])
nosp = [dict(r, fail_main="0") if r in sp else r for r in meas]
print("   all coins, main, without them as failures:", agg(nosp, "main"))
by = defaultdict(lambda: [0.0, 0])
for r in csv.DictReader(open(L / "results/by_year.csv")):
    by[r["year"]] = [float(r["coin_years"]), int(r["failures_main"])]
tot_y, tot_k = sum(v[0] for v in by.values()), sum(v[1] for v in by.values())
loo = {y: (tot_k - v[1]) / (tot_y - v[0]) for y, v in by.items() if v[0] > 1}
print("5. All coins, main, leave one year out:", {y: f"{x:.1%}" for y, x in sorted(loo.items())})
pre = sum((min(date(2020, 12, 30), date.fromisoformat(r["exit_main"])) - date.fromisoformat(r["entry"])).days
          for r in meas if r["entry"] < "2020-12-30") / 365
tot_unq = sum(float(r["unquoted_years"]) for r in meas)
print(f"6. Unquoted coin-years of measured coins {tot_unq:.1f}: before the first price row (2020-12-30) {pre:.1f}, gaps {tot_unq - pre:.1f}")
evm = [r for r in meas if r["address"]]
print(f"7. Measured coins with a bare 0x address: {len(evm)} of {len(meas)}, "
      f"{sum(float(r['years_main']) for r in evm):.1f} of {sum(float(r['years_main']) for r in meas):.1f} coin-years, "
      f"{sum(int(r['fail_main']) for r in evm)} of {sum(int(r['fail_main']) for r in meas)} failures; "
      f"no address at all: {sum(1 for r in rows if not r['address'] and not r['address_other'])}")
# the book coins that fail at 0.95 but not at 0.90
listed = sf.parse_list(json.load(open(L / "results/probe/list.json")))
coins = {c["id"]: c for c in listed}
prices = sf.parse_prices(json.load(open(L / "results/probe/prices.json")))
names = []
for r in book:
    c = coins[r["id"]]
    sup = sf.parse_supply(json.load(open(L / f"results/probe/coin_{r['id']}.json")))
    rec = sf.coin_record(c, sup, prices.get(c["gecko_id"], {}), thr=0.95)
    if rec["fail_main"] and r["fail_main"] != "1":
        names.append((r["symbol"], r["id"], str(rec["fail_day_main"])))
print("8. Book coins failing at 0.95 only (main):", names)
# second FINDINGS critic (2026-12-09): print eUSD's quotes rather than cite them, and the carry rate without it
c = coins["125"]
px = prices.get(c["gecko_id"], {})
after = sorted((d, p) for d, p in px.items() if str(d) >= "2026-08-14")
low = [p for d, p in after if str(d) >= "2026-08-21"]
print(f"9. eUSD(v2) id 125: {len(px)} quoted days in all, first {min(px)} last {max(px)}; "
      f"from 2026-08-21 {len(low)} quoted days, min {min(low):.3f} max {max(low):.3f}")
print("   quotes 2026-08-14..2026-09-15:", [(str(d), round(p, 3)) for d, p in after if str(d) <= "2026-09-15"])
print("   book carry without eUSD:", agg([r for r in book if r["id"] != "125"], "carry"))
print("   entry (supply >= $10m) of GHO 118 and DOLA 15:", [(r["symbol"], r["entry"]) for r in book if r["id"] in ("118", "15")])
back = [str(d) for d, p in after if str(d) > "2026-08-21" and p >= 0.90]
print(f"   first quote back at or above 0.90 after 2026-08-21: {back[0] if back else 'none'}; "
      f"quoted days below 0.90 from 2026-08-20 to then: {sum(1 for d, p in after if '2026-08-20' <= str(d) < (back[0] if back else '9') and p < 0.90)}")
