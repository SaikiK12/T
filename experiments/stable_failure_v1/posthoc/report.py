"""Print R550's numbers for FINDINGS: by-year table first, then coverage, rates, intervals, sensitivities."""
import csv, json
from pathlib import Path
L = Path("/home/user/T/experiments/stable_failure_v1/results")
s = json.loads((L / "summary.json").read_text())
rows = list(csv.DictReader(open(L / "by_year.csv")))
tot_cy = sum(float(r["coin_years"]) for r in rows)
print("| Year | Coin-years (main, quoted) | Failures (main) | Rate | Failed coins |")
print("|---|---|---|---|---|")
for r in rows:
    rate = f"{float(r['rate_main']):.3f}" if r["rate_main"] else ""
    print(f"| {r['year']} | {r['coin_years']} | {r['failures_main']} | {rate} | {r['failed']} |")
print("total coin-years", round(tot_cy, 1), "largest year share", round(max(float(r['coin_years']) for r in rows) / tot_cy, 2) if rows else "")
for k in ("n_coins_peggedUSD", "n_entered", "n_unmeasured", "unmeasured_coin_years", "unquoted_coin_years_measured_coins",
          "n_stale_quote_entered", "n_no_gecko_id", "n_address_not_evm", "ust_bound_applied", "book_base_coins",
          "book_unmapped_share"):
    print(k, s.get(k))
print("no_supply_history", len(s["no_supply_history"]), s["no_supply_history"][:30])
print("book_unmapped", s["book_unmapped"])
def line(e):
    r = e["rate"]
    return (f"failures {e['failures']} coin-years {e['coin_years']:.1f} rate {r if r is None else round(r, 4)} "
            f"poisson95 {e['poisson95']} cluster95 {e['cluster95']}")
for cls in ("book", "all"):
    print(cls, "n", s[cls]["n"])
    for rd in ("main", "carry"):
        print(f"  {rd}: " + line(s[cls][rd]))
print("\nknown:")
for k, v in s["known_failures"].items():
    print(" ", k, v)
for k, v in s["sensitivity"].items():
    print("\nsens", k)
    for cls in ("book", "all"):
        for rd in ("main", "carry"):
            print(f"  {cls} {rd}: " + line(v[cls][rd]))
print("\nh* band", s["h_star_band"]); print("h* bar", s["h_star_bar"]); print("h* cash", s["h_star_cash"])
c = list(csv.DictReader(open(L / "coins.csv")))
for rd in ("main", "carry"):
    fails = [r for r in c if r[f"fail_{rd}"] == "1"]
    print(f"\nfailures ({rd}):", len(fails))
    for r in sorted(fails, key=lambda r: r[f"fail_day_{rd}"]):
        print(f"  {r[f'fail_day_{rd}']} {r['symbol']} id {r['id']} book {r['book']} entry {r['entry']} last_quote {r['last_quote']} censor {r['censor']}")
