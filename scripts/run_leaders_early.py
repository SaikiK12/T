"""R591: R300's rule (the day's strongest and weakest coins after the New York open) on the coins of 2017 to 2019, which it never read.
Protocol: experiments/leaders_early_v1/PREREG.md. The rule itself is the frozen code of scripts/run_leaders.py; only the prices change.

usage: python scripts/run_leaders_early.py fetch    the monthly files into data/spot_btc_1h (103 MB; each file checked against the archive's sum)
       python scripts/run_leaders_early.py build    hourly arrays from data/spot_btc_1h (Binance spot pairs quoted in bitcoin); prints counts, never a move
       python scripts/run_leaders_early.py power    the chance of each word, from the days already read on the 50 names of 2021 to 2026
       python scripts/run_leaders_early.py run      the read, once"""
import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_leaders as R  # noqa: E402

LANE, RAW, SEEN = ROOT / "experiments/leaders_early_v1", ROOT / "data/spot_btc_1h", ROOT / "experiments/leaders_fresh_v1/results"
START, STOP, OPEN = np.datetime64("2017-01-01"), 1095, 194          # to 2019-12-31 included; the exchange opened on 2017-07-14
TICK = 1e-8                                                        # the smallest price step of a pair quoted in bitcoin
FINE = .002                                                        # a name takes part when one price step is at most this share of its price
NOT_COINS = {"PAXBTC", "TUSDBTC", "BTCBBTC"}                         # two dollars and a copy of bitcoin: they rise when bitcoin falls, or never
HOLDS = 2.0                                                        # one named direction, one try


def fetch():
    import re
    import time
    from concurrent.futures import ThreadPoolExecutor

    import requests
    web, files = requests.Session(), "https://data.binance.vision/"
    RAW.mkdir(parents=True, exist_ok=True)

    def listing(prefix, folders):
        out, mark = [], ""
        while True:
            t = web.get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision", params={"prefix": prefix, "marker": mark, **({"delimiter": "/"} if folders else {})}, timeout=60).text
            got = re.findall(r"<Prefix>([^<]+)</Prefix>", t)[1:] if folders else re.findall(r"<Key>([^<]+)</Key>", t)
            out += got
            if "<IsTruncated>true" not in t:
                return out
            m = re.search(r"<NextMarker>([^<]+)", t)
            mark = m.group(1) if m else got[-1]

    def get(k):
        f = RAW / k.split("/")[-1]
        for j in range(5):
            if f.exists():
                return 1
            try:
                a = web.get(files + k, timeout=60)
                a.raise_for_status()
                assert hashlib.sha256(a.content).hexdigest() == web.get(files + k + ".CHECKSUM", timeout=60).text.split()[0]
                f.write_bytes(a.content)
            except Exception:
                time.sleep(2 ** j)
        return int(f.exists())
    pairs = [p.split("/")[-2] for p in listing("data/spot/monthly/klines/", True) if p.endswith("BTC/")]
    with ThreadPoolExecutor(16) as ex:
        keys = [k for x in ex.map(lambda n: listing(f"data/spot/monthly/klines/{n}/1h/", False), pairs) for k in x if k.endswith(".zip") and k[-11:-4] <= "2019-12"]
        print(len(pairs), "pairs,", len(keys), "files,", sum(ex.map(get, keys)), "held")


def build(raw=RAW):
    files = [f for f in sorted(raw.glob("*.zip")) if f.name.split("-1h-")[0] not in NOT_COINS]
    names = sorted({f.name.split("-1h-")[0] for f in files})
    c, v = (np.full((len(names), STOP * 24), np.nan, np.float64) for _ in range(2))
    for f in files:
        z = zipfile.ZipFile(f)
        t = np.loadtxt(io.StringIO(z.read(z.namelist()[0]).decode()), delimiter=",", usecols=(0, 4, 7), ndmin=2)
        h = ((t[:, 0] - START.astype("datetime64[ms]").astype(int)) // 3600000).astype(int)
        ok = (h >= 0) & (h < STOP * 24)
        i = names.index(f.name.split("-1h-")[0])
        c[i, h[ok]], v[i, h[ok]] = t[ok, 1], t[ok, 2]
    return names, c, v


def ny_hours():
    """Hours from 00:00 UTC to 10:00 New York for the days of 2017 to 2019; 0 when the NYSE is closed."""
    import pandas as pd
    from lab import sessions
    d = pd.date_range("2017-01-01", periods=STOP, tz="America/New_York") + pd.Timedelta(hours=10)
    k = (d.tz_convert("UTC").tz_localize(None).to_numpy() - (START + np.arange(STOP)).astype("datetime64[ns]")) // np.timedelta64(1, "h")
    return np.where(sessions._nyse_open_day(d)[0], k, 0).astype(int)


def books(c, v, fill=0, step=None):
    """R300's rule by the frozen code of R590, on these prices; a spot pair pays no funding. step: a name whose price step is above this share of its price at 10:00 New York is left out that day."""
    keep = R.DAY0, R.FIRST, R.END, R.ny_hours, R.load
    if step:                                                       # blanked on the bar of the decision only, so that no exit price is touched
        k = ny_hours()
        e = np.flatnonzero(k > 0) * 24 + k[k > 0] - 1
        c = c.copy()
        c[:, e] = np.where(TICK / c[:, e] <= step, c[:, e], np.nan)
    try:
        R.DAY0, R.FIRST, R.END, R.ny_hours, R.load = START, OPEN, STOP, ny_hours, lambda _: (c, v, np.zeros_like(c))
        return R.books(None, ["1-50"], fill)["1-50"]
    finally:
        R.DAY0, R.FIRST, R.END, R.ny_hours, R.load = keep


def word(g):
    t, se = R.nw(g), abs(g.mean() / R.nw(g))
    return "HOLDS" if t >= HOLDS else "REVERSED" if t <= -HOLDS else "ABSENT" if g.mean() + 1.96 * se < 36e-4 else "UNDECIDED"


def odds(g):
    """How much more likely the mean is under a true gain drawn evenly from half to all of the old one (36 to 72 bp) than under none."""
    se = abs(g.mean() / R.nw(g)) * 1e4
    m = np.linspace(36, 72, 37)
    return float(np.mean(np.exp(-((g.mean() * 1e4 - m) ** 2 - (g.mean() * 1e4) ** 2) / 2 / se ** 2)))


def chance(k, before=.45):
    return k * before / (k * before + 1 - before)


def show(label, rows):
    g, y = np.array([r[1] for r in rows]), (START + np.array([r[0] for r in rows])).astype("datetime64[Y]").astype(int) + 1970
    s = np.sort(g)[::-1] * 1e4
    print(f"{label:34s} {len(g)} days: {1e4 * g.mean():+.1f} bp a day (t {R.nw(g):+.2f}, error {1e4 * abs(g.mean() / R.nw(g)):.1f}) | long {1e4 * np.mean([r[3] for r in rows]):+.1f} short {1e4 * np.mean([r[4] for r in rows]):+.1f} | by year "
          + " ".join(f"{a} {1e4 * g[y == a].mean():+.1f}" for a in np.unique(y)) + f" | middle day {np.median(s):+.1f}, above zero {np.mean(g > 0):.0%}, deviation {s.std():.0f}, without the 10 best days {s[10:].sum() / len(s):+.1f}, without the 10 worst {s[:-10].sum() / len(s):+.1f}, best {s[0] / 100:+.0f}%, worst {s[-1] / 100:+.0f}%")


def counts():
    """What the book will hold, without any move: names with a book, trades, price steps."""
    names, c, v = build()
    ks = ny_hours()
    live = [int((np.nan_to_num(v[:, d * 24 + ks[d] - 1]) > 0).sum()) for d in np.flatnonzero(ks > 0)]
    r = books(c, v)
    y = (START + np.array([x[0] for x in r])).astype("datetime64[Y]").astype(int) + 1970
    print(f"{len(names)} pairs, {np.isfinite(c).sum()} hourly bars; names alive at 10:00 New York, by quarter of the days: {[round(np.mean(x)) for x in np.array_split(live, 10)]}")
    print(f"days with a book: {len(r)} " + ", ".join(f"{a}: {(y == a).sum()}" for a in np.unique(y)) + f"; first {START + r[0][0]}, last {START + r[-1][0]}; names ranked a day {np.mean([x[6] for x in r]):.0f}")
    step = np.array([TICK / c[i, x[0] * 24 + ks[x[0]] - 1] for x in r for i in x[8] + x[9]])
    print("price step over price of the names picked: middle {:.2%}; above 0.2% {:.0%}, above 0.5% {:.0%}, above 1% {:.0%}".format(np.median(step), *(np.mean(step > a) for a in (.002, .005, .01))))
    r = books(c, v, step=FINE)
    print(f"without names whose step is above 0.2% of the price: {len(r)} days with a book")


def power(n=4000):
    """Weeks of the old gains (R300's file, 2021 to 2026) drawn at random, as many days as this read has; `word` decides."""
    names, c, v = build()
    T = len(books(c, v, 0, FINE)) // 5 * 5
    g = np.array([float(r["gross"]) for r in csv.DictReader((ROOT / "experiments/intrars_v1/results/days.csv").open()) if r["strategy"] == "us10 n3 follow"])
    rng, e = np.random.default_rng(591), g - g.mean()
    for scale in (1, 1.3):
        for lab, m in (("nothing", 0), ("half of the old gain", 36e-4), ("the old gain", 72e-4)):
            x = [scale * e[(rng.integers(0, len(g) // 5, T // 5)[:, None] * 5 + np.arange(5)).ravel()] + m for _ in range(n)]
            w, o = np.array([word(a) for a in x]), np.array([odds(a) for a in x])
            print(f"{T} days, deviation {1e4 * scale * g.std():.0f}, {lab:21s}" + ", ".join(f"{s} {np.mean(w == s):.0%}" for s in ("HOLDS", "UNDECIDED", "ABSENT", "REVERSED")) + f"; odds: middle {np.median(o):.2f}")


def sealed(files):
    h = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    for k, x in json.loads((LANE / "inputs.json").read_text()).items():
        assert (h(ROOT / k) if k != "prices" else files) == x, k
    assert h(LANE / "PREREG.md") == (LANE / "PREREG.sha256").read_text().split()[0], "PREREG.md"
    assert not (LANE / "results/daily.csv").exists(), "already read"


def digest(names, c, v):
    return hashlib.sha256("\n".join(names).encode() + c.tobytes() + v.tobytes()).hexdigest()


def run():
    names, c, v = build()
    sealed(digest(names, c, v))
    r = books(c, v, 0, FINE)
    g = np.array([x[1] for x in r])
    show("the rule, fine price steps", r)
    print(f"ANSWER: {word(g)}; odds of a true gain of 36 to 72 bp against none: {odds(g):.2f}")
    late = books(c, v, 1, FINE)
    show("the same, filled one hour later", late)
    o = [odds(np.array([x[1] for x in b])) for b in (r, late)]
    print(f"one hour later: {word(np.array([x[1] for x in late]))}, odds {o[1]:.2f}; chance of the rule after the read, from 0.45: {chance(o[0]):.2f}, and {chance(o[1]):.2f} on the hour-later line")
    show("every name, coarse steps too", books(c, v))
    show("every name, one hour later", books(c, v, 1))
    p = np.array([x[10] for x in r])
    by = np.bincount(np.array([x[8] + x[9] for x in r]).ravel(), p.ravel(), len(names)) / 3 / len(r) * 1e4
    o = np.argsort(-np.abs(by))[:6]
    far = np.abs(p) >= .5
    print("largest names: " + ", ".join(f"{names[i]} {by[i]:+.1f}" for i in o) + f" bp a day; {far.sum()} positions of {p.size} moved by half or more and make {p[far].sum() / 3 / len(r) * 1e4:+.1f}")
    (LANE / "results/daily.csv").write_text("day,gain,long,short,names,distance,picks\n" + "".join(f"{START + x[0]},{x[1]:.6f},{x[3]:.6f},{x[4]:.6f},{x[6]},{x[7]:.4f},{' '.join(names[i] for i in x[8] + x[9])}\n" for x in r))


if __name__ == "__main__":
    {"fetch": fetch, "build": counts, "power": power, "run": run}[sys.argv[1]]()
