"""Known-answer tests for lab/revgmx.py (GMX v2 units, interface pnl, EventEmitter decoding). Hand-computed cases."""
import unittest

from lab import revgmx


def _word(v):
    return (v % (1 << 256)).to_bytes(32, "big")


def _enc_str(s):
    b = s.encode()
    return _word(len(b)) + b + b"\0" * (-len(b) % 32)


def _enc_value(kind, v):
    if kind == "address":
        return b"\0" * 12 + bytes.fromhex(v[2:])
    return _word(int(v))


def _enc_kv_array(items, kind):
    elems = [_word(64) + _enc_value(kind, v) + _enc_str(k) for k, v in items.items()]
    head, off = b"", 32 * len(elems)
    for e in elems:
        head += _word(off)
        off += len(e)
    return _word(len(elems)) + head + b"".join(elems)


def _enc_items(items, kind):
    arr = _enc_kv_array(items, kind)
    return _word(64) + _word(64 + len(arr)) + arr + _word(0)


def _enc_event(name, groups):
    kinds = ("address", "uint", "int", "bool", "bytes32", "bytes", "string")
    parts = [_enc_items(groups.get(k, {}), k) for k in kinds]
    head, off = b"", 32 * len(parts)
    for p in parts:
        head += _word(off)
        off += len(p)
    ed = head + b"".join(parts)
    nm = _enc_str(name)
    return "0x" + (_word(0xABC) + _word(96) + _word(96 + len(nm)) + nm + ed).hex()


class RevGmxTest(unittest.TestCase):
    def test_usd_scale(self):
        self.assertEqual(revgmx.usd("1500000000000000000000000000000"), 1.5)      # 1.5e30 -> $1.50
        self.assertEqual(revgmx.usd(-2 * 10 ** 30), -2.0)

    def test_token_usd_without_decimals(self):
        # 1.5 USDC (6 decimals) = 1,500,000 base units; $1 per USDC -> price_raw = 1e(30-6)
        self.assertAlmostEqual(revgmx.token_usd(1_500_000, 10 ** 24), 1.5)
        # 0.002 ETH (18 decimals) = 2e15 wei at $3,000 -> price_raw = 3000e(30-18) = 3e15; value $6
        self.assertAlmostEqual(revgmx.token_usd(2 * 10 ** 15, 3 * 10 ** 15), 6.0)

    def test_interface_pnl(self):
        e = 10 ** 30
        r = {"realizedPnl": 100 * e, "realizedFees": 3 * e, "realizedSwapFees": 1 * e, "realizedPriceImpact": -2 * e,
             "realizedSwapImpact": e // 2, "positiveFundingFeesUsd": e // 4,
             "startUnrealizedPnl": 10 * e, "startUnrealizedFees": 2 * e}
        q = revgmx.qualifying_realized(r)              # 100 - 3 - 1 + (-2) + 0.5 + 0.25
        self.assertAlmostEqual(q, 94.75)
        u0 = revgmx.unrealized_net(r)                  # 10 - 2
        self.assertAlmostEqual(u0, 8.0)
        self.assertAlmostEqual(revgmx.mtm_pnl(q, u0, -5.0), 81.75)   # 94.75 + (-5) - 8

    def test_decode_event_log(self):
        acc = "0x" + "11" * 20
        mkt = "0x" + "22" * 20
        data = _enc_event("PositionDecrease", {
            "address": {"account": acc, "market": mkt},
            "uint": {"sizeDeltaUsd": 1234 * 10 ** 30, "executionPrice": 3 * 10 ** 15},
            "int": {"basePnlUsd": -7 * 10 ** 30},
            "bool": {"isLong": 1}})
        ev = revgmx.decode_event_log(data)
        self.assertEqual(ev["eventName"], "PositionDecrease")
        self.assertEqual(ev["address"], {"account": acc, "market": mkt})
        self.assertEqual(ev["uint"]["sizeDeltaUsd"], 1234 * 10 ** 30)
        self.assertEqual(ev["uint"]["executionPrice"], 3 * 10 ** 15)
        self.assertEqual(ev["int"]["basePnlUsd"], -7 * 10 ** 30)      # two's complement sign restored
        self.assertIs(ev["bool"]["isLong"], True)


if __name__ == "__main__":
    unittest.main()
