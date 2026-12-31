"""R1446 (M666), `experiments/announced_big/PREREG.md`: R1445's rule, unchanged, on the four large coins only, October to December 2026. Its frozen program does the work.

usage: python scripts/run_announced_big.py count | fetch [SEC] | past | read"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_announced_orders as ann  # noqa: E402

LANE, DATA = ROOT / "experiments/announced_big", ROOT / "data/hl_twap_big"
FIRST, LAST = "2026-10-01", "2026-12-27"
BIG = ["BTC", "ETH", "SOL", "HYPE"]


def use(first=FIRST, last=LAST):
    """Point the frozen program at this lane's files and days."""
    ann.DATA, ann.CACHE = DATA, {}
    ann.pick.__defaults__ = ann.daily_gain.__defaults__ = (first, last)


def orders():
    o, daily, ids, cost = ann.load()
    return ann.pick(o[o.coin.isin(BIG)], daily, {k: v for k, v in ids.items() if k in BIG}), cost


def report(p, prices, cost, fresh=None):
    r, missed = ann.play(p, prices, cost)
    g, late = ann.daily_gain(r), p.assign(n=p.n + 5 * ann.M)
    out = [f"WORD: {ann.word(g)}", ann.show("THE RULE", r, missed), "  by month, $ a day: " + ", ".join(f"{m} {v:+.2f}" for m, v in g.groupby(g.index.str[:7]).mean().items())]
    out += [ann.show(f"  {c}", r[r.coin == c]) for c in BIG if (r.coin == c).any()]
    out += [ann.show("  5 bp more a round trip", ann.play(p, prices, {k: max(v, ann.FLOOR) + 5 for k, v in cost.items()})[0]), ann.show("  entry five minutes later", ann.play(late[late.e > late.n], prices, cost)[0]),
            ann.show("  without the account that sent the most", r[r.who != r.who.value_counts().index[0]]), ann.show("  without the five that sent the most", r[~r.who.isin(r.who.value_counts().index[:5])])]
    if fresh is not None:
        out.append(ann.show("  accounts that had no part in the first page", ann.play(p[p.who.isin(fresh)], prices, cost)[0]))
    return "\n".join(out), r


def count():
    use("2025-10-01", LAST)
    p, _ = orders()
    g = p.groupby(pd.to_datetime(p.start, unit="ms").dt.strftime("%Y-%m"))
    return pd.DataFrame({"orders": g.size(), "accounts": g.who.nunique()}).T.to_string()


def fetch(seconds=100.):
    use()
    return ann.fetch(seconds)


def fresh():
    return set(json.loads((LANE / "fresh_accounts.json").read_text()))


def past():
    """The twelve months already read, at Binance's opening prices."""
    use("2025-10-01", "2026-09-30")
    p, cost = orders()
    x = pd.read_parquet(DATA / "binance_minutes.parquet")
    px = {s: {int(t): (v, 1.) for t, v in zip(g.t, g.o)} for s, g in x.groupby("sym")}
    return report(p, lambda z: px[z.sym], cost, fresh())[0].split("\n", 1)[1]


def read():
    import freeze_lane
    use()
    if (LANE / "results/read.txt").exists():
        sys.exit("already read")
    if not (LANE / "PREREG.sha256").exists() or (LANE / "PREREG.sha256").read_text().split()[0] != freeze_lane.sha(LANE / "PREREG.md"):
        sys.exit("not frozen")
    for f, h in json.loads((LANE / "inputs.json").read_text()).items():
        if freeze_lane.sha(ROOT / f) != h:
            sys.exit(f"{f} changed since the freeze")
    p, cost = orders()
    if ann.absent(ann.windows(p)):
        sys.exit("windows of prices still to fetch")
    text, r = report(p, ann.candles, cost, fresh())
    text += f"\n{int((r.bp < -9000).sum())} lines counted lost whole; {sum(json.loads((DATA / 'lighter' / f'{s}_{a}.json').read_text()) == [] for s, a in ann.windows(p))} windows of prices without a trade"
    (LANE / "results/read.txt").write_text(text + "\n")
    r.drop(columns="who").to_csv(LANE / "results/orders.csv", index=False)
    return text


if __name__ == "__main__":
    print({"count": count, "fetch": fetch, "past": past, "read": read}[sys.argv[1]](*sys.argv[2:]))
