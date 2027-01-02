"""What a small account paid by Lighter's Liquidity Partner Program really earns (R1432): the weekly prize in LIT plus everything its trading made or lost, over the money it had on the platform.
Three public sources: the platform's weekly sheet of prizes (addresses shortened), its leaderboard (whole addresses), and each account's daily profit series. Only sums over the class are printed, never an address.

usage: python scripts/run_prize_quoters.py fetch         sheets, addresses, accounts and series, to data/lighter_prize/ ; prints counts only
       python scripts/run_prize_quoters.py design        the four learning weeks
       python scripts/run_prize_quoters.py read          the twelve weeks asked, once, after the freeze"""
import contextlib
import csv
import io
import json
import re
import ssl
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA, LANE = ROOT / "data/lighter_prize", ROOT / "experiments/prize_quoters_v1"
SHEET = "https://docs.google.com/spreadsheets/d/1_Jr4C94Q-F2DsVar_Tmc15SBGLc-lSVCjwgkQ6f_3po/"
REST = "https://mainnet.zklighter.elliot.ai/api/v1/"
WEEKS = [f"{d:%Y-%m-%d}" for d in pd.date_range("2026-08-24", "2026-12-14", freq="7D")]          # the Mondays a prize week starts, 17:00 UTC
LEARN, ASK = WEEKS[1:5], WEEKS[5:]                                              # a week is asked of the accounts paid the week before
SMALL = (200., 10000.)                                                          # dollars on the platform when the week starts
CASH = 1.21                                                                     # bp a day


def get(url, tries=6):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-reader"}), timeout=60, context=ssl.create_default_context()) as r:
                return r.read().decode()
        except OSError as e:
            last = e
            time.sleep(4 * (k + 1))
    raise last


def api(path):
    x = json.loads(get(REST + path))
    time.sleep(.35)
    return x


def short(a):
    return f"{a[:6]}...{a[-4:]}".lower()


def sheets():
    """{Monday: {short address: LIT}} from the tabs called Rewards."""
    t, out = get(SHEET + "htmlview"), {}
    for name, gid in re.findall(r'items\.push\(\{name: "Rewards ([^"]*)", pageUrl: "[^"]*?gid(?:\\x3d|=)(\d+)"', t):
        week = f"{pd.Timestamp(re.sub(r'(st|nd|rd|th)$', '', name.split(' - ')[0].strip()) + ' 2026'):%Y-%m-%d}"
        rows = list(csv.DictReader(get(f"{SHEET}export?format=csv&gid={gid}").splitlines()))
        out[week] = {r["L1 Address"].strip().lower(): float(r["Total LIT"].replace(",", "") or 0) for r in rows if r["L1 Address"].strip().lower().startswith("0x")}
        time.sleep(1.2)
    return out


def fetch():
    DATA.mkdir(parents=True, exist_ok=True)
    prize = sheets()
    (DATA / "prize.json").write_text(json.dumps(prize))
    want, found = {a for w in prize.values() for a in w}, {}
    for off in range(0, 100000, 100):                                           # by volume, so that the paid come early; those that left are there too
        e = api(f"pnlLeaderboard?time_window=all&sort_by=volume&sort_dir=desc&limit=100&offset={off}")["entries"]
        for x in e:
            if short(x["l1_address"]) in want:
                found.setdefault(short(x["l1_address"]), set()).add(x["l1_address"])
        if not e or len(found) == len(want):
            break
    one = {k: next(iter(v)) for k, v in found.items() if len(v) == 1}
    paid = sum(sum(w.values()) for w in prize.values())
    print(len(prize), "weeks;", len(want), "addresses paid;", len(one), "found;", len(found) - len(one), "with a double; LIT of the others:", round(1 - sum(w.get(k, 0) for w in prize.values() for k in one) / paid, 4))
    series, bad = [], 0
    for k, a in one.items():
        for s in api(f"accountsByL1Address?l1_address={a}")["sub_accounts"]:
            p = api(f"pnl?by=index&value={s['index']}&resolution=1d&start_timestamp={int(pd.Timestamp('2026-08-20').timestamp())}&end_timestamp={int(pd.Timestamp('2026-12-23').timestamp())}&count_back=200")["pnl"]
            bad += not p
            series += [dict(who=k, account=str(s["index"]), kind=s.get("account_type", -1), **x) for x in p]
    pd.DataFrame(series).fillna(0.).to_parquet(DATA / "series.parquet")
    c = api(f"candles?market_id={next(x['market_id'] for x in api('orderBooks')['order_books'] if x['symbol'] == 'LIT')}&resolution=1d&start_timestamp={int(pd.Timestamp('2026-08-20').timestamp() * 1000)}&end_timestamp={int(pd.Timestamp('2026-12-23').timestamp() * 1000)}&count_back=200")
    (DATA / "lit.json").write_text(json.dumps(c))
    print(len({x["account"] for x in series}), "accounts with a series,", bad, "without;", len(series), "days")


def weeks(series, prize, lit, which):
    """One line for an address and a week asked: dollars on its contracts accounts when the week starts (money in, less money out, plus all it made: the platform's own sum), the most it had there on a day of the week (money added on Wednesday works too), what trading made in the week, fees and hourly payments inside, and the prize of that week at the price of its payday.
    A prize week starts on Monday at 17:00 UTC, the series is daily: from Tuesday 00:00 to Tuesday 00:00."""
    s = series.assign(had=series.inflow - series.outflow + series.trade_pnl, day=pd.to_datetime(series.timestamp, unit="s"))
    made, had = (s.pivot_table(index="day", columns="account", values=c, aggfunc="last").sort_index().ffill().fillna(0.) for c in ("trade_pnl", "had"))
    owner = s.groupby("account").who.first()
    at = lambda x, t: x[x.index <= t].iloc[-1]
    out = []
    for w in which:
        a, b = pd.Timestamp(w) + pd.Timedelta(days=1), pd.Timestamp(w) + pd.Timedelta(days=8)
        gain, money = (at(made, b) - at(made, a)).groupby(owner).sum(), at(had, a).groupby(owner).sum()
        most = had[(had.index >= a) & (had.index <= b)].T.groupby(owner).sum().T.max()
        px = lit[lit.index < b].iloc[-1]                                        # Monday's last price: the prize is paid that day
        for who, was in prize[f"{pd.Timestamp(w) - pd.Timedelta(days=7):%Y-%m-%d}"].items():
            if was > 0 and who in money.index:
                out.append((w, who, money[who], max(most.get(who, 0.), money[who]), gain[who], prize[w].get(who, 0.) * px))
    return pd.DataFrame(out, columns=["week", "who", "start", "had", "made", "prize"])


def line(d):
    """The class as one account: bp a day of all its money, and what one of it out of two did."""
    net, had = (d.made + d.prize), d.had.sum()
    return (net.sum() / had / 7 * 1e4, d.prize.sum() / had / 7 * 1e4, d.made.sum() / had / 7 * 1e4, (net / d.had).median() / 7 * 1e4, (net > 0).mean())


def draws(d, n=4000, seed=1432):
    """The class's bp a day with its addresses drawn again, each with all its weeks: an account that quotes every week is one witness."""
    r, g = np.random.default_rng(seed), d.assign(net=d.made + d.prize).groupby("who")[["net", "had"]].sum().to_numpy()
    k = r.integers(0, len(g), (n, len(g)))
    return g[k, 0].sum(1) / g[k, 1].sum(1) / 7 * 1e4


def by_week(d):
    """The class's bp a day in each week: a bad week for all is one witness too. Mean, and the bounds one time in twenty beyond on each side."""
    w = np.array([line(x)[0] for _, x in d.groupby("week")])
    wide = {4: 2.35, 12: 1.80}.get(len(w), 1.80) * w.std(ddof=1) / np.sqrt(len(w))
    return w.mean(), w.mean() - wide, w.mean() + wide


def word(d):
    x, low, (_, down, up) = line(d), np.quantile(draws(d), .05), by_week(d)
    if x[0] >= 5 and x[3] > 0 and low > CASH and down > CASH:
        return "PAYS"
    return "LOSES" if x[0] <= 0 and up < 5 else "UNDECIDED"


def load():
    prize = json.loads((DATA / "prize.json").read_text())
    c = json.loads((DATA / "lit.json").read_text())["c"]
    lit = pd.Series([x["c"] for x in c], pd.to_datetime([x["t"] for x in c], unit="ms"))
    s = pd.read_parquet(DATA / "series.parquet")
    pools = s.kind == 2                                                         # a public pool: other people's money
    print(f"{s.account.nunique()} accounts of {s.who.nunique()} addresses, {len({a for w in prize.values() for a in w} - set(s.who))} addresses paid without a series; {s.account[pools].nunique()} public pools left out")
    return s[~pools & (s.timestamp % 86400 == 0)], prize, lit


def table(which):
    d = weeks(*load(), which)
    small = d[(d.start >= SMALL[0]) & (d.start <= SMALL[1])]
    show = lambda name, x: print(f"{name}: {len(x)} account-weeks of {x.who.nunique()} addresses, {x.had.median():,.0f} dollars the middle one | net {line(x)[0]:+.1f} bp a day = prize {line(x)[1]:+.1f} and trading {line(x)[2]:+.1f} | the middle account {line(x)[3]:+.1f}, {line(x)[4]:.0%} over zero")
    print(f"paid the week before: {len(d)} account-weeks; under {SMALL[0]:.0f} dollars {(d.start < SMALL[0]).sum()}, over {SMALL[1]:,.0f} {(d.start > SMALL[1]).sum()}")
    for w, x in small.groupby("week"):
        show(w, x)
    show("ALL SMALL", small)
    print("addresses drawn again: 5% to 95%", " to ".join(f"{q:+.1f}" for q in np.quantile(draws(small), [.05, .95])), "bp a day; the weeks' own mean and bounds:", " / ".join(f"{q:+.1f}" for q in by_week(small)))
    top = small.assign(net=small.made + small.prize).groupby("who").net.sum()
    show("without the one that made most", small[small.who != top.idxmax()])
    show("without the one that lost most", small[small.who != top.idxmin()])
    for a, b in ((200, 1000), (1000, 3000), (3000, 10000), (10000, 100000), (100000, 1e12)):
        x = d[(d.start >= a) & (d.start < b)]
        if len(x):
            show(f"  from {a:,.0f} to {b:,.0f} dollars", x)
    one = small[(small.start >= 1000) & (small.start < 3000)].groupby("who")[["made", "prize", "had"]].sum()
    each = (one.made + one.prize) / one.had / 7 * 1e4
    print(f"addresses with 1,000 to 3,000 dollars, all their weeks together: {len(each)}, the middle one {each.median():+.1f} bp a day, {(each >= 5).mean():.0%} at 5 or more, {(each <= -5).mean():.0%} at -5 or less")
    return small


def main(argv):
    if argv[0] == "fetch":
        return fetch()
    if argv[0] == "design":
        return table(LEARN)
    if not (LANE / "PREREG.sha256").exists() or (LANE / "results/read.txt").exists():
        raise SystemExit("read once, after the freeze")
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        small = table(ASK)
        print(f"on 2,000 euros: {line(small)[0] * .2:+.2f} euro a day (cash {CASH * .2:.2f})")
        print(word(small))
    (LANE / "results/read.txt").write_text(text.getvalue())
    print(text.getvalue(), end="")


if __name__ == "__main__":
    main(sys.argv[1:])
