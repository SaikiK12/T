"""R942 x_redeem_v1 power step, from dispersion only (REDEEMLANE, 2026-12-25).

Reads WAITPRICE's seen stETH Curve trade file (experiments/x_waitprice_v1/results/t2_trades.csv, R886, 1 ETH quotes)
and the gas table (data/gas_costs/gas.csv, rows < 2026-10-01). It never reads REDEEMDATA or REDEEMEXT quotes: no
new LST or LRT discount enters this file. Output: experiments/x_redeem_v1/power.json.

The planned test is the mean excess per trade with an episode-cluster bootstrap. Its standard error is close to the
cluster-robust one, se = sqrt(sum_e (sum_{i in e} (x_i - mean))^2) / n. The minimum detectable effect at 80% power,
two-sided 5%, is (1.96 + 0.84) x se. The seen stETH design gives se at its own episode count; se scales as
1 / sqrt(E) with the number of episodes E at the same trades per episode.
"""
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRADES = ROOT / "experiments/x_waitprice_v1/results/t2_trades.csv"
GAS = ROOT / "data/gas_costs/gas.csv"
OUT = ROOT / "experiments/x_redeem_v1/power.json"
H_BP_DAY = 1.13
GAP_DAYS = 14
CUT = "2026-10-01"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def episodes(dates: list[dt.date], gap: int = GAP_DAYS) -> list[int]:
    """Episode index per sorted date: a new episode starts after >= gap days without a qualifying day."""
    out, e, prev = [], -1, None
    for d in dates:
        if prev is None or (d - prev).days > gap:
            e += 1
        out.append(e)
        prev = d
    return out


def cluster_se(x: list[float], cl: list[int]) -> float:
    n = len(x)
    m = sum(x) / n
    sums = {}
    for v, c in zip(x, cl):
        sums[c] = sums.get(c, 0.0) + (v - m)
    return math.sqrt(sum(s * s for s in sums.values())) / n


def main():
    rows = [r for r in csv.DictReader(open(TRADES)) if r["wait"] == "W"]
    rows.sort(key=lambda r: r["date"])
    dates = [dt.date.fromisoformat(r["date"]) for r in rows]
    # x = capture minus the cash bar on the wait: the dispersion of the per-trade excess (gas is a level shift)
    x = [float(r["capture"]) - H_BP_DAY * float(r["W"]) for r in rows]
    cl = episodes(dates)
    n_ep = max(cl) + 1
    se = cluster_se(x, cl)
    sd = math.sqrt(sum((v - sum(x) / len(x)) ** 2 for v in x) / (len(x) - 1))
    z = 1.96 + 0.8416
    mde = {str(e): z * se * math.sqrt(n_ep / e) for e in (3, 5, 10, 20)}
    gas = [float(r["median_eth"]) for r in csv.DictReader(open(GAS))
           if r["chain"] == "ethereum" and "2022-05-01" <= r["date"] < CUT]
    gas.sort()
    g10 = [1e4 * 10 * v / 10.0 for v in gas]           # 10 median L1 transactions over a 10 ETH ticket, bp
    q = lambda a, p: a[min(len(a) - 1, int(p * (len(a) - 1)))]  # noqa: E731
    out = {
        "unit": "REDEEMLANE", "lane": "x_redeem_v1", "rid": "R942",
        "inputs": {str(TRADES.relative_to(ROOT)): sha(TRADES), str(GAS.relative_to(ROOT)): sha(GAS)},
        "note": "dispersion only: WAITPRICE's seen stETH Curve trades (1 ETH, R886) and gas levels; no REDEEMDATA or "
                "REDEEMEXT quote read",
        "seen_stETH_trades": len(x), "seen_episodes_gap14": n_ep,
        "per_trade_sd_bp": sd, "cluster_se_bp": se,
        "mde80_mean_excess_per_trade_bp_by_episodes": mde,
        "gas_bp_10eth_10tx": {"p10": q(g10, 0.1), "median": q(g10, 0.5), "p90": q(g10, 0.9), "n_days": len(g10)},
        "failure_allowance_bp_per_day": 1e4 * 0.0533 * 0.20 / 365.0,
        "reading": "with 5 episodes the test detects a mean excess per trade of about the 5-episode MDE; a smaller "
                   "true edge reads as NULL or INCONCLUSIVE",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
