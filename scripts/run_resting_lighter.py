"""R1423 (M645), `experiments/resting_lighter_v1/PREREG.md`: R1422's waiting orders, rule unchanged, in another platform's book (Lighter's share contracts, no fee), one read.

usage: python scripts/run_resting_lighter.py count     contracts and week-ends, no price printed
       python scripts/run_resting_lighter.py fetch     data/lighter_4h/bars.parquet, once the page is frozen
       python scripts/run_resting_lighter.py read      the answer, once"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_busy_weekend as busy                                                  # noqa: E402
import run_late_hours as late                                                    # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402

LANE, DATA = ROOT / "experiments/resting_lighter_v1", ROOT / "data/lighter_4h"
FIRST, LAST = "2025-12-05", "2026-11-06"
PAGE = 480 * rest.BAR                                                            # Lighter gives 480 bars a call


def universe():
    u = pd.read_csv(ROOT / "experiments/ltwknd_v1/universe.csv")
    return u[pd.to_datetime(u.created_at, unit="ms") < pd.Timestamp(LAST) - pd.Timedelta(days=6)]


def bars(ask, coin, market, start, end):
    """Lighter's candles as trade.xyz's: `n` is 1 when something traded. A candle opens at the last close, so only high, low and close are used."""
    out, s = {}, start
    while s < end:
        for x in ask("candles", market_id=int(market), resolution="4h", start_timestamp=s, end_timestamp=min(end, s + PAGE), count_back=0).get("c") or []:
            out[int(x["t"])] = (coin, int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x.get("v", 0)), int(float(x.get("v", 0)) > 0))
        s += PAGE
    return [v for t, v in sorted(out.items()) if t < end]


def fetch():
    from lab import carrylane
    end, rows = int(pd.Timestamp("2026-11-09 04:00").value // 10 ** 6), []
    for r in universe().itertuples():
        rows += bars(carrylane._lighter, r.coin, r.market_id, max(int(r.created_at) // rest.BAR * rest.BAR, int(pd.Timestamp("2025-11-20").value // 10 ** 6)), end)
    DATA.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns="coin t o h l c v n".split()).to_parquet(DATA / "bars.parquet", index=False)
    print(len(rows), "bars,", len(universe()), "contracts")


def count():
    u, days = universe(), busy.weekends(FIRST, LAST)
    born = pd.to_datetime(u.created_at, unit="ms")
    live = [int((born <= pd.Timestamp(f) - pd.Timedelta(days=6)).sum()) for f in days]
    print(len(u), "contracts,", len(days), "week-ends,", sum(x >= rest.LEAST for x in live), "with", rest.LEAST, "or more;", live)


def read(lane=LANE, bars_=None):
    out = Path(lane) / "results/read.txt"
    if hashlib.sha256((Path(lane) / "PREREG.md").read_bytes()).hexdigest() != (Path(lane) / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page changed after its freeze")
    if out.exists():
        sys.exit("already read")
    p, days = pd.read_parquet(DATA / "bars.parquet") if bars_ is None else bars_, busy.weekends(FIRST, LAST)
    text = rest.report(p, [f for f in days if not busy.LEARN[0] <= str(f) <= busy.LEARN[1]])[0]
    parts = (("last winter and spring", FIRST, "2026-04-24"), ("May to 11 September, the weeks that chose the rule on trade.xyz", *busy.LEARN), ("since 18 September", "2026-09-18", LAST))
    for name, a, b in parts:
        some = [f for f in days if a <= str(f) <= b]
        if len(rest.panel(p, some)) > 2:
            text += ["", name + ":"] + rest.report(p, some)[0][1:14]
    text += [""] + rest.controls(p, days)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    {"count": count, "fetch": fetch, "read": read}[sys.argv[1]]()
