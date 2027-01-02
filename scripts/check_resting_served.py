"""R1430: were the orders of R1425 really served? Page: experiments/resting_served/PREREG.md. Reads the public trades recorded on claude/xyz-trades-data, once, right after R1425's look.

A fill of R1425 says "a trade went 5 bp past the order in a four-hour bar with 3,000 dollars". Here an order of `SIZE` dollars is served when at least that much crossed strictly beyond its price during its bar: whoever trades beyond a price has first emptied it, our order included, wherever it stood in the queue.

usage: python scripts/check_resting_served.py TRADES_DIR"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import record_xyz_trades as rec                                                  # noqa: E402
import run_resting_fwd as fwd                                                    # noqa: E402
import run_resting_holiday as hol                                                # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402

LANE, PARENT = ROOT / "experiments/resting_served", ROOT / "experiments/resting_fwd/results/look.txt"
SIZE, ENOUGH = 700., 15                                                          # dollars: 30% of 2,000 euros; closures needed for a word
BEFORE = 60                                                                      # the recorder's minute 0 is 23:00 UTC on the eve


def beyond(trades, coin, side, price, k):
    """Dollars that crossed strictly beyond `price` during bar k (four hours, bar 1 starts with the closure). side +1: our purchase, reached by sellers."""
    first, usd = BEFORE + (k - 1) * 240, 0.
    for m in range(first, first + 240):
        for who, px, sz, *_ in trades.get((coin, m), ()):
            if who == ("A" if side > 0 else "B") and side * (px / price - 1) < -1e-9:   # an equal price, written by a logarithm, is not beyond
                usd += px * sz
    return usd


def heard(whole, k):
    first = BEFORE + (k - 1) * 240
    return sum(m in whole for m in range(first, first + 240)) >= 228             # 95% of the bar's minutes


def orders(p, start, bars):
    """R1425's fills of one closure with the order's price in dollars."""
    names, c, h, lo, m = w = hol.panel(p, start, bars)
    s, out = int(pd.Timestamp(start).value // 10 ** 6), []
    for n, side, k, bare in fwd.book(w, fwd.steps(p, start, names), fwd.dollars(p, start, names, bars + 1)):
        i = names.index(n)
        gap = max(side * (c[i, k - 1] - m[k - 1]) + fwd.AWAY, 0.)
        last = p[(p.coin == n) & (p.t < s)].sort_values("t").c.iloc[-1]          # column 0 of the panel: the last trade before the closure
        out.append((n, side, k, bare, last * np.exp((c[i, k - 1] - side * gap) / 1e4)))
    return out


def report(p, folder, days, known):
    """`known`: R1425's own accounts, bp by first closed day; its orders must be found again to the hundredth."""
    total, served, seen, asked, rows = [], [], 0, 0, []
    for start, bars in days:
        f = orders(p, start, bars)
        mine = fwd.SHARE * sum(x[3] - fwd.COST for x in f)
        if abs(mine - known[pd.Timestamp(start)]) > .01:
            sys.exit(f"{pd.Timestamp(start):%Y-%m-%d}: {mine:.2f} bp here, {known[pd.Timestamp(start)]:.2f} in R1425's look; nothing written")
        saturday = pd.Timestamp(start) + pd.Timedelta(days=(5 - pd.Timestamp(start).dayofweek) % 7)
        trades, whole = rec.load(Path(folder) / "trades" / f"{saturday:%Y-%m-%d}")   # a missing folder: nothing heard
        if not all(heard(whole, x[2]) for x in f):
            continue                                                             # a closure counts only if every bar with a fill was heard; without a fill it gives 0, as in R1425
        usd = [beyond(trades, n, side, price, k) for n, side, k, _, price in f]
        asked, seen = asked + len(f), seen + sum(u >= SIZE for u in usd)
        total.append(mine)
        served.append(fwd.SHARE * sum(x[3] - fwd.COST for x, u in zip(f, usd) if u >= SIZE))
        rows.append(f"  {pd.Timestamp(start):%Y-%m-%d} {len(f):2d} orders filled, {sum(u >= SIZE for u in usd):2d} served; account {total[-1]:+5.0f}, served {served[-1]:+5.0f}")
    a, b = pd.Series(total, dtype=float), pd.Series(served, dtype=float)
    if len(b) < ENOUGH:
        return f"none, {len(b)} closures heard"
    return "\n".join([f"word: {'SERVED' if rest.word(b) == 'PAYS' else 'NOT PROVEN'}", f"{len(b)} closures heard; {seen} of {asked} orders served ({seen / max(asked, 1):.0%})",
                      rest.line("as R1425 counts them", a), rest.line("served orders only", b), *rows])


def main(argv):
    page, out = LANE / "PREREG.md", LANE / "results/read.txt"
    if hashlib.sha256(page.read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page changed after its freeze")
    if not PARENT.exists():
        sys.exit("R1425 reads first")
    if out.exists():
        sys.exit("already read")
    if not (Path(argv[0]) / "trades").is_dir():
        sys.exit("no trades there")
    known = pd.read_csv(PARENT.with_name("closures.csv"), index_col=0, parse_dates=True).bp
    text = report(fwd.fetch(fwd.LAST)[0], argv[0], fwd.closures(), known)
    if text.startswith("none"):
        sys.exit(text + "; nothing written")
    out.parent.mkdir(exist_ok=True)
    out.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1:]) if len(sys.argv) == 2 else sys.exit(__doc__)
