"""LPPLS (log-periodic power law singularity) fits and the LPPLS confidence indicator.

Model (Filimonov and Sornette 2013, Physica A 392, arXiv:1108.0099 v3, sec. IV.1, eqs. 13-17):
    ln p(t) = A + B f + C1 g + C2 h,  f = (tc - t)^m,  g = f cos(omega ln(tc - t)),  h = f sin(omega ln(tc - t)),
with C1 = C cos(phi), C2 = C sin(phi) (eq. 12). The four linear parameters are slaved to (tc, m, omega) by the 4x4
normal equations (eq. 17), so the search runs over three nonlinear parameters only (eqs. 15-16).

Time is in bars. The last bar of a window is t2 = 0 and bar k back sits at t = -k, so tc - t = d + k, d = tc - t2 > 0.
`window_fits` fits every window ending at the same bar at once: the 13 sums of eq. 17 are cumulative sums over k, so a
window of n bars reads them at k = n - 1. The search is a coarse grid over (d, m, omega) with d <= 0.2 n, then one
local zoom grid around each window's best point. The confidence indicator (Sornette et al. 2015, the share of fitting
windows whose calibration passes the filter conditions, split by the sign of B) is `confidence`.
"""
import numpy as np

D_GRID = np.array([1, 2, 3, 5, 7, 10, 14, 19, 25, 32, 40, 48], dtype=float)  # tc - t2, bars
M_GRID = np.round(np.arange(0.05, 0.951, 0.10), 2)                          # 10 values
W_GRID = np.arange(2.0, 16.01, 1.0)                                          # 15 values
TC_SEARCH = 0.2                                                              # d <= 0.2 n in the search
ZOOM_D = np.array([0.7, 0.85, 1.0, 1.18, 1.4])
ZOOM_M = np.array([-0.05, -0.025, 0.0, 0.025, 0.05])
ZOOM_W = np.array([-0.5, -0.25, 0.0, 0.25, 0.5])

# Filter conditions for a qualified fit (frozen in experiments/x_bubble_v1/PREREG.md)
FILTER = {"m": (0.1, 0.9), "omega": (6.0, 13.0), "tc_frac": 0.1, "osc_min": 2.5, "damp_min": 0.8}


def basis(x, m, omega):
    """f, g, h of eq. 13 at x = tc - t > 0."""
    f = np.power(x, m)
    lx = np.log(x)
    return f, f * np.cos(omega * lx), f * np.sin(omega * lx)


def curve(x, m, omega, A, B, C1, C2):
    f, g, h = basis(x, m, omega)
    return A + B * f + C1 * g + C2 * h


def linear_params(x, y, m, omega):
    """Slaved (A, B, C1, C2) from the normal equations of eq. 17 and the residual sum of squares."""
    f, g, h = basis(np.asarray(x, float), m, omega)
    X = np.column_stack([np.ones_like(f), f, g, h])
    beta = np.linalg.solve(X.T @ X, X.T @ y)
    r = y - X @ beta
    return beta, float(r @ r)


def _solve(Mx, v, syy):
    """Batch 4x4 solves; returns beta (..., 4) and SSE = syy - beta . v (clipped at 0); singular systems get inf."""
    scale = np.maximum(np.abs(Mx[..., 0, 0]), 1.0)[..., None, None]
    Mr = Mx + np.eye(4) * 1e-12 * scale
    beta = np.linalg.solve(Mr, v[..., None])[..., 0]
    sse = np.maximum(syy - np.einsum("...i,...i->...", beta, v), 0.0)
    ok = np.all(np.isfinite(beta), axis=-1)
    return beta, np.where(ok, sse, np.inf)


def _normal(f, g, h, y, axis=-1):
    """Normal matrix and right-hand side of eq. 17 summed along `axis` (no cumulation)."""
    one = np.ones_like(f)
    cols = [one, f, g, h]
    Mx = np.stack([np.stack([np.sum(a * b, axis=axis) for b in cols], -1) for a in cols], -2)
    v = np.stack([np.sum(a * y, axis=axis) for a in cols], -1)
    return Mx, v


def window_fits(y_rev, windows):
    """Best concentrated fit for every window ending at the same bar.

    y_rev[k] = ln p at bar t2 - k (k = 0 is the last bar); len(y_rev) >= max(windows).
    Returns a dict of arrays over windows: n, d, m, omega, A, B, C1, C2, sse.
    """
    windows = np.asarray(windows, int)
    nmax = int(windows.max())
    y = np.asarray(y_rev[:nmax], float) - float(y_rev[0])
    k = np.arange(nmax, dtype=float)
    x = D_GRID[:, None] + k[None, :]                                   # (D, K)
    lx = np.log(x)
    F = np.exp(M_GRID[None, :, None] * lx[:, None, :])                 # (D, M, K)
    cw = np.cos(W_GRID[None, :, None] * lx[:, None, :])                # (D, W, K)
    sw = np.sin(W_GRID[None, :, None] * lx[:, None, :])
    f = F[:, :, None, :]                                               # (D, M, 1, K)
    g = f * cw[:, None, :, :]                                          # (D, M, W, K)
    h = f * sw[:, None, :, :]
    idx = windows - 1

    def cs(a):
        return np.cumsum(np.broadcast_to(a, g.shape), axis=-1)[..., idx]   # (D, M, W, nwin)

    Sf, Sg, Sh = cs(f), cs(g), cs(h)
    Sff, Sfg, Sfh = cs(f * f), cs(f * g), cs(f * h)
    Sgg, Sgh, Shh = cs(g * g), cs(g * h), cs(h * h)
    Syf, Syg, Syh = cs(f * y), cs(g * y), cs(h * y)
    N = np.broadcast_to(windows.astype(float), Sf.shape)
    Sy = np.broadcast_to(np.cumsum(y)[idx], Sf.shape)
    Syy = np.broadcast_to(np.cumsum(y * y)[idx], Sf.shape)
    Mx = np.stack([np.stack([N, Sf, Sg, Sh], -1), np.stack([Sf, Sff, Sfg, Sfh], -1),
                   np.stack([Sg, Sfg, Sgg, Sgh], -1), np.stack([Sh, Sfh, Sgh, Shh], -1)], -2)
    v = np.stack([Sy, Syf, Syg, Syh], -1)
    _, sse = _solve(Mx, v, Syy)                                        # (D, M, W, nwin)
    adm = D_GRID[:, None, None, None] <= TC_SEARCH * windows[None, None, None, :]
    sse = np.where(adm, sse, np.inf)
    out = {key: np.full(len(windows), np.nan) for key in ("n", "d", "m", "omega", "A", "B", "C1", "C2", "sse")}
    flat = sse.reshape(-1, len(windows))
    best = np.argmin(flat, axis=0)
    di, mi, wi = np.unravel_index(best, sse.shape[:3])
    for j, n in enumerate(windows):
        d0, m0, w0 = D_GRID[di[j]], M_GRID[mi[j]], W_GRID[wi[j]]
        dd = np.clip(d0 * ZOOM_D, 0.5, TC_SEARCH * n)
        mm = np.clip(m0 + ZOOM_M, 0.01, 0.99)
        ww = np.clip(w0 + ZOOM_W, 1.5, 16.5)
        D3, M3, W3 = np.meshgrid(dd, mm, ww, indexing="ij")
        D3, M3, W3 = D3.ravel(), M3.ravel(), W3.ravel()
        xx = D3[:, None] + k[None, :n]                                  # (P, n)
        fz, gz, hz = basis(xx, M3[:, None], W3[:, None])
        Mz, vz = _normal(fz, gz, hz, y[None, :n])
        bz, ssez = _solve(Mz, vz, np.full(len(D3), float(y[:n] @ y[:n])))
        b = int(np.argmin(ssez))
        out["n"][j], out["d"][j], out["m"][j], out["omega"][j] = n, D3[b], M3[b], W3[b]
        out["A"][j] = bz[b, 0] + float(y_rev[0])
        out["B"][j], out["C1"][j], out["C2"][j], out["sse"][j] = bz[b, 1], bz[b, 2], bz[b, 3], ssez[b]
    return out


def qualified(fit, filt=FILTER):
    """Boolean arrays (positive bubble, negative bubble) of fits that pass the filter conditions.

    m and omega in their ranges; 0 < tc - t2 <= tc_frac * n; oscillations (omega / 2 pi) ln((tc - t1) / (tc - t2))
    >= osc_min with tc - t1 = d + n - 1; damping m |B| / (omega |C|) >= damp_min, |C| = sqrt(C1^2 + C2^2).
    Positive bubble: B < 0 (log price accelerates up to tc); negative bubble: B > 0.
    """
    n, d, m, w, B = fit["n"], fit["d"], fit["m"], fit["omega"], fit["B"]
    C = np.hypot(fit["C1"], fit["C2"])
    with np.errstate(divide="ignore", invalid="ignore"):
        osc = w / (2 * np.pi) * np.log((d + n - 1) / d)
        damp = np.where(C > 0, m * np.abs(B) / (w * C), np.inf)
    ok = ((m >= filt["m"][0]) & (m <= filt["m"][1]) & (w >= filt["omega"][0]) & (w <= filt["omega"][1])
          & (d > 0) & (d <= filt["tc_frac"] * n) & (osc >= filt["osc_min"]) & (damp >= filt["damp_min"])
          & np.isfinite(fit["sse"]))
    return ok & (B < 0), ok & (B > 0)


def confidence(y_rev, windows, filt=FILTER):
    """(CI+, CI-): shares of windows whose best fit qualifies as a positive or a negative bubble."""
    fit = window_fits(y_rev, windows)
    pos, neg = qualified(fit, filt)
    return float(pos.mean()), float(neg.mean()), fit
