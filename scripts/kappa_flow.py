"""The feedback number kappa and the dealers' hedge impulse, hourly, from Deribit taker-signed option flow.

The lab's own quantity (docs/reviews/feedback_number_20261202.md). In one hour, the price moves with the order flow
that hits it: dP/P = lambda * (F + D + H), with
  F  outside flow (USD),
  D  the dealers' hedge of the options traded in the hour: dealers take the other side of every taker, so a taker who
     buys q options of delta Delta leaves the dealer short q*Delta and the dealer buys q*Delta coins; D = S * sum(q*Delta),
  H  the dealers' re-hedge of the options they already hold: H = -G * S^2 * (dP/P), with G the dealers' net gamma
     (coins per USD of price move).
Solving for dP/P:
  dP/P = lambda * (F + D) / (1 - kappa),   kappa = -lambda * G * S^2   (dimensionless).
kappa > 0 when dealers are short gamma (they chase the move), and the impact of any flow is multiplied by
1 / (1 - kappa). GEX alone is a multiplier with no direction; the signed flow D carries the direction. The mix the
model asks for is the product Z / (1 - kappa), with Z = lambda * D (the hedge impulse, a return).

Measured here, per coin and hour h (hour start t_h, ms):
  S      the Binance perp close at t_h (the bar that opens at t_h - 1 h)
  pos    each option's net taker position from its first trade in the held files to t_h (makers read as dealers,
         as in R292)
  G      sum over live options of (-pos) * gamma(S, K, T, IV), Black-Scholes on S at the option's last traded IV
         from before t_h within IV_DAYS (else the median of such IVs on the same expiry); IVs of 0 or at least
         IV_MAX percent are read as missing (docs/reviews/room_20261202/audit_flow_hourly.md); coins per USD
  gex1   G * S^2 * 0.01: USD the dealers must trade per 1% move (R292's GEX, hourly); gex1_ex from positions
         without block trades
  D      sum over options traded in hour h of (buy - sell) * delta at S(t_h) and the hour's own traded IV (else the
         IV rule of G), coins; D_usd = D * S; also without blocks. D is known at the end of hour h
  lam    Kyle lambda of the Binance perp: slope of the hourly log return on the hourly net taker flow
         (2 * taker buy quote volume - quote volume, USD), with an intercept, over the LAM_HOURS hours before h
  kappa  -lam * G * S^2;  Z = lam * D_usd;  impulse = Z / (1 - kappa)
lam uses Binance's flow alone. Binance carries part of the market, so lam is an upper bound on the impact of one
extra dollar traded anywhere, and kappa an upper bound too.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import exposure  # noqa: E402

H = 3_600_000
DAY = 86_400_000
IV_DAYS = 7
IV_MAX = 300.0
LAM_HOURS = 720
LAM_MIN = 600


def month_starts(t0, t1):
    """Month boundaries (ms) covering [t0, t1)."""
    a = pd.Timestamp(t0, unit="ms", tz="UTC")
    b = pd.Timestamp(t1, unit="ms", tz="UTC")
    edges = pd.date_range(a.normalize().replace(day=1), b + pd.offsets.MonthBegin(1), freq="MS", tz="UTC")
    ms = [max(int(e.value // 1_000_000), t0) for e in edges]
    ms = sorted(set(min(m, t1) for m in ms))
    return [(ms[i], ms[i + 1]) for i in range(len(ms) - 1) if ms[i + 1] > ms[i]]


def hourly_features(flow, S, t0, t1, iv_days=IV_DAYS, min_tau_h=0.0):
    """One row per hour start in [t0, t1). `flow`: rows of scripts/run_dealerflow.load_flow (instrument categorical);
    `S`: Series of the price at each hour start (index: t in ms). Options with less than `min_tau_h` hours to expiry
    at the hour start are left out of G (a variant), never out of D."""
    f = flow[flow.t < t1]
    code = f.instrument.cat.codes.to_numpy(np.int64)
    t = f.t.to_numpy(np.int64)
    net = (f.buy - f.sell).to_numpy(float)
    net_ex = net - (f.block_buy - f.block_sell).to_numpy(float)
    iv = f.iv.to_numpy(float)
    ncode = int(code.max()) + 1
    expiry = np.full(ncode, -1, np.int64)
    strike = np.full(ncode, np.nan)
    call = np.zeros(ncode, bool)
    first = np.full(ncode, np.iinfo(np.int64).max)
    expiry[code] = f.expiry_ms.to_numpy(np.int64)
    strike[code] = f.strike.to_numpy(float)
    call[code] = f.cp.to_numpy() == "C"
    np.minimum.at(first, code, t)

    pos = np.zeros(ncode)                                   # net taker position before the current month
    np.add.at(pos, code[t < t0], net[t < t0])
    pos_ex = np.zeros(ncode)                                # the same without block trades
    np.add.at(pos_ex, code[t < t0], net_ex[t < t0])
    last_iv = np.full(ncode, np.nan)                        # last valid IV and its hour, before the current month
    last_iv_t = np.full(ncode, np.iinfo(np.int64).min // 2)
    okiv = np.isfinite(iv) & (iv > 0) & (iv < IV_MAX)              # 0 and 999 are missing codes (room audit)
    pre = (t < t0) & okiv
    order = np.argsort(t[pre], kind="stable")
    last_iv[code[pre][order]] = iv[pre][order]
    last_iv_t[code[pre][order]] = t[pre][order]

    out = []
    for m0, m1 in month_starts(t0, t1):
        hours = np.arange(m0, m1, H, dtype=np.int64)
        nh = len(hours)
        live = np.flatnonzero((first < m1) & (expiry > m0))
        row = np.full(ncode, -1)
        row[live] = np.arange(len(live))
        inm = (t >= m0) & (t < m1)
        c, j = row[code[inm]], ((t[inm] - m0) // H).astype(np.int64)
        N = np.zeros((len(live), nh))
        NX = np.zeros((len(live), nh))
        np.add.at(N, (c, j), net[inm])
        np.add.at(NX, (c, j), net_ex[inm])
        P_end = pos[live][:, None] + np.cumsum(N, axis=1)
        P_start = np.column_stack([pos[live], P_end[:, :-1]])
        PX_end = pos_ex[live][:, None] + np.cumsum(NX, axis=1)
        PX_start = np.column_stack([pos_ex[live], PX_end[:, :-1]])

        # IV known at each hour start: the last valid IV from an earlier hour, within iv_days
        IVm = np.full((len(live), nh), np.nan)
        TVm = np.full((len(live), nh), np.iinfo(np.int64).min // 2, np.int64)
        sel = inm & okiv
        ordr = np.argsort(t[sel], kind="stable")
        cc, jj = row[code[sel]][ordr], ((t[sel][ordr] - m0) // H).astype(np.int64)
        IVm[cc, jj] = iv[sel][ordr]                         # within an hour, one row per instrument
        TVm[cc, jj] = t[sel][ordr]
        IVk = np.column_stack([last_iv[live], IVm[:, :-1]])
        TVk = np.column_stack([last_iv_t[live], TVm[:, :-1]])
        IVk = pd.DataFrame(IVk.T).ffill().to_numpy().T
        TVk = np.maximum.accumulate(TVk, axis=1)
        IVk = np.where(hours[None, :] - TVk <= iv_days * DAY, IVk, np.nan)

        T = (expiry[live][:, None] - hours[None, :]) / exposure.YEAR_MS
        alive = (T > 0) & (first[live][:, None] < hours[None, :] + H)
        # fallback: median IV over live options of the same expiry at the same hour
        ex = np.broadcast_to(expiry[live][:, None], IVk.shape)
        hh = np.broadcast_to(np.arange(nh)[None, :], IVk.shape)
        long = pd.DataFrame({"e": ex.ravel(), "h": hh.ravel(), "iv": np.where(alive, IVk, np.nan).ravel()})
        med = long.groupby(["e", "h"]).iv.transform("median").to_numpy().reshape(IVk.shape)
        IVu = np.where(np.isfinite(IVk), IVk, med)

        Sh = S.reindex(hours).to_numpy(float)
        g = exposure.greeks(np.broadcast_to(Sh[None, :], T.shape).ravel(), np.broadcast_to(strike[live][:, None], T.shape).ravel(),
                            np.where(alive, T, np.nan).ravel(), (IVu / 100).ravel(),
                            np.broadcast_to(call[live][:, None], T.shape).ravel())
        gam = g.gamma.to_numpy().reshape(T.shape)
        IVd = np.where(np.isfinite(IVm), IVm, IVu)          # D is complete at the hour's end: its own IV is known
        dlt = exposure.greeks(np.broadcast_to(Sh[None, :], T.shape).ravel(),
                              np.broadcast_to(strike[live][:, None], T.shape).ravel(), np.where(alive, T, np.nan).ravel(),
                              (IVd / 100).ravel(), np.broadcast_to(call[live][:, None], T.shape).ravel()
                              ).delta.to_numpy().reshape(T.shape)
        okg = np.isfinite(gam) & alive
        inG = okg & (T * exposure.YEAR_MS >= min_tau_h * H)
        G = np.sum(np.where(inG, -P_start * gam, 0.0), axis=0)
        G_ex = np.sum(np.where(inG, -PX_start * gam, 0.0), axis=0)
        absP = np.sum(np.where(alive, np.abs(P_start), 0.0), axis=0)
        dropped = np.sum(np.where(alive & ~okg, np.abs(P_start), 0.0), axis=0)
        okd = np.isfinite(dlt)
        D = np.sum(np.where(okd, N * dlt, 0.0), axis=0)
        DX = np.sum(np.where(okd, NX * dlt, 0.0), axis=0)
        traded = np.sum(np.abs(N), axis=0)
        traded_nodelta = np.sum(np.where(okd, 0.0, np.abs(N)), axis=0)
        out.append(pd.DataFrame({"t": hours, "S": Sh, "G": G, "G_ex": G_ex, "D": D, "D_ex": DX, "abs_pos": absP,
                                 "dropped_share": np.where(absP > 0, dropped / np.where(absP > 0, absP, 1), np.nan),
                                 "traded": traded, "traded_nodelta": traded_nodelta, "n_live": alive.sum(0)}))
        pos[live] = P_end[:, -1]
        pos_ex[live] = PX_end[:, -1]
        upd = np.isfinite(IVm)
        has = upd.any(1)
        lastcol = nh - 1 - np.argmax(upd[:, ::-1], axis=1)
        idx = live[has]
        last_iv[idx] = IVm[has, lastcol[has]]
        last_iv_t[idx] = TVm[has, lastcol[has]]
    d = pd.concat(out, ignore_index=True)
    d["gex1"] = d.G * d.S ** 2 * 0.01
    d["gex1_ex"] = d.G_ex * d.S ** 2 * 0.01
    d["D_usd"] = d.D * d.S
    d["D_ex_usd"] = d.D_ex * d.S
    return d


def perp_hourly(k):
    """Binance perp hourly bars (t = open, ms) -> one row per hour start h: S (close of the bar that opens at h - 1 h,
    i.e. the price at h), r (log return over the bar that opens at h), nf (that bar's net taker flow, USD), qv."""
    k = k.drop_duplicates("t").sort_values("t")
    k = k[(k["count"] > 0) & (k.close > 0)]
    full = pd.DataFrame({"t": np.arange(k.t.iloc[0], k.t.iloc[-1] + H, H, dtype=np.int64)})
    k = full.merge(k, on="t", how="left")
    c = k.close.to_numpy(float)
    prev = np.r_[np.nan, c[:-1]]
    return pd.DataFrame({"t": k.t.to_numpy(), "S": prev, "r": np.log(c / prev),
                         "nf": 2 * k.taker_buy_quote_volume.to_numpy(float) - k.quote_volume.to_numpy(float),
                         "qv": k.quote_volume.to_numpy(float)})


def kyle_lambda(p, hours=LAM_HOURS, need=LAM_MIN):
    """Per hour h: the OLS slope (with intercept) of r on nf over the `hours` bars before h (at least `need` valid),
    in log return per USD. Uses no bar at or after h."""
    r, x = p.r.to_numpy(float), p.nf.to_numpy(float)
    ok = np.isfinite(r) & np.isfinite(x)
    r0, x0 = np.where(ok, r, 0.0), np.where(ok, x, 0.0)

    def roll(a):
        cs = np.r_[0.0, np.cumsum(a)]
        i = np.arange(len(a))
        lo = np.maximum(i - hours, 0)
        return cs[i] - cs[lo]                                # sum over [h - hours, h)
    n, sx, sy = roll(ok.astype(float)), roll(x0), roll(r0)
    sxx, sxy = roll(x0 * x0), roll(x0 * r0)
    with np.errstate(invalid="ignore", divide="ignore"):
        cov = sxy - sx * sy / n
        var = sxx - sx * sx / n
        lam = np.where((n >= need) & (var > 0), cov / var, np.nan)
    return lam


def assemble(feat, perp, lam):
    """Join option features with the perp hour (same hour start) and lambda; add kappa, Z and the impulse."""
    p = perp.assign(lam=lam)
    d = feat.drop(columns=["S"]).merge(p, on="t", how="inner")
    d["kappa"] = -d.lam * d.G * d.S ** 2
    d["Z"] = d.lam * d.D_usd
    d["Z_ex"] = d.lam * d.D_ex_usd
    with np.errstate(invalid="ignore", divide="ignore"):
        d["impulse"] = d.Z / (1 - d.kappa)
    return d
