"""R592: is the price of a week's insurance too high on Solana and XRP too? One at-the-money straddle sold every Friday on Deribit's dollar-settled options, hedged every hour on a venue without fees.
Protocol: experiments/vol_sale_v1/PREREG.md. Pricing, hedge and settlement are the frozen code of R409 (scripts/run_vrpsell2.py).

usage: python scripts/run_vol_sale.py build    weeks and entry prices, never a gain
       python scripts/run_vol_sale.py power    the chance of each word, from R409's weeks already read
       python scripts/run_vol_sale.py run      the read, once"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vrpsell2 as V  # noqa: E402

LANE, OPT, HOUR = ROOT / "experiments/vol_sale_v1", ROOT / "data/deribit_usdc_options", 3_600_000
T0 = 1_609_459_200_000                                             # 2021-01-01 00:00 UTC; prices before are a reserved sample
FRIDAYS = pd.date_range("2024-12-06", "2026-09-18", freq="W-FRI")
SIDE = {"SOL": .324, "XRP": .77, "BNB": .82, "HYPE": .7, "AVAX": 1.9, "TRX": .99, "BTC": .283, "ETH": .312}   # bp a side of the hedge: a $1,000 order measured on Lighter (experiments/zero_fee_book_v1/costs.csv)
GIVE = 6.                                                          # bp of the coin under Deribit's mark, each option: the middle taker sale (small sizes) near the money, 5 to 8 days to go
VEGA = 11.05                                                       # bp of the coin per point of volatility, a week's straddle at the money
MAIN, SIZE = ("SOL", "XRP"), 47.                                   # the gain before costs expected at 73 points of volatility, from BTC and ETH since December 2024


def options(folder=OPT):
    t = pd.concat([pd.read_parquet(f) for f in sorted(folder.glob("*.parquet"))], ignore_index=True)
    p = t.instrument_name.str.extract(r"^([A-Z]+)_USDC-(\d{1,2}[A-Z]{3}\d\d)-([\dd]+)-([CP])$")
    t["coin"], t["cp"], t["K"] = p[0], p[3], pd.to_numeric(p[2].str.replace("d", "."))
    t["E"] = (pd.to_datetime(p[1], format="%d%b%y") + pd.Timedelta(hours=8) - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1)
    return t


def prices(coin):
    """S[k] = last price of the perpetual at T0 + k hours; funding times and rates."""
    x = pd.read_parquet(ROOT / f"data/klines_1h/{coin}USDT.parquet")
    k, n = (x.t.to_numpy() - T0) // HOUR + 1, 50_376                # to 2026-09-30 24:00
    S = np.full(n + 1, np.nan)
    ok = (k >= 0) & (k <= n)
    S[k[ok]] = x.close.to_numpy()[ok]
    f = pd.read_parquet(ROOT / f"data/fundingRate/{coin}USDT.parquet")
    return S, f.t.to_numpy() // HOUR * HOUR, f.rate.to_numpy()


def implied(price, S, K, tau, cp):
    """Volatility (points) at which Black-Scholes gives this price; NaN outside 5 to 500."""
    lo, hi = .05, 5.
    f = lambda s: V.bs(S, K, tau, s)[cp == "P"] - price
    if f(lo) > 0 or f(hi) < 0:
        return np.nan
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return 100 * lo


def entry(t, D):
    """First hour from 08:00 to 19:59 UTC of the Friday with a trade in an option that ends the next Friday, at a strike within 5% of the index of the hour's last trade; the strike nearest that index; its last trade's mark. (sale time, end, strike, volatility)"""
    d = int(pd.Timestamp(D).value // 10 ** 6)
    E = d + 7 * 24 * HOUR + 8 * HOUR
    x = t[(t.E == E) & (t.timestamp >= d + 8 * HOUR) & (t.timestamp < d + 20 * HOUR)].sort_values(["timestamp", "trade_id"])
    for h, g in x.groupby(x.timestamp // HOUR):
        far = (g.K / g.index_price.iloc[-1] - 1).abs()
        if far.min() > .05:
            continue
        a = g[far == far.min()].iloc[-1]
        iv = implied(a.mark_price, a.index_price, a.K, (E - a.timestamp) / HOUR / V.YEAR_H, a.cp)
        if np.isfinite(iv):
            return (int(h) + 1) * HOUR, E, float(a.K), iv
    return None


def expected(S, te):
    """Next week's volatility (points) from the last day, week and month, by a line fitted on this coin's own past only (Corsi 2009, in logs)."""
    q = pd.Series(np.log(S)).ffill().to_numpy()
    c = np.r_[0, np.nancumsum(np.diff(q) ** 2)]
    v = lambda a, w: np.log(100 * np.sqrt(np.maximum(c[a] - c[a - w], 1e-12) * V.YEAR_H / w))
    x = lambda h: np.column_stack([np.ones(len(h))] + [v(h, w) for w in (24, 168, 720)])
    h, now = np.arange(721 + int(np.flatnonzero(np.isfinite(S))[0]), len(S)), (te - T0) // HOUR
    h = h[(h % 24 == 9) & (h + 168 <= now)]
    b = np.linalg.lstsq(x(h), v(h + 168, 168), rcond=None)[0]
    e = v(h + 168, 168) - x(h) @ b
    return float(np.exp(x(np.array([now])) @ b + e.var() / 2)[0])


def costs(w, side):
    """Bp of the coin: what the sale gives up, the option fees, the delivery fee, the hedge at `side` bp."""
    return 2 * GIVE + 1e4 * (w["opt_fee"] + w["delivery"] + w["hedge_fee"] * side / 5) / w["S0"]


def weeks(coin, t, gains=True):
    S, F_t, F_r = prices(coin)
    out = []
    for D in FRIDAYS:
        a = entry(t[t.coin == coin], D)
        if a is None:
            continue
        te, E, K, iv = a
        f = expected(S, te)
        row = {"coin": coin, "friday": f"{D:%Y-%m-%d}", "hour": te // HOUR % 24, "strike": K, "iv": iv, "expected": f, "dear": VEGA * (iv - f) > 2 * GIVE + 7.5 + 8 * SIDE[coin]}
        if gains:
            w = V.straddle(S, K, iv, 0., 1, F_t, F_r, te, E, T0)
            if w is None:
                continue
            row |= {"gross": 1e4 * (w["net"] + w["opt_fee"] + w["hedge_fee"] + w["delivery"]) / w["S0"], "cost": costs(w, SIDE[coin]), "realised": w["rv"], "move": w["ST"] / w["S0"] - 1}
        out.append(row)
    return out


def nw(x, L=2):
    e = x - x.mean()
    return x.mean() / np.sqrt((e @ e + 2 * sum((1 - j / (L + 1)) * (e[j:] @ e[:-j]) for j in range(1, L + 1))) / len(x) / len(x))


def odds(g, c):
    """How much likelier the mean gain after costs is if the insurance is as dear as on BTC and ETH (SIZE before costs) than if its price is fair (nothing before costs)."""
    se = abs(g.mean() / nw(g))
    return float(np.exp(-((g.mean() - SIZE + c) ** 2 - (g.mean() + c) ** 2) / 2 / se ** 2))


def word(g, c):
    t, k = nw(g), odds(g, c)
    return "PAYS" if t >= 1.65 and k > 1 else "FAIR" if k < 1 / 3 and g.mean() <= 0 else "UNDECIDED"


def show(label, g, day=None):
    s = np.sort(g)
    y = "" if day is None else " | by year " + " ".join(f"{a} {g[day == a].mean():+.0f}" for a in np.unique(day))
    print(f"{label:46s} {len(g)} weeks: {g.mean():+.1f} bp a week, {g.mean() / 7:+.2f} a day (t {nw(g):+.2f}, error {abs(g.mean() / nw(g)):.1f}){y} | above zero {np.mean(g > 0):.0%}, deviation {g.std():.0f}, skew {np.mean((g - g.mean()) ** 3) / g.std() ** 3:+.1f}, "
          f"worst {s[0]:+.0f}, best {s[-1]:+.0f}, without the 5 best {s[:-5].sum() / len(s):+.1f}, without the 5 worst {s[5:].sum() / len(s):+.1f}")


def book(rows, value, coins=MAIN):
    """Friday by Friday, the equal average of the coins sold that week."""
    x = {}
    for r in rows:
        if r["coin"] in coins:
            x.setdefault(r["friday"], []).append(value(r))
    d = sorted(x)
    return np.array(d), np.array([np.mean(x[k]) for k in d])


def old(start="2024-12"):
    """BTC and ETH from R409's weeks, the hedge at the measured cost: [Friday, coin, gross, net, iv]."""
    opt = {"BTC": 9.828 + 6 + 1.502, "ETH": 11.901 + 6 + 1.495}      # R409's sale spread, option fee and delivery, bp
    return [{"coin": r["coin"], "friday": r["entry_utc"][:10], "iv": float(r["iv_mid"]), "gross": (g := 1e4 * float(r["r_0x"])), "cost": opt[r["coin"]] + (g - 1e4 * float(r["r_1x"]) - opt[r["coin"]]) * SIDE[r["coin"]] / 5}
            for r in csv.DictReader((ROOT / "experiments/vrpsell_v2/results/weeks.csv").read_text().splitlines()) if r["entry_utc"] >= start]


def counts():
    t = options()
    print(len(t), "trades of dollar-settled options, December 2024 to September 2026")
    for c in ("SOL", "XRP", "BNB", "TRX", "AVAX", "HYPE"):
        r = pd.DataFrame(weeks(c, t, False))
        S = prices(c)[0]
        print(f"{c:4s} {len(r)} of {len(FRIDAYS)} Fridays, {r.friday.iloc[0]} to {r.friday.iloc[-1]}; sold at 09:00 {np.mean(r.hour == 9):.0%}, by 12:00 {np.mean(r.hour <= 12):.0%}; volatility sold: 5% {r.iv.quantile(.05):.0f}, middle {r.iv.median():.0f}, 95% {r.iv.quantile(.95):.0f}; "
              f"dear by the formula {r.dear.mean():.0%}; estimated cost {2 * GIVE + 7.5 + 8 * SIDE[c]:.0f} bp; price hours missing since December 2024 {np.isnan(S[34_320:]).sum()}")


def power(n=4000):
    x = {}
    for r in old("2021"):
        x.setdefault(r["friday"], []).append(r["gross"] / r["iv"] * 73)
    u = np.array([np.mean(x[k]) for k in sorted(x) if len(x[k]) == 2])
    rng, e, T, c = np.random.default_rng(592), u - u.mean(), len(FRIDAYS), 24.
    print(f"R409's weeks brought to 73 points of volatility: {len(u)}, deviation {u.std():.0f}")
    for scale in (1, 1.3):
        for lab, m in (("fair price", 0), ("half as dear", SIZE / 2), ("as dear as BTC and ETH", SIZE)):
            g = [scale * e[(rng.integers(0, len(u) // 2, T // 2)[:, None] * 2 + np.arange(2)).ravel()] + m - c for _ in range(n)]
            w, o = np.array([word(a, c) for a in g]), np.array([odds(a, c) for a in g])
            print(f"deviation {scale * u.std():.0f}, {lab:23s}" + ", ".join(f"{s} {np.mean(w == s):.0%}" for s in ("PAYS", "UNDECIDED", "FAIR")) + f"; above zero after costs {np.mean([a.mean() > 0 for a in g]):.0%}; odds: middle {np.median(o):.2f}, above 1 {np.mean(o > 1):.0%}")


def digest():
    h = hashlib.sha256()
    for f in sorted(OPT.glob("*.parquet")) + [ROOT / f"data/{d}/{c}USDT.parquet" for c in ("SOL", "XRP", "BNB", "TRX", "AVAX", "HYPE") for d in ("klines_1h", "fundingRate")]:
        h.update(f.name.encode() + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def sealed():
    h = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    for k, x in json.loads((LANE / "inputs.json").read_text()).items():
        assert (h(ROOT / k) if k != "data" else digest()) == x, k
    assert h(LANE / "PREREG.md") == (LANE / "PREREG.sha256").read_text().split()[0], "PREREG.md"
    assert not (LANE / "results/weeks.csv").exists(), "already read"


def run():
    sealed()
    t = options()
    rows = [r for c in ("SOL", "XRP", "BNB", "TRX", "AVAX", "HYPE") for r in weeks(c, t)]
    pd.DataFrame(rows).round(4).to_csv(LANE / "results/weeks.csv", index=False)
    net = lambda r, m=1: r["gross"] - m * r["cost"]
    d, g = book(rows, net)
    y, c = np.array([a[:4] for a in d]), book(rows, lambda r: r["cost"])[1].mean()
    show("SOL and XRP, half each, after costs", g, y)
    print(f"ANSWER: {word(g, c)}; odds, as dear as BTC and ETH against a fair price: {odds(g, c):.2f}; cost {c:.1f} bp a week")
    show("the same before costs", book(rows, lambda r: r["gross"])[1], y)
    for m in (2, 3):
        show(f"the same, costs {m} times", book(rows, lambda r: net(r, m))[1], y)
    dyn = book(rows, lambda r: net(r) if r["dear"] else 0.)[1]
    show("sold only when dear by the formula", dyn, y)
    show("  what the choice adds, week by week", dyn - g, y)
    for k in ("SOL", "XRP", "BNB", "TRX", "AVAX", "HYPE"):
        a, b = book(rows, net, (k,))
        show(k + " alone, after costs", b, np.array([z[:4] for z in a]))
    a, b = book(old(), net, ("BTC", "ETH"))
    show("BTC and ETH, same weeks (already read)", b, np.array([z[:4] for z in a]))
    a, b = book(rows + old(), net, MAIN + ("BTC", "ETH"))
    show("the four coins, a quarter each", b, np.array([z[:4] for z in a]))
    r = pd.DataFrame([x for x in rows if x["coin"] in MAIN])
    print(f"volatility sold {r.iv.mean():.1f}, realised {r.realised.mean():.1f} points; largest moves of the week: " + ", ".join(f"{z.coin} {z.friday} {z.move:+.0%} ({z.gross:+.0f})" for z in r.loc[r.move.abs().sort_values(ascending=False).index[:6]].itertuples()))


if __name__ == "__main__":
    {"build": counts, "power": power, "run": run}[sys.argv[1]]()
