"""R942 post hoc labels (REDEEMLANE, after the gate-0 read; decide nothing): the book at the owner's stake sizes, and
the primary book without its largest episode.

The PREREG fixes the 10-ticket stake; the owner asked what 2k, 10k and 50k EUR would earn. ETH in EUR at the last
seen day: Binance ETHUSDT close 2026-09-29T23:00Z (data/klines_1h, filtered < 2026-10-01) over the ECB reference rate
USD per EUR of 2026-09-29 (ecb_eurusd_20260924_30.csv, fetch record ecb_eurusd_fetch.json). Stakes: 2k EUR one ticket
of the stake (the 1 ETH quote's price, gas over the stake); 10k EUR 4 tickets of 1 ETH; 50k EUR 2 tickets of 10 ETH.
Same frozen rule otherwise (c = 2, decisive coverage, 2 tickets per token).

    .venv/bin/python experiments/x_redeem_v1/posthoc/owner_scale.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_redeem as G  # noqa: E402
from lab import redeemlane as rl  # noqa: E402

HERE = Path(__file__).resolve().parent


def eth_eur() -> tuple[float, float, float]:
    import pyarrow.dataset as ds
    t = ds.dataset(str(ROOT / "data/klines_1h/ETHUSDT.parquet")).to_table(
        filter=(ds.field("t") >= 1790640000000) & (ds.field("t") < 1790726400000), columns=["t", "close"])
    usd = t.column("close").to_pylist()[-1]
    fx = {r["TIME_PERIOD"]: float(r["OBS_VALUE"]) for r in csv.DictReader(open(HERE / "ecb_eurusd_20260924_30.csv"))}
    return usd, fx["2026-09-29"], usd / fx["2026-09-29"]


def cands_sized(panel, s, c):
    """Candidates at a ticket of s ETH priced on the 1 ETH (s <= 1) or 10 ETH quote."""
    base = 1 if s <= 1 else 10
    out = {}
    for row in panel:
        d = row.get(f"d{base}")
        if d is None or row["W"] is None or row["gas_eth"] is None or not row["feasible"]:
            continue
        if not row[f"redeemable{base}"] or not row["covered"]:
            continue
        g = rl.gas_bp(row["gas_eth"], s)
        k = rl.threshold_bp(row["W"], g, c)
        if d >= k:
            o = G.ordinal(row["date"])
            out.setdefault(o, []).append(rl.Candidate(o, row["token"], d, k, row["W"], row[f"q{base}"] * s / base,
                                                      row["rate"], g))
    return out


def main():
    days = set(G.load_blocks(G.OLD, "2022-05-01", "2026-09-30"))
    blocks = G.load_blocks(G.OLD, "2022-05-01", "2026-09-30")
    sel_old = G.load_selection(G.OLD / "selection.json")
    sel_ext = G.load_selection(G.EXT / "selection_ext.json")
    best = G.load_quotes([(G.OLD / "quotes.csv", sel_old), (G.EXT / "quotes_ext.csv", sel_ext)],
                         G.EXT / "quotes_retry.csv", days)
    rates = G.load_rates([G.OLD / "rates_all.csv", G.OLD / "rates.csv", G.EXT / "rates_retry.csv"], days)
    state = G.load_state(G.EXT / "state_daily.csv", days)
    panel = G.build_panel(blocks, best, rates, state, G.load_enabled(G.EXT / "redemption_paths_verified.csv"),
                          G.load_queue(ROOT / "data/wait_price_20261223/queue.csv", G.CUT),
                          G.load_gas(ROOT / "data/gas_costs/gas.csv", G.CUT),
                          G.load_coverage(G.EXT / "coverage_ext.csv"), "2026-09-30")
    world = G.World(panel, state, rates, "2026-09-30")
    years = len(blocks) / 365.25
    usd, fx, eur = eth_eur()
    out = {"note": "post hoc label after the gate-0 read; decides nothing", "eth_usd_2026_09_29": usd,
           "usd_per_eur_ecb_2026_09_29": fx, "eth_eur": eur, "years": years, "stakes": {}}
    for stake_eur, s, n_open in ((2000, 2000 / eur, 1), (10000, 1.0, 4), (50000, 10.0, 2)):
        cands = cands_sized(panel, s, 2.0)
        trades = rl.run_book(cands, s, 2.0, lambda cd: rl.claim_day(cd.day, cd.w, world.paused(cd.token)),
                             world.rate_at, None, max_open=n_open)
        gain_eth_yr = sum(t.x * s / rl.BP for t in trades) / years
        stake_eth = stake_eur / eur
        out["stakes"][str(stake_eur)] = {
            "ticket_eth": s, "max_open": n_open, "stake_eth": stake_eth, "trades": len(trades),
            "mean_x_bp": (sum(t.x for t in trades) / len(trades)) if trades else None,
            "gain_eth_per_yr": gain_eth_yr, "gain_eur_per_yr_before_tax": gain_eth_yr * eur,
            "gain_eur_per_yr_after_tax": rl.after_tax(gain_eth_yr * eur),
            "pct_of_stake_per_yr_after_tax": rl.after_tax(100 * gain_eth_yr / stake_eth),
            "worst_trade_bp": min((t.x for t in trades), default=None)}
    g = json.load(open(ROOT / "experiments/x_redeem_v1/results/gate0.json"))
    eps = g["per_episode"]
    tot = sum(e["sum_x_eth"] for e in eps.values())
    top = max(eps.values(), key=lambda e: e["sum_x_eth"])
    out["primary_concentration"] = {"total_x_eth": tot, "largest_episode": [top["start"], top["end"]],
                                    "largest_share": top["sum_x_eth"] / tot,
                                    "V_pct_yr_without_largest": 100 * (tot - top["sum_x_eth"]) / 100.0 / years}
    (HERE / "owner_scale.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
