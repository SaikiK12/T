"""Redeemable-token data helpers (REDEEMDATA, 2026-12-24).

Pure functions for the daily executable-quote fetch of `scripts/redeem_fetch.py`:
- ABI encoding and decoding of Multicall3 `aggregate3`, Curve `get_dy`, Uniswap v3 QuoterV2
  `quoteExactInputSingle`, Balancer V2 Vault `queryBatchSwap` and `getPoolTokens`, ERC-20 `balanceOf`;
- the exact block search (first block whose timestamp is at or after a target time);
- the quarter pool ranking (top pools by the token's balance) and the sell size of 10 ETH-equivalent.

No discount statistic is computed here: a quote's price is amount out over amount in, nothing more.
"""
from __future__ import annotations

import math
from typing import Callable, Iterable

from lab.waitprice import selector

MULTICALL3 = "0xcA11bde05977b3631167028862bE2a173976CA11"
SEL_AGG3 = selector("aggregate3((address,bool,bytes)[])")
QBS_SIG = "queryBatchSwap(uint8,(bytes32,uint256,uint256,uint256,bytes)[],address[],(address,bool,address,bool))"


def word(x: int) -> str:
    """One 32-byte ABI word, two's complement for negative integers."""
    if x < 0:
        x += 1 << 256
    if not 0 <= x < 1 << 256:
        raise ValueError("value does not fit in 32 bytes")
    return "%064x" % x


def addr_word(a: str) -> str:
    h = a.lower().replace("0x", "")
    if len(h) > 40:
        raise ValueError("address longer than 20 bytes")
    return h.rjust(64, "0")


def words(hexstr: str) -> list[int]:
    h = (hexstr or "").replace("0x", "")
    if not h or len(h) % 64:
        raise ValueError(f"bad ABI result ({len(h)} hex chars)")
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


def signed(x: int) -> int:
    return x - (1 << 256) if x >= 1 << 255 else x


def dec_uint(hexstr: str) -> int:
    return words(hexstr)[0]


def dec_address(hexstr: str) -> str:
    return "0x" + "%040x" % (words(hexstr)[0] & ((1 << 160) - 1))


def dec_address_array(hexstr: str) -> list[str]:
    w = words(hexstr)
    off = w[0] // 32
    return ["0x" + "%040x" % v for v in w[off + 1:off + 1 + w[off]]]


def dec_int_array(hexstr: str) -> list[int]:
    w = words(hexstr)
    off = w[0] // 32
    return [signed(v) for v in w[off + 1:off + 1 + w[off]]]


def dec_pool_tokens(hexstr: str) -> tuple[list[str], list[int]]:
    """Balancer V2 Vault getPoolTokens -> (token addresses lower case, balances)."""
    w = words(hexstr)
    t0, b0 = w[0] // 32, w[1] // 32
    toks = ["0x" + "%040x" % v for v in w[t0 + 1:t0 + 1 + w[t0]]]
    return toks, w[b0 + 1:b0 + 1 + w[b0]]


# ---- call encoders ----
def enc_aggregate3(calls: Iterable[tuple[str, str]]) -> str:
    """Multicall3 aggregate3([(target, allowFailure=true, callData)]) calldata."""
    calls = list(calls)
    heads, tails, off = [], [], 32 * len(calls)
    for target, data in calls:
        b = bytes.fromhex(data.replace("0x", ""))
        tup = addr_word(target) + word(1) + word(0x60) + word(len(b)) + b.hex() + "00" * ((-len(b)) % 32)
        heads.append(word(off))
        tails.append(tup)
        off += len(tup) // 2
    return SEL_AGG3 + word(0x20) + word(len(calls)) + "".join(heads) + "".join(tails)


def dec_aggregate3(hexstr: str) -> list[tuple[bool, str]]:
    """aggregate3 return data -> [(success, returnData hex)]."""
    b = bytes.fromhex((hexstr or "").replace("0x", ""))

    def u(pos: int) -> int:
        if pos + 32 > len(b):
            raise ValueError("aggregate3 result truncated")
        return int.from_bytes(b[pos:pos + 32], "big")

    arr = u(0)
    n = u(arr)
    base = arr + 32
    out = []
    for k in range(n):
        t = base + u(base + 32 * k)
        ok = bool(u(t))
        bo = t + u(t + 32)
        ln = u(bo)
        out.append((ok, "0x" + b[bo + 32:bo + 32 + ln].hex()))
    return out


def enc_balance_of(holder: str) -> str:
    return selector("balanceOf(address)") + addr_word(holder)


def enc_get_dy(i: int, j: int, dx: int, kind: str = "int128") -> str:
    """Curve get_dy; kind 'int128' (stableswap) or 'uint256' (cryptoswap, twocrypto-ng)."""
    if kind not in ("int128", "uint256"):
        raise ValueError(kind)
    return selector(f"get_dy({kind},{kind},uint256)") + word(i) + word(j) + word(dx)


def enc_quote_v2(token_in: str, token_out: str, amount: int, fee: int) -> str:
    """Uniswap v3 QuoterV2 quoteExactInputSingle((tokenIn, tokenOut, amountIn, fee, sqrtPriceLimitX96 = 0))."""
    return (selector("quoteExactInputSingle((address,address,uint256,uint24,uint160))") + addr_word(token_in)
            + addr_word(token_out) + word(amount) + word(fee) + word(0))


def enc_query_batch_swap(pool_id: str, asset_in: str, asset_out: str, amount: int) -> str:
    """Balancer V2 Vault queryBatchSwap(GIVEN_IN, [one step], [asset_in, asset_out], funds); same bytes as
    scripts/radar_machinery.enc_query_batch_swap."""
    pid = pool_id.lower().replace("0x", "").rjust(64, "0")
    head = word(0) + word(0xE0) + word(0x1E0) + addr_word("0x0") + word(0) + addr_word("0x0") + word(0)
    swaps = word(1) + word(0x20) + pid + word(0) + word(1) + word(amount) + word(0xA0) + word(0)
    assets = word(2) + addr_word(asset_in) + addr_word(asset_out)
    return selector(QBS_SIG) + head + swaps + assets


def enc_get_pool_tokens(pool_id: str) -> str:
    return selector("getPoolTokens(bytes32)") + pool_id.lower().replace("0x", "").rjust(64, "0")


def dec_amount_out(kind: str, hexstr: str) -> int:
    """Raw output amount of one quote: Curve and QuoterV2 return it in word 0; Balancer returns asset deltas
    [+amount in, -amount out]."""
    if kind == "balancer_v2":
        d = dec_int_array(hexstr)
        if len(d) != 2 or d[1] > 0:
            raise ValueError(f"unexpected Balancer deltas {d}")
        return -d[1]
    return words(hexstr)[0]


def quote_price(amount_in: int, amount_out: int) -> float:
    """Per-quote price: raw amount out per raw amount in (all tokens here have 18 decimals)."""
    if amount_in <= 0:
        raise ValueError("amount in must be positive")
    return amount_out / amount_in


def sell_amount(rate_raw: int | None, eth_eq: int = 10) -> int:
    """Token amount worth `eth_eq` ETH at the redemption rate (ETH per token, 1e18 scale); 10 tokens without a
    rate."""
    if not rate_raw:
        return eth_eq * 10**18
    return eth_eq * 10**36 // rate_raw


# ---- exact block search ----
def search_step(t: int, lo: int | None, hi: int | None, g: int, ts_g: int, bt: float,
                max_block: int) -> tuple[int | None, int | None, int | None]:
    """One step of the search for the first block with timestamp >= t.

    lo: largest block known with timestamp < t; hi: smallest block known with timestamp >= t; g: the block just
    read, ts_g its timestamp; bt: seconds per block for the secant step. Returns (lo, hi, next guess); the next guess
    is None when hi - lo == 1 (the answer is hi). Guesses never exceed max_block.
    """
    if ts_g >= t:
        hi = g if hi is None or g < hi else hi
    else:
        lo = g if lo is None or g > lo else lo
    if lo is not None and hi is not None and hi - lo <= 1:
        return lo, hi, None
    step = (t - ts_g) / bt
    cand = g + math.ceil(step) if ts_g < t else g + math.floor(step)
    if ts_g < t and cand <= g:
        cand = g + 1
    if ts_g >= t and cand >= g:
        cand = g - 1
    if lo is not None and cand <= lo:
        cand = lo + 1 if hi is None else (lo + hi) // 2
    if hi is not None and cand >= hi:
        cand = hi - 1 if lo is None else (lo + hi) // 2
    if cand > max_block:
        if lo is not None and lo >= max_block:
            raise ValueError("target time is after max_block")
        cand = max_block
    return lo, hi, cand


def find_block(t: int, get_ts: Callable[[int], int], guess: int, bt: float, max_block: int,
               max_steps: int = 64) -> int:
    """Sequential driver of search_step (the fetch batches the same steps across days)."""
    lo = hi = None
    g = min(guess, max_block)
    for _ in range(max_steps):
        lo, hi, g = search_step(t, lo, hi, g, get_ts(g), bt, max_block)
        if g is None:
            return hi
    raise RuntimeError("block search did not converge")


# ---- pool ranking ----
def rank_pools(balances: dict[str, int], top: int = 3, min_balance: int = 1) -> list[str]:
    """Pools ordered by the token's balance (largest first, ties by key), at most `top`, each >= min_balance."""
    ok = sorted(((b, k) for k, b in balances.items() if b is not None and b >= max(min_balance, 1)),
                key=lambda x: (-x[0], x[1]))
    return [k for _, k in ok[:top]]


def coverage_share(quoted: int, uncovered: int) -> float | None:
    """Share of the measured DEX balance held by the quoted pools; None when nothing is measured."""
    tot = quoted + uncovered
    return quoted / tot if tot > 0 else None


def period_starts(first: str, last: str) -> list[str]:
    """`first` (ISO date) and every quarter start (Jan/Apr/Jul/Oct 1) after it up to `last` inclusive."""
    y, m = int(first[:4]), int(first[5:7])
    out = [first]
    qm = ((m - 1) // 3) * 3 + 1
    while True:
        qm += 3
        if qm > 12:
            qm -= 12
            y += 1
        d = f"{y:04d}-{qm:02d}-01"
        if d > last:
            return out
        out.append(d)
