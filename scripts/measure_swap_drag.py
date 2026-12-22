"""M586 (PROP2): what holding a position overnight at FTMO costs, in Sharpe, and what a slow trend book keeps after it.

A side's markup is what both swaps leave to the firm: -(long + short) / 2, in % of the position a year (365 nights: a weekend is charged three).
A position held at volatility s loses markup / s of Sharpe. A trend book holds each market at 40% volatility and averages them (Moskowitz, Ooi and
Pedersen 2012); it runs at a lower volatility V, so its loss is mean(markup / s) x 0.40 / V.

usage: python scripts/measure_swap_drag.py FRED_FOLDER SPX.csv Time-Series-Momentum-Factors-Monthly.xlsx
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# ftmo.com/en/symbols, read in the browser on 2026-12-22: symbol, point, swap long, swap short in points a night
SWAPS = """AUDUSD 1e-5 -2.92 -6.72|EURUSD 1e-5 -8.5 0.2|GBPUSD 1e-5 -5.31 -4.8|NZDUSD 1e-5 -4.39 -0.07|USDCAD 1e-5 0.63 -11.79|USDCHF 1e-5 1.52 -14.7
USDJPY 1e-3 1.83 -19.74|EURJPY 1e-3 2.02 -11.87|GBPJPY 1e-3 5.3 -23.78|AUDJPY 1e-3 4.2 -13.98|EURGBP 1e-5 -7.06 0.02|EURCHF 1e-5 2.04 -13.82
US500 1e-2 -180.91 1.75|US100 1e-2 -708.96 26.31|GER40 1e-2 -501.46 -50.61|XAUUSD 1e-2 -75 -42|USOIL 1e-2 2.69 -23.27""".replace("\n", "|")
QUOTED = {"US500": 7323, "US100": 27557, "GER40": 25969, "XAUUSD": 3589.5, "USOIL": 83.1}        # price on the same page
ASSUMED_VOL = {"US100": 0.21, "GER40": 0.19, "XAUUSD": 0.15, "USOIL": 0.38}                       # not measured here
FRED = {"AUDUSD": "DEXUSAL", "EURUSD": "DEXUSEU", "GBPUSD": "DEXUSUK", "NZDUSD": "DEXUSNZ", "USDCAD": "DEXCAUS", "USDCHF": "DEXSZUS", "USDJPY": "DEXJPUS"}


def fred(folder, code):
    d = pd.read_csv(Path(folder) / f"{code}.csv")
    return pd.Series(pd.to_numeric(d.iloc[:, 1], errors="coerce").to_numpy(), index=pd.to_datetime(d.iloc[:, 0])).dropna()


def main():
    px = {k: fred(sys.argv[1], v) for k, v in FRED.items()}
    usd = lambda a: px[a + "USD"] if a + "USD" in px else 1 / px["USD" + a]
    for x in ("EURJPY", "GBPJPY", "AUDJPY", "EURGBP", "EURCHF"):
        px[x] = (usd(x[:3]) / usd(x[3:])).dropna()
    s = pd.read_csv(sys.argv[2])
    px["US500"] = pd.Series(s.iloc[:, 1].to_numpy(float), index=pd.to_datetime(s.iloc[:, 0]))
    rows = []
    for r in SWAPS.split("|"):
        k, pt, lo, sh = r.split()
        p = QUOTED.get(k) or px[k].iloc[-1]
        vol = ASSUMED_VOL.get(k) or float(np.log(px[k][px[k].index >= "2013"]).diff().std() * np.sqrt(252))
        b = [float(q) * float(pt) / p * 365 for q in (lo, sh)]
        rows.append((k, *b, -(b[0] + b[1]) / 2, vol, -(b[0] + b[1]) / 2 / vol, "assumed" if k in ASSUMED_VOL else ""))
    t = pd.DataFrame(rows, columns=["market", "long", "short", "markup", "vol", "sharpe_lost", "vol_is"]).set_index("market")
    print(t.map(lambda z: f"{z:.3f}" if isinstance(z, float) else z).to_string())
    drag = t.sharpe_lost.mean()
    print(f"mean Sharpe lost by a market held all year: {drag:.2f}; median {t.sharpe_lost.median():.2f}; without oil {t.sharpe_lost.drop('USOIL').mean():.2f}")
    d = pd.read_excel(sys.argv[3], sheet_name=0, header=None)
    k = pd.to_datetime(d[0], errors="coerce", format="mixed")
    head = d[k.isna()].iloc[-1].tolist()
    f = d[k.notna()].iloc[:, 1:].astype(float).set_index(pd.DatetimeIndex(k[k.notna()]))
    f.columns = [str(z) for z in head[1:]]
    print(f"AQR factor, {f.index[0]:%Y-%m} to {f.index[-1]:%Y-%m}: annual mean, volatility, Sharpe, t, monthly skew, Sharpe after the firm's holding cost")
    for a, b in (("1985", "2012"), ("2013", "2026"), ("2013", "2019"), ("2020", "2026")):
        for c in f.columns:
            z = f.loc[a:b, c].dropna()
            m, v = 12 * z.mean(), np.sqrt(12) * z.std()
            net = m / v - t.sharpe_lost.drop("USOIL").mean() * 0.40 / v
            print(f"  {a}-{b} {c:10s} {m:6.1%} {v:6.1%} {m / v:5.2f} t {m / v * np.sqrt(len(z) / 12):5.2f} skew {z.skew():5.2f} | {net:5.2f}")


if __name__ == "__main__":
    main()
