"""GMX v1 (Arbitrum Vault 0x489ee077) position events: topics, decoding, pnl reconstruction, weekly panel.

New module of the DYN2 data unit DYN2V1 (2026-12-24, data/gmxv1_20261224). It edits no shared module and only reads
lab/rev3data.py (grid alignment, ranking) and lab/revdyn.py (TID cohort returns).

Units (gmx-contracts contracts/core/Vault.sol): every USD amount (size, collateral, fee, pnl) and every price is an
integer scaled by PRICE_PRECISION = 1e30; entryFundingRate is a cumulative borrowing rate scaled by
FUNDING_RATE_PRECISION = 1e6, so the pending borrowing fee of a position is size * (cum_now - entry) / 1e6 (Vault
getFundingFee). The Vault events are all non-indexed: topic0 is keccak-256 of the canonical signature and the data
holds 32-byte words in declaration order.

Pnl of a position change (Vault._reduceCollateral): a decrease of sizeDelta realises
sizeDelta * (price - averagePrice) / averagePrice for a long (the opposite sign for a short), the same quantity the
event's cumulative realisedPnl moves by; the `fee` of an increase or decrease is the margin fee plus the borrowing fee
accrued since the last change (Vault._collectMarginFees). A liquidation (LiquidatePosition) takes the whole remaining
collateral: net realised pnl = -collateral.
"""
import re

import numpy as np
import pandas as pd

E30 = 10 ** 30
FUNDING_PRECISION = 10 ** 6
VAULT = "0x489ee077994b6658eafa855c308275ead8097c4a"
POSITION_EVENTS = ("IncreasePosition", "DecreasePosition", "LiquidatePosition", "UpdatePosition", "ClosePosition")

# ---------------------------------------------------------------- keccak-256 (Ethereum's, not NIST SHA3-256)
_RC = (0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
       0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
       0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008)
_ROT = ((0, 36, 3, 41, 18), (1, 44, 10, 45, 2), (62, 6, 43, 15, 61), (28, 55, 25, 21, 56), (27, 20, 39, 8, 14))
_M64 = (1 << 64) - 1


def _rol(v, n):
    return ((v << n) | (v >> (64 - n))) & _M64 if n else v


def keccak256(data):
    """Keccak-256 digest (rate 136 bytes, padding 0x01 .. 0x80) of bytes or str."""
    if isinstance(data, str):
        data = data.encode()
    rate = 136
    msg = bytearray(data)
    msg.append(0x01)
    while len(msg) % rate:
        msg.append(0)
    msg[-1] |= 0x80
    st = [[0] * 5 for _ in range(5)]
    for off in range(0, len(msg), rate):
        for i in range(rate // 8):
            st[i % 5][i // 5] ^= int.from_bytes(msg[off + 8 * i:off + 8 * i + 8], "little")
        for rnd in range(24):
            c = [st[x][0] ^ st[x][1] ^ st[x][2] ^ st[x][3] ^ st[x][4] for x in range(5)]
            d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
            st = [[st[x][y] ^ d[x] for y in range(5)] for x in range(5)]
            b = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    b[y][(2 * x + 3 * y) % 5] = _rol(st[x][y], _ROT[x][y])
            st = [[b[x][y] ^ (~b[(x + 1) % 5][y] & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
            st[0][0] ^= _RC[rnd]
    return b"".join(st[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


def topic0(signature):
    return "0x" + keccak256(signature).hex()


# ---------------------------------------------------------------- event declarations from Vault.sol
_EVENT = re.compile(r"\bevent\s+(\w+)\s*\(([^)]*)\)\s*;", re.S)


def parse_events(source):
    """{name: [(type, field name), ...]} for every `event` declaration of a Solidity source (comments removed)."""
    src = re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", source, flags=re.S))
    out = {}
    for name, args in _EVENT.findall(src):
        fields = []
        for a in [x.strip() for x in args.split(",") if x.strip()]:
            parts = a.split()
            assert "indexed" not in parts, (name, a)      # the v1 Vault events have no indexed argument
            fields.append((parts[0], parts[-1]))
        out[name] = fields
    return out


def canonical(name, fields):
    return f"{name}({','.join(t for t, _ in fields)})"


def topic_map(events):
    """topic0 -> (name, fields) for parsed events."""
    return {topic0(canonical(n, f)): (n, f) for n, f in events.items()}


# ---------------------------------------------------------------- decoding
def _word(data, i):
    return int(data[2 + 64 * i:2 + 64 * (i + 1)], 16)


def decode_value(typ, w):
    if typ == "address":
        return "0x" + format(w & ((1 << 160) - 1), "040x")
    if typ == "bool":
        return bool(w)
    if typ.startswith("int") and w >= 1 << 255:
        return w - (1 << 256)
    if typ == "bytes32":
        return "0x" + format(w, "064x")
    return w


def decode_log(log, tmap):
    """One eth_getLogs entry -> dict (event, block, log_index, tx, tx_index + decoded fields), or None if not mapped."""
    t = log["topics"][0].lower()
    if t not in tmap:
        return None
    name, fields = tmap[t]
    data = log["data"]
    assert len(data) == 2 + 64 * len(fields), (name, len(data))
    out = {"event": name, "block": int(log["blockNumber"], 16), "log_index": int(log["logIndex"], 16),
           "tx": log["transactionHash"].lower(), "tx_index": int(log["transactionIndex"], 16)}
    for i, (typ, fname) in enumerate(fields):
        out[fname] = decode_value(typ, _word(data, i))
    return out


def pair_changes(rows):
    """Join each IncreasePosition / DecreasePosition with the UpdatePosition or ClosePosition that follows it in the
    same transaction for the same key (Vault._increasePosition / _decreasePosition emit them back to back), and keep
    LiquidatePosition alone. rows: decoded logs sorted by (block, log_index). Returns position-change dicts with the
    state after the change (size, collateral, averagePrice, entryFundingRate, reserveAmount, cum realisedPnl)."""
    out, pending = [], {}
    for r in rows:
        ev = r["event"]
        if ev in ("IncreasePosition", "DecreasePosition"):
            pending[(r["tx"], r["key"])] = r
        elif ev in ("UpdatePosition", "ClosePosition"):
            head = pending.pop((r["tx"], r["key"]), None)
            if head is None:
                continue                                    # orphan state event: counted by the caller
            c = dict(head)
            c["kind"] = "increase" if head["event"] == "IncreasePosition" else (
                "close" if ev == "ClosePosition" else "decrease")
            c["state_event"] = ev
            c["state_log_index"] = r["log_index"]
            for k in ("size", "collateral", "averagePrice", "entryFundingRate", "reserveAmount", "realisedPnl"):
                c["after_" + k] = r[k] if ev == "UpdatePosition" else (0 if k not in ("realisedPnl",) else r[k])
            if ev == "ClosePosition":
                c["closed_size"], c["closed_collateral"], c["closed_avg_price"] = r["size"], r["collateral"], r[
                    "averagePrice"]
            c["mark_price"] = r.get("markPrice")
            out.append(c)
        elif ev == "LiquidatePosition":
            c = dict(r)
            c["kind"] = "liquidation"
            c["state_event"] = None
            c["state_log_index"] = None
            c["sizeDelta"], c["collateralDelta"], c["fee"], c["price"] = r["size"], r["collateral"], None, r[
                "markPrice"]
            for k in ("size", "collateral", "averagePrice", "entryFundingRate", "reserveAmount"):
                c["after_" + k] = 0
            c["after_realisedPnl"] = r["realisedPnl"]
            out.append(c)
    return out, pending


def price_pnl(size_delta, avg_price, price, is_long):
    """USD pnl (1e30 units) realised by closing size_delta at price for a position of average price avg_price
    (Vault.getDelta: size * |price - avg| / avg, signed by direction)."""
    if avg_price == 0:
        return 0
    delta = size_delta * abs(price - avg_price) // avg_price
    up = price > avg_price
    return delta if up == bool(is_long) else -delta


def unrealized(size, avg_price, mark, is_long):
    """Unrealized pnl in USD of an open position marked at `mark` (floats, USD and USD per token)."""
    size, avg_price, mark = np.asarray(size, float), np.asarray(avg_price, float), np.asarray(mark, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        d = np.where(avg_price > 0, size * (mark - avg_price) / avg_price, 0.0)
    return np.where(np.asarray(is_long, bool), d, -d)


def interp_ts(blocks, grid_blocks, grid_ts):
    """Block timestamps by linear interpolation between grid blocks with exact timestamps (rounded to seconds)."""
    return np.rint(np.interp(np.asarray(blocks, float), np.asarray(grid_blocks, float),
                             np.asarray(grid_ts, float))).astype(np.int64)


def reconstruct(ch):
    """Per-change accounting from the paired event table (USD floats, one row per change, sorted by block, log_index).

    Columns used: key, kind, size_delta, collateral_delta, fee, price, is_long, after_size, after_collateral,
    after_avg_price, after_entry_rate, realised_cum (the state event's cumulative realisedPnl; LiquidatePosition's own
    for a liquidation), liq_size, liq_collateral.
    Adds: before_* state (0 after a close or a liquidation: the Vault deletes the position), realised (price pnl of the
    change = the move of the cumulative realisedPnl), recon (sizeDelta * (price - avg) / avg signed, Vault.getDelta),
    fee_exact (the event's fee plus any fee taken from collateral when usdOut <= fee: Vault._reduceCollateral emits
    usdOut - usdOutAfterFee), deposit (collateral in), withdrawal (USD paid out), q (realised - fee; -collateral for a
    liquidation), pos_seq (position number of the key), is_close."""
    c = ch.copy()
    end = c["kind"].isin(["close", "liquidation"])
    c["is_close"] = end
    c["realised_state"] = np.where(end, 0.0, c["realised_cum"])
    g = c.groupby("key", sort=False)
    c["pos_seq"] = g["is_close"].shift(1, fill_value=False).astype(int).groupby(c["key"], sort=False).cumsum()
    state = {"size": "after_size", "collateral": "after_collateral", "avg_price": "after_avg_price",
             "entry_rate": "after_entry_rate", "realised_state": "realised_state"}
    for k, col in state.items():
        prev = g[col].shift(1)
        c["before_" + k] = prev.where(g.cumcount() > 0, 0.0).fillna(0.0)
    liq = c["kind"] == "liquidation"
    dec = c["kind"].isin(["decrease", "close"])
    inc = c["kind"] == "increase"
    c["realised"] = np.where(dec, c["realised_cum"] - c["before_realised_state"], 0.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        d = np.where(c["before_avg_price"] > 0,
                     c["size_delta"] * (c["price"] - c["before_avg_price"]) / c["before_avg_price"], 0.0)
    c["recon"] = np.where(dec, np.where(c["is_long"], d, -d), 0.0)
    loss = np.maximum(-c["realised"], 0.0)
    gain = np.maximum(c["realised"], 0.0)
    partial = c["kind"] == "decrease"
    from_coll = np.where(partial, c["before_collateral"] - loss - c["collateral_delta"] - c["after_collateral"], 0.0)
    from_coll = np.where(np.abs(from_coll) < 1e-6, 0.0, from_coll)
    c["fee_exact"] = np.where(liq, np.nan, c["fee"].fillna(0.0) + np.maximum(from_coll, 0.0))
    usd_out = np.where(partial, gain + c["collateral_delta"],
                       np.where(c["kind"] == "close", c["before_collateral"] + c["realised"], 0.0))
    c["withdrawal"] = np.where(dec, np.maximum(usd_out - np.where(usd_out > c["fee"].fillna(0.0), c["fee"].fillna(0.0),
                                                                  0.0), 0.0), 0.0)
    c["deposit"] = np.where(inc, c["collateral_delta"], 0.0)
    c["q"] = np.where(liq, -c["liq_collateral"], c["realised"] - c["fee_exact"])
    return c


def week_of_block(blocks, boundary_blocks):
    """Week index of each block: the number of week boundaries whose first block is <= the block (boundary_blocks:
    the exact first block at or after the start of weeks 1, 2, ..., sorted). Block timestamps never decrease, so a
    block at or after a boundary's first block is at or after the boundary."""
    return np.searchsorted(np.asarray(boundary_blocks), np.asarray(blocks), side="right")


def boundary_index(ts, bounds):
    """For each change at ts, the boundaries T it covers until the key's next change at ts_next: T in (ts, ts_next]."""
    return np.searchsorted(bounds, ts, side="right")


def v1_grid(first_s, end_s, anchor_s=1690848000, week_s=7 * 86400):
    """Weeks [from, to) aligned on R933's grid (lab/rev3data.PRE[0] = 2023-08-01, a Tuesday, minus whole weeks), from
    the week holding first_s to end_s (exclusive, must be on the grid)."""
    assert (anchor_s - end_s) % week_s == 0
    k0 = -((anchor_s - first_s) // -week_s)             # ceil
    a = anchor_s - k0 * week_s
    rows = []
    while a < end_s:
        rows.append((a, a + week_s))
        a += week_s
    g = pd.DataFrame(rows, columns=["from", "to"])
    g.insert(0, "week", np.arange(len(g)))
    g["days"] = 7
    return g
