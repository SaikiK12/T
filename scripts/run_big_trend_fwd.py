"""R574 big_trend_fwd_v1: R573's book on Kraken's Bitcoin and Ether perps, from 2026-12-24, read on its dates only.

The positions come from `daily` and `book` of run_big_trend.py, frozen with R573. What changes: Kraken's hourly closes, the funding Kraken really charged, 7 bp a fill. Beside it, never in a
decision: the same positions in steps of a tenth of the capital, cut to half of the capital, never short, and with a prop firm's costs (8.5 bp a fill, 30% a year on what is held, either way).

usage: python scripts/run_big_trend_fwd.py fetch FOLDER LAST_DAY      (LAST_DAY: one of the two of LOOKS, two days later at the earliest)
       python scripts/run_big_trend_fwd.py look FOLDER LAST_DAY       (once)
       python scripts/run_big_trend_fwd.py dry                        (2026-01 to 2026-09-30, held and seen: the code's rehearsal)
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
from run_big_trend import daily, book  # noqa: E402

SYM = {"BTC": "PF_XBTUSD", "ETH": "PF_ETHUSD"}
START, WARM = "2026-12-24", 100                               # first day held; days of prices before it, for the signal
FILL, STOP = 7e-4, -0.20
LOOKS = ("2027-03-31", "2027-12-15")
EXP = ROOT / "experiments/big_trend_fwd_v1"
API = "https://futures.kraken.com"


def ask(url):
    return json.loads(subprocess.run(["curl", "-sS", "-m", "60", url], capture_output=True, text=True, check=True).stdout)


def fetch(folder, last):
    assert last in LOOKS, "not a look"
    assert pd.Timestamp.now("UTC").tz_localize(None) >= pd.Timestamp(last) + pd.Timedelta(hours=30), "the last day is not over"
    Path(folder).mkdir(parents=True, exist_ok=True)
    end = int(pd.Timestamp(last).timestamp()) + 30 * 3600     # to 06:00 the day after: the last fill
    for k, s in SYM.items():
        rows, a = [], int((pd.Timestamp(START) - pd.Timedelta(days=WARM)).timestamp())
        while a < end:
            b = min(a + 1900 * 3600, end - 1)
            rows += [(c["time"], float(c["close"])) for c in ask(f"{API}/api/charts/v1/trade/{s}/1h?from={a}&to={b}")["candles"]]
            a = b + 1
        pd.DataFrame(rows, columns=["t", "close"]).drop_duplicates("t").to_csv(Path(folder) / f"{k}.csv", index=False, lineterminator="\n")
        r = pd.DataFrame([(x["timestamp"], x["relativeFundingRate"]) for x in ask(f"{API}/derivatives/api/v4/historicalfundingrates?symbol={s}")["rates"]], columns=["at", "rate"])
        r["t"] = pd.to_datetime(r["at"], utc=True).map(lambda x: int(x.timestamp() * 1000))
        r[r.t < end * 1000][["t", "rate"]].to_csv(Path(folder) / f"{k}_funding.csv", index=False, lineterminator="\n")


def books(prices, funding, start, last):
    """prices and funding: hourly Series by coin (UTC; a rate is the hour's, as a share of the notional, paid by the longs when positive). One row a day held."""
    x = {k: daily(h) for k, h in prices.items()}
    f, c = pd.DataFrame({k: v[0] for k, v in x.items()}), pd.DataFrame({k: v[1] for k, v in x.items()})
    _, pos = book(f, c, pay=0.0)
    day = pd.date_range(start, last)
    assert day[-1] + pd.Timedelta(days=1) in f.index and f.loc[day[0]:].notna().all().all(), "a day without a price"
    px = f.ffill()
    ret = (px.shift(-1) / px - 1).reindex(day)
    g = {k: r.groupby((r.index - pd.Timedelta(hours=1)).normalize()) for k, r in funding.items()}                                       # stamps from 01:00 to 00:00, between two fills
    assert (pd.DataFrame({k: x.count() for k, x in g.items()}).reindex(day) >= 22).all().all(), "a day without its funding"
    rate = 24 * pd.DataFrame({k: x.mean() for k, x in g.items()}).reindex(day)                                                          # one or two stamps missing: the day's mean
    pos = pos.reindex(day)

    def one(p, fill, pay):
        p = p.copy()
        turn = p.diff().abs()
        turn.iloc[0] = p.iloc[0].abs()                        # the book is opened on the first day and pays for it
        return (p * ret).sum(axis=1) - pay(p) - fill * turn.sum(axis=1)

    real = lambda p: (p * rate).sum(axis=1)  # noqa: E731
    return pd.DataFrame({"book": one(pos, FILL, real), "steps of a tenth": one((pos * 10).round() / 10, FILL, real), "at most half": one(pos.mul((0.5 / pos.abs().sum(axis=1)).clip(upper=1), axis=0), FILL, real), "never short": one(pos.clip(lower=0), FILL, real),
                         "prop firm costs": one(pos, 8.5e-4, lambda p: p.abs().sum(axis=1) * 0.30 / 365), "size": pos.abs().sum(axis=1), "funding paid": real(pos)})


def fall(x):
    c = x.cumsum()
    return float((c - c.cummax().clip(lower=0)).min())


def table(y):
    out = {k: {"bp_day": 1e4 * y[k].mean(), "t": y[k].mean() / y[k].std() * len(y) ** 0.5, "up_days": float((y[k] > 0).mean()), "worst_day": y[k].min(), "best_day": y[k].max(),
               "skew": y[k].skew(), "largest_fall": fall(y[k]), "largest_day_share": y[k].max() / y[k].sum()} for k in y if k not in ("size", "funding paid")}
    return {"days": len(y), "word": "STOP" if fall(y["book"]) <= STOP else "GOES ON", "size": y["size"].mean(), "funding_paid_bp_day": 1e4 * y["funding paid"].mean(), **out}


def series(folder):
    f = lambda p, c: (lambda d: pd.Series(d[c].to_numpy(float), index=pd.to_datetime(d.t, unit="ms")).sort_index())(pd.read_csv(p))  # noqa: E731
    return {k: f(Path(folder) / f"{k}.csv", "close") for k in SYM}, {k: f(Path(folder) / f"{k}_funding.csv", "rate") for k in SYM}


def held():
    f = lambda p, c: (lambda d: pd.Series(d[c].to_numpy(float), index=pd.to_datetime(d.t, unit="ms")).sort_index()[:"2026-09-30"])(pd.read_parquet(p))  # noqa: E731
    d = ROOT / "data/kraken_hist/open"
    return {k: f(d / "candles_1h" / f"{s}.parquet", "close") for k, s in SYM.items()}, {k: f(d / "funding" / f"{s}.parquet", "rate") for k, s in SYM.items()}


def look(folder, last):
    assert last in LOOKS, "not a look"
    from lab.gate import go_real
    from lab.prereg import verify
    verify(EXP / "PREREG.md")
    spec = (EXP / "PREREG.md").read_text()
    for q in ("scripts/run_big_trend_fwd.py", "tests/test_big_trend_fwd.py", "scripts/run_big_trend.py"):
        assert hashlib.sha256((ROOT / q).read_bytes()).hexdigest() in spec, f"{q} changed since the freeze"
    y = books(*series(folder), START, last)                    # stops here, unread, if a day lacks its price or its funding
    res = EXP / "results"
    res.mkdir(exist_ok=True)
    (res / f".read_{last}").touch(exist_ok=False)
    out = {"last_day": last, **table(y), "gate": go_real(y["book"].to_numpy()), "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(folder).glob("*.csv"))}}
    before = res / f"days_{LOOKS[0]}.csv"
    if last != LOOKS[0] and before.exists():                   # has the venue rewritten its history since look 1?
        old = pd.read_csv(before, index_col=0, parse_dates=True)["book"]
        out["largest_change_since_look_1"] = float((y["book"].reindex(old.index) - old).abs().max())
    y.to_csv(res / f"days_{last}.csv", lineterminator="\n")
    (res / f"look_{last}.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "dry":
        print(json.dumps(table(books(*held(), "2026-01-05", "2026-09-28")), indent=1))
    else:
        look(sys.argv[2], sys.argv[3])
