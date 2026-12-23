"""Price of waiting on redeemable assets (WAITPRICE, R885-R889): money formulas and small helpers.

Conventions
- discount d (bp) = 1e4 * (1 - P / (rate * P_underlying)): positive when the token trades below its redemption value.
- wait W (days): time from buying the token to holding the redeemed underlying.
- A buyer who pays 1 underlying on a DEX and receives q tokens worth rate each at redemption captures
  1e4 * (q * rate - 1) bp of the notional, before costs.
"""
from __future__ import annotations

import math
from typing import Sequence

BP = 1e4


def keccak256(data: bytes) -> bytes:
    """Keccak-256 (the Ethereum hash, original padding 0x01), pure Python; only used for 4-byte selectors."""
    rc = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
          0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
          0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
          0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
          0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
          0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
    rot = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
    m64 = (1 << 64) - 1

    def rol(x, n):
        return ((x << n) | (x >> (64 - n))) & m64 if n else x

    def f(a):
        for c_rc in rc:
            c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
            d = [c[(x - 1) % 5] ^ rol(c[(x + 1) % 5], 1) for x in range(5)]
            a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
            b = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    b[y][(2 * x + 3 * y) % 5] = rol(a[x][y], rot[x][y])
            a = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
            a[0][0] ^= c_rc
        return a

    rate = 136
    p = bytearray(data)
    p.append(0x01)
    while len(p) % rate:
        p.append(0)
    p[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        blk = p[off:off + rate]
        for i in range(rate // 8):
            a[i % 5][i // 5] ^= int.from_bytes(blk[8 * i:8 * i + 8], "little")
        a = f(a)
    return b"".join(a[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


def selector(signature: str) -> str:
    """4-byte function selector, 0x-prefixed hex, e.g. selector('getRate()') == '0x679aefce'."""
    return "0x" + keccak256(signature.encode()).hex()[:8]


def discount_bp(price: float, rate: float, underlying: float) -> float:
    """Discount to redemption value, bp: 1e4 * (1 - price / (rate * underlying))."""
    return BP * (1.0 - price / (rate * underlying))


def capture_bp(tokens_per_underlying: float, rate: float = 1.0) -> float:
    """Gross capture, bp of notional, of paying 1 underlying for q tokens that each redeem for `rate` underlying."""
    return BP * (tokens_per_underlying * rate - 1.0)


def predicted_wait_days(exit_wait_days: float, lag_days: float = 1.0, floor_days: float = 1.0) -> float:
    """Lido wait model frozen in the PREREG: max(exit queue wait, floor) + oracle/claim lag."""
    return max(float(exit_wait_days), floor_days) + lag_days


def trade_net_bp(capture: float, wait_days: float, funding_bp_day: float, perp_side_bp: float, dex_bp: float,
                 gas_bp: float, hazard_bp_day: float, mult: float = 1.0) -> float:
    """Net bp of notional for one hedged redemption trade.

    capture: gross capture (bp), already net of the DEX pool fee when it comes from an executable quote;
    funding_bp_day: funding received by the perp short (positive when longs pay);
    perp_side_bp: perp fee + half-spread per side (open and close are two sides);
    dex_bp: extra DEX cost (slippage beyond the quote); gas_bp: all transactions of the trade;
    hazard_bp_day: expected loss per day of the trade (venue and protocol), bp of notional.
    Costs (perp, DEX, gas) scale with mult; funding and hazard do not.
    """
    costs = mult * (2.0 * perp_side_bp + dex_bp + gas_bp)
    return capture + wait_days * funding_bp_day - costs - wait_days * hazard_bp_day


def per_capital_day(net_bp_notional: float, wait_days: float, capital_per_notional: float) -> float:
    """bp per day of capital: net bp of notional / (capital per unit notional * days locked)."""
    return net_bp_notional / (capital_per_notional * wait_days)


def entry_signal(d_bp: float, wait_days: float, hurdle_bp_day: float, cost_bp: float, funding_bp_day: float,
                 hazard_bp_day: float, capital_per_notional: float) -> bool:
    """Frozen rule: buy when d / W exceeds the capital hurdle plus costs per day of waiting.

    Expected net per notional = d + W * (funding - hazard) - cost; enter when it beats W * hurdle * capital.
    Equivalently d / W > hurdle * k + cost / W - funding + hazard, with k = capital per notional.
    """
    if not (wait_days > 0) or math.isnan(d_bp):
        return False
    return d_bp / wait_days > hurdle_bp_day * capital_per_notional + cost_bp / wait_days - funding_bp_day + hazard_bp_day


def newey_west_ols(y: Sequence[float], x: Sequence[float], lags: int | None = None) -> dict:
    """OLS y = a + b x with Newey-West (Bartlett) standard errors; lags default floor(4 (n/100)^(2/9))."""
    import numpy as np
    y = np.asarray(y, float)
    x = np.asarray(x, float)
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    u = y - X @ beta
    if lags is None:
        lags = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    g = X * u[:, None]
    s = g.T @ g
    for lag in range(1, lags + 1):
        w = 1.0 - lag / (lags + 1.0)
        gam = g[lag:].T @ g[:-lag]
        s += w * (gam + gam.T)
    v = xtx_inv @ s @ xtx_inv
    se = np.sqrt(np.diag(v))
    return {"n": n, "lags": lags, "a": float(beta[0]), "b": float(beta[1]), "se_a": float(se[0]),
            "se_b": float(se[1]), "t_b": float(beta[1] / se[1]) if se[1] > 0 else float("nan"),
            "resid_sd": float(u.std(ddof=2))}


def mde80_slope(resid_sd: float, x_sd: float, n: int, deff: float, z_alpha: float = 1.96,
                z_beta: float = 0.8416) -> float:
    """Minimum detectable slope at 80% power: (z_a + z_b) * resid_sd * sqrt(deff) / (sqrt(n) * x_sd)."""
    return (z_alpha + z_beta) * resid_sd * math.sqrt(deff) / (math.sqrt(n) * x_sd)


def ar1_deff(phi_x: float, phi_e: float) -> float:
    """Variance inflation of an OLS slope with AR(1) regressor and error: (1 + phi_x phi_e) / (1 - phi_x phi_e)."""
    r = phi_x * phi_e
    return (1.0 + r) / (1.0 - r)


def did(treat_pre: Sequence[float], treat_post: Sequence[float], ctrl_pre: Sequence[float],
        ctrl_post: Sequence[float]) -> float:
    """Difference in differences of means: (T_post - T_pre) - (C_post - C_pre)."""
    def mean(v):
        v = [float(a) for a in v]
        return sum(v) / len(v)
    return (mean(treat_post) - mean(treat_pre)) - (mean(ctrl_post) - mean(ctrl_pre))
