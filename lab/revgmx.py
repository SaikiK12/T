"""GMX v2 units and event decoding for the REVERSE track (REV-DATA, 2026-12-23; data/rev_gmx_20261223).

Units (gmx-synthetics Precision): a USD value is an integer scaled by 1e30. A price is stored per token base unit,
price_raw = usd_per_token * 10**(30 - token_decimals), so amount_raw * price_raw / 1e30 is the amount's USD value
without needing the token's decimals.

Account pnl over a window follows the GMX interface's leaderboard (gmx-interface release,
src/context/SyntheticsStateContext/selectors/leaderboardSelectors.ts lines 137-145, fetched 2026-12-23 and hashed in
data/rev_gmx_20261223/manifest.jsonl): realized pnl minus fees and swap fees, plus price impact, swap impact and
positive funding received, plus the change in open positions' unrealized pnl net of unrealized fees.
"""
E30 = 10 ** 30


def usd(raw):
    """USD value of a 1e30-scaled integer (string or int)."""
    return int(raw) / E30


def token_usd(amount_raw, price_raw):
    """USD value of a token amount in base units at a GMX price per base unit."""
    return int(amount_raw) * int(price_raw) / E30


def qualifying_realized(r):
    """Realized part of the interface's totalQualifyingPnl for one periodAccountStats record, in USD."""
    return (usd(r["realizedPnl"]) - usd(r["realizedFees"]) - usd(r["realizedSwapFees"])
            + usd(r["realizedPriceImpact"]) + usd(r["realizedSwapImpact"]) + usd(r["positiveFundingFeesUsd"]))


def unrealized_net(r):
    """Unrealized pnl net of unrealized fees at a window's start, in USD."""
    return usd(r["startUnrealizedPnl"]) - usd(r["startUnrealizedFees"])


def mtm_pnl(q_realized, u_start, u_end):
    """Mark-to-market pnl of one window: realized qualifying pnl plus the change in net unrealized pnl."""
    return q_realized + u_end - u_start


def _w(b, i):
    return int.from_bytes(b[i:i + 32], "big")


def _str(b, at):
    n = _w(b, at)
    return b[at + 32:at + 32 + n].decode()


def _kv_array(b, at, kind):
    """Decode an ABI array of (string key, value) tuples starting at byte offset `at`."""
    n, base, out = _w(b, at), at + 32, {}
    for j in range(n):
        el = base + _w(b, base + 32 * j)
        key = _str(b, el + _w(b, el))
        v = _w(b, el + 32)
        if kind == "address":
            v = "0x" + b[el + 32 + 12:el + 64].hex()
        elif kind == "int" and v >= 1 << 255:
            v -= 1 << 256
        elif kind == "bool":
            v = bool(v)
        out[key] = v
    return out


def decode_event_log(data_hex):
    """Data of a GMX EventEmitter EventLog1/EventLog2 log: (address msgSender, string eventName, EventLogData).

    Returns the event name and the address, uint, int and bool items (single values, not the array items)."""
    b = bytes.fromhex(data_hex[2:] if data_hex.startswith("0x") else data_hex)
    out = {"eventName": _str(b, _w(b, 32))}
    ed = _w(b, 64)
    for k, kind in enumerate(("address", "uint", "int", "bool")):
        items = ed + _w(b, ed + 32 * k)
        out[kind] = _kv_array(b, items + _w(b, items), kind)
    return out
