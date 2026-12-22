"""R570 listing_young_v1: does carry pay more in a contract's first weeks? R516's rule, unchanged, on Binance + Gate + KuCoin.

One book over the three venues (best pair per coin). R516's `ListingBook`: the younger contract is 3 to 21 days old at entry, the other
at least 30 days older, prices within 5%, funding gap at least 20% a year, 10 slots, out by day 35. Compared with the ordinary rule at
the same threshold and slots, which can only enter once both venues have 14 days of funding and 20 of returns.
PREREG: experiments/listing_young_v1/PREREG.md.

usage: python scripts/run_listing_young.py events   (before the freeze: listing dates only, no rate and no price value)
       python scripts/run_listing_young.py run      (once)"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import run_carry_habits as rh  # noqa: E402  (frozen R568: folders, coin list, loader)
from scripts import run_xfund_listing as rl  # noqa: E402  (frozen R516: the rule)

rb, v1, v2 = rh.rb, rh.v1, rh.v2
LANE = ROOT / "experiments/listing_young_v1"
BOOK_START, DECIDE_FROM = "2023-06-01", "2025-01-01"
THRESHOLD, SLOTS = rl.PRIMARY                    # 20% a year, 10
GAP_DAYS, PARTED = 7, 0.5
BOOKS = {"young": THRESHOLD, "young10": 0.10, "young50": 0.50}


def merge(a, b):
    """One universe from two with the same venues and calendar."""
    if (a.names, a.t0, a.nd) != (b.names, b.t0, b.nd):
        raise ValueError("the two universes differ")
    if set(a.keys) & set(b.keys):
        raise ValueError("a coin is in both lists")
    return v1.Universe(a.keys + b.keys, a.names, a.series + b.series, a.t0, a.nd, a.corr_days, a.corr_min, a.corr_obs)


def load():
    """The coins of R565 and the 659 of R568, on the three venues, to 2026-09-30."""
    return merge(*(rb.loader.load(rh.spec(dev), v2, set(rh.VENUES)) for dev in (True, False)))


def first_trade(s):
    return int(np.argmax(s.fresh)) if s.fresh.any() else 2**62


def launches(u, vset):
    """R516's map, less the false listings. A series is never the young one when its price is older than its funding by more than a week (a hole
    in the data, or trading before funding), when it never traded, or when a venue whose funding is 30 days older first traded the coin
    less than 23 days before (both listings are then the same event)."""
    out, held_back = rl.launches(u, vset), 0
    for sv in u.series:
        for v in vset:
            s = sv[v]
            if s is None or s.first_fund >= 2**62:
                continue
            old = [sv[o] for o in vset if sv[o] is not None and s.first_fund - sv[o].first_fund >= rl.EST_GAP]
            if first_trade(s) >= 2**62 or s.first_fund - first_trade(s) > GAP_DAYS or any(
                    s.first_fund - first_trade(o) < rl.EST_GAP - GAP_DAYS for o in old):
                out[id(s)], held_back = s.first_fund, held_back + 1
    return out, held_back


def events(u, vset, launch):
    """Coins whose youngest eligible pair exists on some day, from ages only: (coin, young venue, listing date, old venues)."""
    out = []
    for c, sv in enumerate(u.series):
        for v in vset:
            s = sv[v]
            if s is None or s.first_fund >= 2**62:
                continue
            d = s.first_fund + rl.MIN_AGE - 1
            old = [u.names[o] for o in vset if o != v and sv[o] is not None and sv[o].first_fund < s.first_fund and d < u.nd
                   and sv[o].last_fresh >= d and rl.phase_pair(s, sv[o], d, launch) is not None]
            if old:
                out.append({"coin": u.keys[c], "young": u.names[v], "listed": pd.Timestamp(u.t0 + s.first_fund * v1.DAY, unit="ms"),
                            "old": "+".join(old)})
    return pd.DataFrame(out, columns=["coin", "young", "listed", "old"])


def table(u, rows, slots):
    t = pd.DataFrame({f"net{m}": np.asarray(v2.net(rows, slots, c)) for m, c in zip((1, 2, 3), rb.COSTS)})
    t["used"], t["funding"], t["legs"] = rows.held.to_numpy(float) / slots, rows.funding.to_numpy(float) / (2 * slots), rows.legs.to_numpy(float)
    t.index = pd.to_datetime(u.t0 + rows.day.to_numpy() * v1.DAY, unit="ms")
    return t


def books(u, vset, launch):
    w0 = int((pd.Timestamp(BOOK_START, tz="UTC").value // 10**6 - u.t0) // v1.DAY)
    out = {}
    for name, th in {**BOOKS, "ordinary": THRESHOLD}.items():
        b = v2.Book(vset, rl.LOOKBACK, th, SLOTS) if name == "ordinary" else rl.ListingBook(vset, rl.LOOKBACK, th, SLOTS)
        b.launch = launch
        rows, tr = v2.replay(u, b, w0)
        tr = pd.DataFrame(tr, columns=["coin", "long", "short", "entry_day", "exit_day", "spread_in", "reason", "price_pnl",
                                       "funding_pnl", "unobserved"])
        tr["net2"] = tr.price_pnl + tr.funding_pnl - 4 * rb.COSTS[1]
        tr["entry"], tr["exit"] = (pd.to_datetime(u.t0 + tr[k].astype(float) * v1.DAY, unit="ms") for k in ("entry_day", "exit_day"))
        out[name] = (table(u, rows, SLOTS), tr)
    return out


def without(t, tr, drop):
    """Mean net at 2x a day (bp of capital) of the window, less the net of the trades in `drop` that were entered in it."""
    x = tr[drop & (tr.entry >= t.index[0])].net2.sum() / (2 * SLOTS)
    return float((t.net2.sum() - x) / len(t) * 1e4)


def used_yield(t):
    """bp a day on the capital in use, net at 2x."""
    return float(t.net2.sum() / t.used.sum() * 1e4) if t.used.sum() > 0 else float("nan")


def excess(a, b):
    """Yield on capital in use of a minus b, with a leave-one-month-out standard error: {bp_day, t, crit, months}."""
    mon = sorted(set(a.index.to_period("M")))
    ma, mb = a.index.to_period("M"), b.index.to_period("M")
    est = used_yield(a) - used_yield(b)
    j = np.array([used_yield(a[ma != m]) - used_yield(b[mb != m]) for m in mon])
    g = len(mon)
    if not np.isfinite(j).all():
        raise ValueError("a book without capital in use: the comparison has no value")
    se = float(np.sqrt((g - 1) / g * ((j - j.mean()) ** 2).sum()))
    return {"bp_day": est, "t": est / se if se > 0 else float("nan"), "crit": float(student.ppf(0.975, g - 1)), "months": g}


def decide(got):
    """T1: the young book's net at 2x costs from DECIDE_FROM. T2: its yield on capital in use against the ordinary book's."""
    t, tr = got["young"][0].loc[DECIDE_FROM:], got["young"][1]
    r = rb.read(t.net2)
    by = tr[tr.entry >= t.index[0]].groupby("coin").net2.sum().sort_values(ascending=False)
    r["without_two_best_coins"] = without(t, tr, tr.coin.isin(by.index[:2]))
    r["without_parted"] = without(t, tr, tr.price_pnl.abs() > PARTED)
    ok = r["t"] >= r["crit"] and r["without_two_best_coins"] > 0 and r["without_parted"] > 0
    x = excess(t, got["ordinary"][0].loc[DECIDE_FROM:])
    return {"T1": "PASS" if ok else "FAIL" if r["bp_day"] <= 0 else "NULL",
            "T2": "COUNTS" if x["t"] >= x["crit"] else "REVERSED" if x["t"] <= -x["crit"] else "NO", "T1_read": r, "T2_read": x}


def young_share(u, tr):
    """Share of the pair-days of a trade list on which the younger contract is 35 days old or less."""
    at = {k: i for i, k in enumerate(u.keys)}
    n = y = 0
    for x in tr.itertuples():
        sv = u.series[at[x.coin]]
        born = max(sv[u.names.index(x.long)].first_fund, sv[u.names.index(x.short)].first_fund)
        n, y = n + x.exit_day - x.entry_day, y + max(0, min(x.exit_day, born + rl.PHASE_END) - x.entry_day)
    return y / n if n else float("nan")


def report(got, u):
    out = decide(got)
    t = got["ordinary"][1]
    out["ordinary_young_share"] = young_share(u, t[t.entry >= DECIDE_FROM])
    for name, (t, tr) in got.items():
        for lab, w in (("all", t), ("decided", t.loc[DECIDE_FROM:])):
            k = tr[tr.entry >= w.index[0]]
            out[f"{name}_{lab}"] = {
                **{f"net{m}_bp": float(w[f"net{m}"].mean() * 1e4) for m in (1, 2, 3)}, "used": float(w.used.mean()),
                "yield_used_2x_bp": used_yield(w), "funding_bp": float(w.funding.mean() * 1e4), "shape_2x": rb.shape(w.net2),
                "by_year_2x_bp": {int(y): float(g.mean() * 1e4) for y, g in w.net2.groupby(w.index.year)},
                "used_by_year": {int(y): float(g.mean()) for y, g in w.used.groupby(w.index.year)},
                "trades": len(k), "trade_mean_2x": float(k.net2.mean()), "trade_median_2x": float(k.net2.median()),
                "trades_up": float((k.net2 > 0).mean()), "worst": float(k.net2.min()), "best": float(k.net2.max()),
                "hold_days": float((k.exit_day - k.entry_day).mean()), "parted": int((k.price_pnl.abs() > PARTED).sum()),
                "reasons": k.reason.value_counts().to_dict(), "pairs": (k.long + ">" + k.short).value_counts().to_dict(),
                "trade_by_year": {int(y): [len(g), float(g.net2.mean())] for y, g in k.groupby(k.entry.dt.year)}}
    return out


def hashes():
    """sha256 of every price and funding file the two coin lists name; an absent file has an empty hash."""
    out = []
    for dev in (True, False):
        part = pd.read_csv(ROOT / rh.spec(dev)["symbols"], dtype=str).fillna("")
        for v in rh.spec(dev)["venues"]:
            for k in sorted(set(part[v["name"]]) - {""}):
                for folder in (v["prices"], v["funding"]):
                    q = ROOT / "data" / folder / f"{k}.parquet"
                    out.append({"file": f"{folder}/{k}.parquet", "sha256": hashlib.sha256(q.read_bytes()).hexdigest() if q.exists() else ""})
    return pd.DataFrame(out)


def run():
    from lab.prereg import verify
    verify(LANE / "PREREG.md")
    out, u = LANE / "results", load()                            # every file is parsed before the one run is spent
    vset = [u.names.index(v) for v in rh.VENUES]
    launch, _ = launches(u, vset)
    if not hashes().equals(pd.read_csv(LANE / "data_manifest.csv").fillna("")):
        sys.exit("a data file differs from the frozen manifest; nothing read")
    n = len(events(u, vset, launch))
    files = json.loads((LANE / "inputs.json").read_text())
    if len(u.keys) != files["coins"] or n != files["events"]:
        sys.exit(f"inputs differ from the freeze: {len(u.keys)} coins, {n} events; nothing read")
    out.mkdir(exist_ok=True)
    try:
        (out / ".read_started").touch(exist_ok=False)
    except FileExistsError:
        sys.exit("already started once: this lane is read one time")
    got = books(u, vset, launch)
    for i, kind in enumerate(("daily", "trades")):
        pd.concat([v[i].assign(book=k) for k, v in got.items()]).to_csv(out / f"{kind}.csv.gz", index=i == 0, index_label="date" if i == 0 else None,
            float_format="%.7g", lineterminator="\n", compression={"method": "gzip", "mtime": 0})
    res = report(got, u)
    (out / "decision.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    if sys.argv[1:] == ["events"]:
        uu = load()
        vs = [uu.names.index(v) for v in rh.VENUES]
        la, back = launches(uu, vs)
        ev = events(uu, vs, la)
        print(ev.groupby([ev.listed.dt.year, "young"]).size().unstack(fill_value=0).to_string())
        print("from 2025:", ev[ev.listed >= DECIDE_FROM].groupby(["young", "old"]).size().to_dict())
        hashes().to_csv(LANE / "data_manifest.csv", index=False, lineterminator="\n")
        (LANE / "inputs.json").write_text(json.dumps({"coins": len(uu.keys), "events": len(ev)}) + "\n")
        print(json.dumps({"coins": len(uu.keys), "events": len(ev), "series held back (price older than funding)": back}))
    elif sys.argv[1:] == ["run"]:
        run()
    else:
        sys.exit(__doc__)
