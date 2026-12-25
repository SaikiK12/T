"""Redeemable-token data helpers, extension venues (REDEEMEXT, 2026-12-25).

Pure functions for `scripts/redeem_ext_fetch.py`, which quotes Balancer V3, Fluid DEX and Uniswap v4 on the daily
blocks of REDEEMDATA (`data/redeem_20261224/blocks.csv`):
- event topics and log decoders: Uniswap v4 PoolManager `Initialize`, Balancer V3 Vault `PoolRegistered`, Fluid
  DexFactory `DexT1Deployed`;
- call encoders and decoders of the three quoters: V4Quoter `quoteExactInputSingle`, Balancer V3 Router
  `querySwapSingleTokenExactIn`, Fluid DexResolver `estimateSwapIn` and the same estimate path called on the DEX
  itself (`swapIn(..., to = 0x...dEaD)`, which reverts with `FluidDexSwapResult(amountOut)`);
- balance readers: Balancer V3 `getPoolTokenInfo`, Uniswap v4 token amounts held by a pool's liquidity (from the
  tick bitmap and the ticks' liquidityNet), Fluid reserves;
- Uniswap v4 hook permission flags (the PoolManager calls a hook on a swap only when its address has the bit set);
- the cross-venue pool ranking (`lab.redeem.rank_pools` on keys from every venue).

No discount statistic is computed here: a quote's price is amount out over amount in, nothing more.
"""
from __future__ import annotations

import math

from lab import redeem as R
from lab.waitprice import keccak256, selector


def topic(signature: str) -> str:
    return "0x" + keccak256(signature.encode()).hex()


T_V4_INIT = topic("Initialize(bytes32,address,address,uint24,int24,address,uint160,int24)")
T_BAL3_REG = topic("PoolRegistered(address,address,(address,uint8,address,bool)[],uint256,uint32,(address,address,"
                   "address),(bool,bool,bool,bool,bool,bool,bool,bool,bool,bool,address),(bool,bool,bool,bool))")
T_FLUID_DT1 = topic("DexT1Deployed(address,uint256,address,address)")
NATIVE_V4 = "0x0000000000000000000000000000000000000000"
NATIVE_FLUID = "0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"
ADDRESS_DEAD = "0x000000000000000000000000000000000000dEaD"
DYNAMIC_FEE = 0x800000
# Uniswap v4-core Hooks.sol permission bits (lowest 14 bits of the hook address)
HOOK_BITS = {"before_initialize": 13, "after_initialize": 12, "before_add_liquidity": 11, "after_add_liquidity": 10,
             "before_remove_liquidity": 9, "after_remove_liquidity": 8, "before_swap": 7, "after_swap": 6,
             "before_donate": 5, "after_donate": 4, "before_swap_returns_delta": 3, "after_swap_returns_delta": 2,
             "after_add_liquidity_returns_delta": 1, "after_remove_liquidity_returns_delta": 0}
SWAP_BITS = ("before_swap", "after_swap", "before_swap_returns_delta", "after_swap_returns_delta")
SEL_FLUID_SWAP_RESULT = selector("FluidDexSwapResult(uint256)")
Q96 = 1 << 96


def topic_addr(a: str) -> str:
    return "0x" + R.addr_word(a)


def _addr(w: int) -> str:
    return "0x" + "%040x" % (w & ((1 << 160) - 1))


# ---- log decoders ----
def dec_v4_initialize(log: dict) -> dict:
    """PoolManager Initialize(id indexed, currency0 indexed, currency1 indexed, fee, tickSpacing, hooks,
    sqrtPriceX96, tick)."""
    t = log["topics"]
    if t[0].lower() != T_V4_INIT:
        raise ValueError("not an Initialize log")
    w = R.words(log["data"])
    return {"pool_id": t[1].lower(), "currency0": _addr(int(t[2], 16)), "currency1": _addr(int(t[3], 16)),
            "fee": w[0], "tick_spacing": R.signed(w[1]), "hooks": _addr(w[2]), "sqrt_price_x96": w[3],
            "tick": R.signed(w[4]), "block": int(log["blockNumber"], 16)}


def dec_bal3_pool_registered(log: dict) -> dict:
    """Vault PoolRegistered(pool indexed, factory indexed, TokenConfig[] tokenConfig, swapFeePercentage,
    pauseWindowEndTime, roleAccounts (3 addresses), hooksConfig (10 bools + hooksContract), liquidityManagement
    (4 bools)). Data head: offset of tokenConfig, then 2 + 3 + 11 + 4 static words."""
    t = log["topics"]
    if t[0].lower() != T_BAL3_REG:
        raise ValueError("not a PoolRegistered log")
    w = R.words(log["data"])
    off = w[0] // 32
    n = w[off]
    toks = [{"token": _addr(w[off + 1 + 4 * k]), "token_type": w[off + 2 + 4 * k],
             "rate_provider": _addr(w[off + 3 + 4 * k]), "pays_yield_fees": bool(w[off + 4 + 4 * k])}
            for k in range(n)]
    hk = w[6:17]
    return {"pool": _addr(int(t[1], 16)), "factory": _addr(int(t[2], 16)), "tokens": toks, "swap_fee": w[1],
            "hooks_contract": _addr(hk[10]), "hook_flags": [bool(x) for x in hk[:10]],
            "block": int(log["blockNumber"], 16)}


def dec_fluid_dex_deployed(log: dict) -> dict:
    """DexFactory DexT1Deployed(dex indexed, dexId, supplyToken indexed, borrowToken indexed): token0, token1."""
    t = log["topics"]
    if t[0].lower() != T_FLUID_DT1:
        raise ValueError("not a DexT1Deployed log")
    return {"dex": _addr(int(t[1], 16)), "dex_id": R.words(log["data"])[0], "token0": _addr(int(t[2], 16)),
            "token1": _addr(int(t[3], 16)), "block": int(log["blockNumber"], 16)}


# ---- Uniswap v4 ----
def v4_pool_id(c0: str, c1: str, fee: int, spacing: int, hooks: str) -> str:
    """PoolId = keccak256(abi.encode(PoolKey))."""
    enc = R.addr_word(c0) + R.addr_word(c1) + R.word(fee) + R.word(spacing) + R.addr_word(hooks)
    return "0x" + keccak256(bytes.fromhex(enc)).hex()


def v4_hook_flags(hooks: str) -> dict:
    v = int(hooks, 16)
    return {k: bool(v >> b & 1) for k, b in HOOK_BITS.items()}


def v4_swap_pricing_unchanged(hooks: str, fee: int) -> bool:
    """True when the hook cannot change a swap's price: no hook, or a hook whose address has none of the four swap
    permission bits (v4-core only calls beforeSwap/afterSwap when the bit is set) on a static-fee pool."""
    if int(hooks, 16) == 0:
        return fee != DYNAMIC_FEE
    f = v4_hook_flags(hooks)
    return fee != DYNAMIC_FEE and not any(f[k] for k in SWAP_BITS)


def enc_v4_quote(c0: str, c1: str, fee: int, spacing: int, hooks: str, zero_for_one: bool, amount: int) -> str:
    """V4Quoter quoteExactInputSingle(((currency0, currency1, fee, tickSpacing, hooks), zeroForOne, exactAmount
    (uint128), hookData = empty bytes))."""
    if not 0 < amount < 1 << 128:
        raise ValueError("exactAmount must fit in uint128")
    sel = selector("quoteExactInputSingle(((address,address,uint24,int24,address),bool,uint128,bytes))")
    body = (R.addr_word(c0) + R.addr_word(c1) + R.word(fee) + R.word(spacing) + R.addr_word(hooks)
            + R.word(int(zero_for_one)) + R.word(amount) + R.word(0x100) + R.word(0))
    return sel + R.word(0x20) + body


def dec_v4_quote(hexstr: str) -> int:
    """(amountOut, gasEstimate) -> amountOut."""
    return R.words(hexstr)[0]


def enc_v4_bitmap(pool_id: str, word_pos: int) -> str:
    """StateView getTickBitmap(poolId, int16 wordPos)."""
    return selector("getTickBitmap(bytes32,int16)") + pool_id.lower().replace("0x", "").rjust(64, "0") + R.word(word_pos)


def enc_v4_tick_liquidity(pool_id: str, tick: int) -> str:
    """StateView getTickLiquidity(poolId, int24 tick) -> (liquidityGross, liquidityNet)."""
    return selector("getTickLiquidity(bytes32,int24)") + pool_id.lower().replace("0x", "").rjust(64, "0") + R.word(tick)


def enc_v4_slot0(pool_id: str) -> str:
    return selector("getSlot0(bytes32)") + pool_id.lower().replace("0x", "").rjust(64, "0")


def enc_v4_liquidity(pool_id: str) -> str:
    return selector("getLiquidity(bytes32)") + pool_id.lower().replace("0x", "").rjust(64, "0")


def v4_word_range(spacing: int) -> tuple[int, int]:
    """Bitmap word positions covering every usable tick (TickMath MIN_TICK..MAX_TICK = -887272..887272)."""
    lo = math.floor(-887272 / spacing)
    hi = math.floor(887272 / spacing)
    return lo >> 8, hi >> 8


def v4_ticks_from_bitmap(word_pos: int, bitmap: int, spacing: int) -> list[int]:
    return [((word_pos << 8) + b) * spacing for b in range(256) if bitmap >> b & 1]


def sqrt_at_tick(t: int) -> float:
    return 1.0001 ** (t / 2)


def v4_amounts(sqrt_price_x96: int, tick: int, liquidity: int, net: dict[int, int]) -> tuple[float, float]:
    """Token amounts (raw units, float) held by a concentrated-liquidity pool's positions, excluding uncollected fees.
    Walk up from the current price through initialized ticks (token0 above the price), then down (token1 below).
    `liquidity` is the in-range liquidity at the current tick and `net` maps initialized ticks to liquidityNet."""
    sp = sqrt_price_x96 / Q96
    a0 = a1 = 0.0
    up = sorted(t for t in net if t > tick)
    lv, s_lo = liquidity, sp
    for t in up:
        s_hi = sqrt_at_tick(t)
        a0 += lv * (1 / s_lo - 1 / s_hi)
        lv += net[t]
        s_lo = s_hi
    down = sorted((t for t in net if t <= tick), reverse=True)
    lv, s_hi = liquidity, sp
    for t in down:
        s_lo = sqrt_at_tick(t)
        a1 += lv * (s_hi - s_lo)
        lv -= net[t]
        s_hi = s_lo
    return a0, a1


# ---- Balancer V3 ----
def enc_bal3_query_exact_in(pool: str, token_in: str, token_out: str, amount: int, with_sender: bool = True) -> str:
    """Router querySwapSingleTokenExactIn(pool, tokenIn, tokenOut, exactAmountIn, [sender,] userData = empty).
    The Vault serves queries only when tx.origin == 0 (eth_call from the zero address)."""
    if with_sender:
        sel = selector("querySwapSingleTokenExactIn(address,address,address,uint256,address,bytes)")
        return (sel + R.addr_word(pool) + R.addr_word(token_in) + R.addr_word(token_out) + R.word(amount)
                + R.addr_word(NATIVE_V4) + R.word(0xC0) + R.word(0))
    sel = selector("querySwapSingleTokenExactIn(address,address,address,uint256,bytes)")
    return (sel + R.addr_word(pool) + R.addr_word(token_in) + R.addr_word(token_out) + R.word(amount)
            + R.word(0xA0) + R.word(0))


def enc_bal3_pool_token_info(pool: str) -> str:
    return selector("getPoolTokenInfo(address)") + R.addr_word(pool)


def dec_bal3_pool_token_info(hexstr: str) -> tuple[list[str], list[int]]:
    """Vault getPoolTokenInfo -> (tokens, balancesRaw); the TokenInfo array (3 static words each) is skipped."""
    w = R.words(hexstr)
    t0, b0 = w[0] // 32, w[2] // 32
    toks = [_addr(v) for v in w[t0 + 1:t0 + 1 + w[t0]]]
    return toks, w[b0 + 1:b0 + 1 + w[b0]]


# ---- Fluid DEX ----
def enc_fluid_estimate(dex: str, swap0to1: bool, amount: int) -> str:
    """DexResolver estimateSwapIn(dex, swap0to1, amountIn, amountOutMin = 0)."""
    return (selector("estimateSwapIn(address,bool,uint256,uint256)") + R.addr_word(dex) + R.word(int(swap0to1))
            + R.word(amount) + R.word(0))


def enc_fluid_swap_in_dead(swap0to1: bool, amount: int) -> str:
    """The resolver's own estimate path, on the DEX: swapIn(swap0to1, amountIn, 0, to = 0x...dEaD) reverts with
    FluidDexSwapResult(amountOut) instead of settling."""
    return (selector("swapIn(bool,uint256,uint256,address)") + R.word(int(swap0to1)) + R.word(amount) + R.word(0)
            + R.addr_word(ADDRESS_DEAD))


def dec_fluid_swap_result(hexstr: str) -> int:
    """Revert data FluidDexSwapResult(uint256 amountOut) -> amountOut."""
    h = (hexstr or "").lower()
    if not h.startswith(SEL_FLUID_SWAP_RESULT) or len(h) != 10 + 64:
        raise ValueError("not a FluidDexSwapResult revert")
    return int(h[10:], 16)


def enc_fluid_pool_reserves(dex: str) -> str:
    """DexReservesResolver getDexPoolReserves(dex)."""
    return selector("getDexPoolReserves(address)") + R.addr_word(dex)


def quarter(d: str) -> str:
    return d[:4] + "Q" + str((int(d[5:7]) - 1) // 3 + 1)
