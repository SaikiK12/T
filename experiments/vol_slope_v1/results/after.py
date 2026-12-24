"""After the read of R594, described only: how much of the link between the slope and the index's next move rests on a few days, a year or the shocks, and what the slope leaves out. No rule is tried."""
import numpy as np
import pandas as pd

d = pd.read_csv(__file__.replace("after.py", "days.csv"), parse_dates=["day"])


def fit(x, L=5):
    X, y = np.c_[np.ones(len(x)), x.payment], x.move.to_numpy()
    a = np.linalg.inv(X.T @ X)
    b = a @ X.T @ y
    u = X * (y - X @ b)[:, None]
    v = sum((1 - j / (L + 1)) * (u[j:].T @ u[:len(u) - j] + (u[:len(u) - j].T @ u[j:] if j else 0)) for j in range(L + 1))
    e = np.sqrt(np.diag(a @ v @ a))
    return f"{len(x):5d} days: move = {1e4 * b[0]:+.0f} (error {1e4 * e[0]:.0f}) + {b[1]:+.2f} (error {e[1]:.2f}) x slope, bp a day"


for c, x in d.groupby("coin"):
    big = x.move.abs().rank(ascending=False)
    print(c, "all          ", fit(x))
    for lab, k in (("rebuilt      ", x.day < "2024-12-01"), ("from options ", x.day >= "2024-12-01"), ("less 10 days ", big > 10), ("less 50 days ", big > 50), ("options less 10", (x.day >= "2024-12-01") & (x[x.day >= "2024-12-01"].move.abs().rank(ascending=False).reindex(x.index) > 10)), ("slope above 0", x.payment > 0), ("slope under 0", x.payment < 0)):
        print(c, lab, fit(x[k]))
    for y, z in x.groupby(x.day.dt.year):
        print(c, y, "        ", fit(z))
    ahead = pd.DataFrame({"payment": x.payment, "move": x.move[::-1].rolling(7).mean()[::-1]}).dropna()
    print(c, "next 7 days  ", fit(ahead, 10))
    print(c, "each weekday less its own mean", fit(x[["payment", "move"]] - x.groupby(x.day.dt.weekday)[["payment", "move"]].transform("mean")))
    print(c, "by weekday from Monday (slope, next move): " + "; ".join(f"{1e4 * z.payment.mean():+.0f}, {1e4 * z.move.mean():+.0f}" for _, z in x.groupby(x.day.dt.weekday)))
    q = pd.qcut(x.payment, 5, labels=False)
    print(c, "fifths of slope, bp a day (slope, index's next move): " + "; ".join(f"{1e4 * z.payment.mean():+.0f}, {1e4 * z.move.mean():+.0f}" for _, z in x.groupby(q)))
    now = np.log(pd.read_parquet(f"data/vol_index/{c}_1h.parquet").pipe(lambda v: pd.Series(v.close.to_numpy(float), index=pd.to_datetime(v.t, unit="ms") + pd.Timedelta(hours=1))))
    now = now[now.index.hour == 9]
    now.index = now.index.normalize()
    z = x.set_index("day").assign(m5=now - now.rolling(5).mean(), m20=now - now.rolling(20).mean())
    for lab, k in (("rebuilt", z.index < "2024-12-01"), ("from options", z.index >= "2024-12-01")):
        X, y = np.c_[np.ones(k.sum()), z.loc[k, ["payment", "m5", "m20"]]], z.move[k].to_numpy()
        a = np.linalg.inv(X.T @ X)
        b = a @ X.T @ y
        u = X * (y - X @ b)[:, None]
        v = sum((1 - j / 6) * (u[j:].T @ u[:len(u) - j] + (u[:len(u) - j].T @ u[j:] if j else 0)) for j in range(6))
        print(c, lab, f"slope beside the index's distance to its means of 5 and 20 days: {b[1]:+.2f} (error {np.sqrt((a @ v @ a)[1, 1]):.2f})")
    print(c, "after costs, share of the total by year: " + ", ".join(f"{y} {v:.0%}" for y, v in (x.groupby(x.day.dt.year).net.sum() / x.net.sum()).items()), f"; best month {x.groupby(x.day.dt.to_period('M')).net.sum().max() / x.net.sum():.0%}")
    s = x.set_index("day")
    print(c, "always short before costs:", f"{1e4 * (s.payment - s.move).mean():+.1f}; without its 10 best and 10 worst days {1e4 * (s.payment - s.move).sort_values()[10:-10].mean():+.1f}")
