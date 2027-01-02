"""R1431 TOKPREM: when the creation of Robinhood's share tokens is shut for the week-end, does their price on the chain rise far enough above the share contract to pay someone who already holds them, hedged? Page: experiments/token_premium_v1/PREREG.md.

usage: python scripts/run_token_premium.py pools                every pool created for the tokens until 9 November 2026, from the factories' own events
       python scripts/run_token_premium.py fetch SATURDAY…      every swap of those pools, Friday 12:00 to Monday 04:00 UTC (counts only)
       python scripts/run_token_premium.py design               the learning week-ends, 11 July to 12 September 2026
       python scripts/run_token_premium.py read                 the eight week-ends asked, 19 September to 7 November 2026, once"""
import bisect
import csv
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA, LANE = ROOT / "data/rh_tokens", ROOT / "experiments/token_premium_v1"
URL, CHAIN, USD = "https://rpc.mainnet.chain.robinhood.com", 4663, "0x5fc5360d0400a0fd4f2af552add042d716f1d168"
UNI = ["0x1f7d7550b1b028f7571e69a784071f0205fd2efa", "0xe51960f1b45f1c9fb6d166e6a884f866fc70433b"]                                    # Uniswap v3, SushiSwap v3: the fee never changes
OTHER = ["0xe0c4ceb92d08ca985bb70fe0a22feb121a9854a8", "0xc63d7338c178e805c544b8f897066bd3bbcbe136", "0x1ac9db4a2608ba45d6127b1737949b51bb54b7f3"]   # Ramses, Aerodrome, Up: it can
V4 = "0x8366a39cc670b4001a1121b8f6a443a643e40951"
MADE3, MADECL = "0x783cca1c0412dd0d695e784568c96da2e9c22ff989357a2e8b1d9b2b4e6b7118", "0xab0d57f0df537bb25e80245ef7748fa62353808c54d6e528a9dd20887aed9ac2"
MADE4 = "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438"
SWAP3, SWAP4 = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67", "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
LEARN = [f"{d:%Y-%m-%d}" for d in pd.date_range("2026-07-11", "2026-09-12", freq="7D")]
ASK = [f"{d:%Y-%m-%d}" for d in pd.date_range("2026-09-19", "2026-11-07", freq="7D")]
ENOUGH = 1000.          # dollars really traded on that side in the hour, ten times what is held of a token
FRIDAY = 10000.         # dollars really bought from Friday 12:00 to 24:00 for a token to be held
OVER = 300.             # bp over Friday's cost: the least a sale may bring
CONTRACT = 15.          # bp, closing the hedge and opening it again
LAST, BACK, END = 46, 51, 52     # hours after Saturday 00:00 UTC: the last hour of sale starts Sunday 22:00; bought back from Monday 03:00; the data end at 04:00
MISSING = .01           # nobody bought in that last hour: Friday's cost and 1% more
SPLIT = .20             # a token whose price moved that much against the contract from Friday to Monday was split, not wanted
FLOOR = .003            # fee written down for a pool that can change it (the prices used are the ones really paid)


def rpc(method, params):
    ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))
    for k in range(10):
        try:
            q = urllib.request.Request(URL, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(), {"Content-Type": "application/json", "User-Agent": "research-reader"})
            with urllib.request.urlopen(q, timeout=60, context=ctx) as r:
                x = json.load(r)
            if x.get("result") is not None:
                return x["result"]
            if "exceeds limit" in str(x):
                return None
        except (OSError, ValueError) as e:
            x = e
        time.sleep(2 * (k + 1))
    raise SystemExit(f"{method}: {str(x)[:200]}")


def logs(a, b, address, topics):
    """All events from block a to b; the span shrinks when the answer would be too long."""
    x, n = a, 100000
    while x <= b:
        got = rpc("eth_getLogs", [{"fromBlock": hex(x), "toBlock": hex(min(x + n - 1, b)), "address": address, "topics": topics}])
        if got is None:
            n //= 2
            continue
        yield from got
        x += n
        n = min(100000, n * 2) if len(got) < 4000 else n
        time.sleep(.1)


def stamp(b):
    return int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)


def at(t):
    """First block of second t or later."""
    lo, hi = 1, int(rpc("eth_blockNumber", []), 16)
    while hi - lo > 1:
        m = (lo + hi) // 2
        lo, hi = (m, hi) if stamp(m) < t else (lo, m)
    return hi


def words(h):
    return [h[2 + 64 * i:66 + 64 * i] for i in range((len(h) - 2) // 64)]


def signed(w):
    v = int(w, 16)
    return v - (1 << 256) if v >> 255 else v


def pools():
    coins = {r["coin"] for r in csv.DictReader((ROOT / "experiments/xyzwknd_v1/universe.csv").open())}
    q = urllib.request.Request("https://api.robinhood.com/rhj/assets", headers={"User-Agent": "research-reader"})
    with urllib.request.urlopen(q, timeout=60, context=ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))) as r:
        assets = json.load(r)["assets"]
    token = {d["contractAddress"].lower(): a["tokenSymbol"] for a in assets for d in a["deployments"] if int(d["chainId"]) == CHAIN and a["tokenSymbol"] in coins}
    pad = lambda a: "0x" + a[2:].rjust(64, "0")
    both, out, end = [pad(a) for a in token] + [pad(USD)], [], at(int(pd.Timestamp("2026-11-09 04:00").timestamp()))
    spans = [(x, min(x + 99999, end)) for x in range(1, end + 1, 100000)]
    with ThreadPoolExecutor(4) as many:                                         # the public node answers 100,000 blocks at a time
        old = [e for part in many.map(lambda s: list(logs(*s, UNI + OTHER, [[MADE3, MADECL], both, both])), spans) for e in part]
        new = [e for part in many.map(lambda s: list(logs(*s, V4, [MADE4, None, both, both])), spans) for e in part]
    for e in old:
        w, plain = words(e["data"]), e["topics"][0] == MADE3
        out.append(dict(kind="v3", maker=e["address"].lower(), t0="0x" + e["topics"][1][-40:], t1="0x" + e["topics"][2][-40:], fee=int(e["topics"][3], 16) if plain else None, pool="0x" + w[1 if plain else 0][-40:], block=int(e["blockNumber"], 16)))
    for e in new:
        w = words(e["data"])
        out.append(dict(kind="v4", maker=V4, t0="0x" + e["topics"][2][-40:], t1="0x" + e["topics"][3][-40:], fee=int(w[0], 16), pool=e["topics"][1], hook="0x" + w[2][-40:], block=int(e["blockNumber"], 16)))
    out = [p for p in out if USD in (p["t0"], p["t1"])]
    for p in out:
        p["sym"] = token.get(p["t0"]) or token.get(p["t1"])
        if p["maker"] in OTHER:                                                 # today's fee, or the floor if it is higher
            f = rpc("eth_call", [{"to": p["pool"], "data": "0xddca3f43"}, "latest"])
            p["fee"] = max(int(f, 16) if len(f) > 2 else 0, int(FLOOR * 1e6))
    keep = [p for p in out if p["fee"] < 100000 and int(p.get("hook", "0x0"), 16) == 0]       # a price set by a hook is not a plain pool's
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "pools.json").write_text(json.dumps(keep, indent=0))
    print(len(token), "tokens with a contract;", len(out), "dollar pools ever made,", len(keep), "kept, for", len({p["sym"] for p in keep}), "tokens; last block", end)


def fetch(saturdays):
    P = json.loads((DATA / "pools.json").read_text())
    for sat in saturdays:
        if sat not in LEARN + ASK:
            raise SystemExit(f"{sat} is not a week-end of this page")
        if (DATA / f"swaps_{sat}.parquet").exists():
            continue
        t0, t = time.time(), int(pd.Timestamp(sat).timestamp())
        a, b = at(t - 12 * 3600), at(t + 52 * 3600)
        grid = [*range(a, b, 10000), b]
        clock, rows = [stamp(x) for x in grid], []
        old = [p for p in P if p["block"] < b]
        for kind, topic in (("v3", SWAP3), ("v4", SWAP4)):
            ids = [p["pool"] for p in old if p["kind"] == kind]
            for i in range(0, len(ids), 400):
                part = ids[i:i + 400]
                for e in logs(a, b, part if kind == "v3" else V4, [topic] if kind == "v3" else [topic, part]):
                    w = words(e["data"])
                    rows.append((e["address"].lower() if kind == "v3" else e["topics"][1], int(e["blockNumber"], 16), int(e["logIndex"], 16), *(float(signed(x)) for x in w[:2]), float(int(w[2], 16)), float(int(w[3], 16))))
        d = pd.DataFrame(rows, columns=["pool", "block", "log", "a0", "a1", "root", "liquidity"]).sort_values(["block", "log"])
        d["ts"] = np.interp(d.block, grid, clock)
        d.to_parquet(DATA / f"swaps_{sat}.parquet", index=False)
        print(sat, len(d), "swaps in", d.pool.nunique(), "pools of", len(old), f"; {time.time() - t0:.0f} s", flush=True)


def real(d, P):
    """Every exchange as its own trader saw it: dollars, and dollars per token with the pool's fee and his push inside. The two versions of pools write the signs the opposite way."""
    d = d[d.pool.isin(P)].copy()
    first = d.pool.map(lambda k: P[k]["t0"] == USD).to_numpy()                   # dollars are the pool's first coin
    usd, token = np.where(first, d.a0, d.a1) / 1e6, np.where(first, d.a1, d.a0) / 1e18
    v4 = d.pool.map(lambda k: P[k]["kind"] == "v4").to_numpy()
    d["sold"] = np.where(v4, -token, token) > 0                                  # the pool took tokens in: somebody sold
    d["usd"], d["token"] = np.abs(usd), np.abs(token)
    d["sym"] = d.pool.map(lambda k: P[k]["sym"])
    return d[(d.usd > 0) & (d.token > 0)]


def hours(sat, d, contract):
    """One line a token and an hour k (from k to k + 1 after Saturday 00:00 UTC): the average price really got by sellers and really paid by buyers, over the contract's price in the middle of that hour. An hour with less than ENOUGH dollars on a side has no price on that side."""
    T = pd.Timestamp(sat)
    d = d.assign(k=np.floor((d.ts - T.timestamp()) / 3600).astype(int))
    d = d[(d.k >= -12) & (d.k < END) & d.sym.isin(contract.columns)]
    g = d.groupby(["sym", "k", "sold"])[["usd", "token"]].sum().unstack("sold").reindex(columns=pd.MultiIndex.from_product([["usd", "token"], [True, False]])).fillna(0.)
    px = [np.nanmean([contract[c].get(T + pd.Timedelta(hours=k + j), np.nan) for j in (0, 1)]) if any(contract[c].get(T + pd.Timedelta(hours=k + j), np.nan) > 0 for j in (0, 1)) else np.nan for c, k in g.index]
    with np.errstate(all="ignore"):
        out = pd.DataFrame({n: np.where(g["usd", side] >= ENOUGH, g["usd", side] / g["token", side] / px, np.nan) for n, side in (("sell", True), ("buy", False))}, index=g.index)
    out["paid"] = g["usd", False]
    return out.reset_index()


def holder(h):
    """One line a token held: what each half gained, bp of the contract's price. First half: sold in the first hour whose sellers got the bar or more, right after an hour that also did. Second half: from Sunday 22:00 to 23:00, on the same two conditions. Bought back at the first hour from Monday 03:00 with real buyers."""
    out = []
    for sym, x in h.groupby("sym"):
        x = x.set_index("k")
        f = x[x.index < 0]
        if f.paid.sum() < FRIDAY or f.buy.notna().sum() < 3:
            continue
        cost, late = f.buy.median(), x.buy[x.index >= BACK].dropna()
        back = late.iloc[0] if len(late) else cost + MISSING
        if abs(back / cost - 1) > SPLIT:
            out.append((sym, -1, 0., 0., 0., np.nan, np.nan, True))
            continue
        over = {k: v for k, v in ((x.sell - cost) * 1e4).items() if v >= OVER and 0 <= k <= LAST}
        one = [k for k in range(1, LAST + 1) if k in over and k - 1 in over]
        gain = lambda k: (x.sell[k] - back) * 1e4 - CONTRACT
        a, b = gain(one[0]) if one else 0., gain(LAST) if LAST in one else 0.
        out.append((sym, one[0] if one else -1, a, b, (a + b) / 2, max(over.values(), default=np.nan), (back - cost) * 1e4, False))
    return pd.DataFrame(out, columns=["sym", "hour", "first", "last", "gain", "top", "monday", "split"])


def contracts():
    a = pd.concat([pd.read_parquet(ROOT / f"data/{n}/candles.parquet") for n in ("xyz_1h_learn", "xyz_1h_autumn")]).drop_duplicates(["coin", "t"])
    a["t"] = pd.to_datetime(a.t, unit="ms") + pd.Timedelta(hours=1)             # a bar's last price is known at its end
    return a.pivot(index="t", columns="coin", values="c")


def word(g):
    """The page's four words, from the gain a week-end per dollar held, bp."""
    rest = np.delete(g, np.argmax(g)).mean()
    if g.mean() >= 25 and (g > 0).sum() >= 2 and rest >= 5:
        return "PAYS"
    return "GONE" if g.mean() < 5 else "ONE WEEK-END" if (g > 0).sum() < 2 else "THIN"


def table(saturdays):
    P, X, G = {p["pool"]: p for p in json.loads((DATA / "pools.json").read_text())}, contracts(), []
    for sat in saturdays:
        o = holder(hours(sat, real(pd.read_parquet(DATA / f"swaps_{sat}.parquet"), P), X))
        G.append(o.gain.sum() / max(len(o), 1))
        sold = o[o.gain != 0].sort_values("gain", ascending=False)
        print(f"{sat}: {len(o)} tokens held, {len(sold)} sold, {G[-1]:+.1f} bp per dollar held; " + "; ".join(f"{r.sym} {r['first']:+.0f}/{r['last']:+.0f} (hour {r.hour}, top {r.top:.0f})" for _, r in sold.iterrows()) + (f" | left out, split: {', '.join(o.sym[o.split])}" if o.split.any() else ""))
    g = np.array(G)
    print(f"mean {g.mean():+.1f} bp a week-end per dollar held, without the best {np.delete(g, np.argmax(g)).mean():+.1f}; {(g > 0).sum()} of {len(g)} over zero, worst {g.min():+.1f}")
    print(f"on 2,000 euros with 1,500 in tokens: {g.mean() / 1e4 * 1500 / 7:+.2f} euro a day (cash 0.24)")
    return g


def main(argv=None):
    a = argv if argv is not None else sys.argv[1:]
    if a[:1] == ["pools"]:
        pools()
    elif a[:1] == ["fetch"]:
        fetch(a[1:])
    elif a == ["design"]:
        table(LEARN)
    elif a == ["read"]:
        if not (LANE / "PREREG.sha256").exists() or (LANE / "results/read.txt").exists():
            raise SystemExit("not frozen, or already read")
        print(word(table(ASK)))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
