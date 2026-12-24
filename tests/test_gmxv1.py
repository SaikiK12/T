"""Known-answer tests for lab/gmxv1.py (DYN2V1): keccak topics, decoding, pnl reconstruction, weekly grid."""
import unittest

import numpy as np
import pandas as pd

from lab import gmxv1 as g1

E30 = 10 ** 30
VAULT_EVENTS = """
    event IncreasePosition(
        bytes32 key, address account, address collateralToken, address indexToken, uint256 collateralDelta,
        uint256 sizeDelta, bool isLong, uint256 price, uint256 fee
    );
    // a comment with event Fake(uint256 x);
    event UpdatePosition(bytes32 key, uint256 size, uint256 collateral, uint256 averagePrice, uint256 entryFundingRate,
        uint256 reserveAmount, int256 realisedPnl);
"""


def word(v):
    return format(v % (1 << 256), "064x")


def addr(a):
    return word(int(a, 16))


class TestKeccak(unittest.TestCase):
    def test_known_digests(self):
        self.assertEqual(g1.keccak256(b"").hex(),
                         "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
        self.assertEqual(g1.topic0("Transfer(address,address,uint256)"),
                         "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef")

    def test_vault_topics_observed_on_arbitrum(self):
        ev = g1.parse_events(VAULT_EVENTS)
        self.assertEqual(sorted(ev), ["IncreasePosition", "UpdatePosition"])
        self.assertEqual(g1.topic0(g1.canonical("IncreasePosition", ev["IncreasePosition"])),
                         "0x2fe68525253654c21998f35787a8d0f361905ef647c854092430ab65f2f15022")
        self.assertEqual(g1.topic0(g1.canonical("UpdatePosition", ev["UpdatePosition"])),
                         "0x25e8a331a7394a9f09862048843323b00bdbada258f524f5ce624a45bf00aabb")


class TestDecode(unittest.TestCase):
    def setUp(self):
        self.tm = g1.topic_map(g1.parse_events(VAULT_EVENTS))
        self.key = "0x" + "ab" * 32
        self.acc = "0x" + "11" * 20
        self.weth = "0x82af49447d8a07e3bd95bd0d56f35241523fbab1"

    def log(self, topic, words, li):
        return {"topics": [topic], "data": "0x" + "".join(words), "blockNumber": hex(100), "logIndex": hex(li),
                "transactionHash": "0x" + "cd" * 32, "transactionIndex": "0x1"}

    def test_increase_then_update_pairs(self):
        t_inc = [t for t, (n, _) in self.tm.items() if n == "IncreasePosition"][0]
        t_up = [t for t, (n, _) in self.tm.items() if n == "UpdatePosition"][0]
        inc = self.log(t_inc, [self.key[2:], addr(self.acc), addr(self.weth), addr(self.weth), word(1000 * E30),
                               word(10000 * E30), word(1), word(2000 * E30), word(10 * E30)], 5)
        up = self.log(t_up, [self.key[2:], word(10000 * E30), word(990 * E30), word(2000 * E30), word(123),
                             word(5 * 10 ** 18), word(-7 * E30)], 6)
        rows = [g1.decode_log(inc, self.tm), g1.decode_log(up, self.tm)]
        self.assertEqual(rows[0]["account"], self.acc)
        self.assertTrue(rows[0]["isLong"])
        self.assertEqual(rows[0]["sizeDelta"], 10000 * E30)
        self.assertEqual(rows[1]["realisedPnl"], -7 * E30)          # int256 two's complement
        ch, pending = g1.pair_changes(rows)
        self.assertEqual(len(ch), 1)
        self.assertEqual(pending, {})
        self.assertEqual(ch[0]["kind"], "increase")
        self.assertEqual(ch[0]["after_collateral"], 990 * E30)
        self.assertEqual(ch[0]["after_entryFundingRate"], 123)


class TestReconstruct(unittest.TestCase):
    def changes(self):
        # long ETH: open 10,000 USD at 2,000 with 1,000 collateral (fee 10); decrease 5,000 at 2,200 taking 100 out
        # (fee 5 + borrowing 1 = 6 taken from usdOut); close the rest 5,000 at 1,800 (fee 5).
        # then a second position on the same key: open 2,000 at 1,800 with 200 (fee 2), liquidated with 50 left.
        rows = [
            dict(kind="increase", size_delta=10000.0, collateral_delta=1000.0, fee=10.0, price=2000.0,
                 after_size=10000.0, after_collateral=990.0, after_avg_price=2000.0, after_entry_rate=100.0,
                 realised_cum=0.0),
            dict(kind="decrease", size_delta=5000.0, collateral_delta=100.0, fee=6.0, price=2200.0,
                 after_size=5000.0, after_collateral=890.0, after_avg_price=2000.0, after_entry_rate=120.0,
                 realised_cum=500.0),
            dict(kind="close", size_delta=5000.0, collateral_delta=0.0, fee=5.0, price=1800.0,
                 after_size=0.0, after_collateral=0.0, after_avg_price=0.0, after_entry_rate=0.0,
                 realised_cum=0.0),
            dict(kind="increase", size_delta=2000.0, collateral_delta=200.0, fee=2.0, price=1800.0,
                 after_size=2000.0, after_collateral=198.0, after_avg_price=1800.0, after_entry_rate=200.0,
                 realised_cum=0.0),
            dict(kind="liquidation", size_delta=2000.0, collateral_delta=50.0, fee=np.nan, price=1700.0,
                 after_size=0.0, after_collateral=0.0, after_avg_price=0.0, after_entry_rate=0.0,
                 realised_cum=0.0),
        ]
        c = pd.DataFrame(rows)
        c["key"] = "k"
        c["is_long"] = True
        c["liq_size"] = np.where(c.kind == "liquidation", c.size_delta, np.nan)
        c["liq_collateral"] = np.where(c.kind == "liquidation", c.collateral_delta, np.nan)
        return c

    def test_hand_computed(self):
        c = g1.reconstruct(self.changes())
        # cumulative realisedPnl of the close is position.realisedPnl after the decrease: 500 - 500 = 0
        self.assertEqual(list(c.realised.round(6)), [0.0, 500.0, -500.0, 0.0, 0.0])
        # Vault.getDelta: 5,000 x (2,200 - 2,000) / 2,000 = +500; 5,000 x (1,800 - 2,000) / 2,000 = -500
        self.assertEqual(list(c.recon.round(6)), [0.0, 500.0, -500.0, 0.0, 0.0])
        self.assertEqual(list(c.fee_exact.round(6)[:4]), [10.0, 6.0, 5.0, 2.0])
        # net realised: -fee on opens; +500 - 6; -500 - 5; liquidation loses the remaining 50 of collateral
        self.assertEqual(list(c.q.round(6)), [-10.0, 494.0, -505.0, -2.0, -50.0])
        self.assertEqual(list(c.deposit.round(6)), [1000.0, 0.0, 0.0, 200.0, 0.0])
        # paid out: (500 + 100) - 6 = 594; close: collateral 890 - 500 loss = 390, minus fee 5 = 385
        self.assertEqual(list(c.withdrawal.round(6)), [0.0, 594.0, 385.0, 0.0, 0.0])
        # a position's net realised equals withdrawals - deposits: 979 - 1000 = -21
        first = c.iloc[:3]
        self.assertAlmostEqual(first.q.sum(), first.withdrawal.sum() - first.deposit.sum())
        self.assertEqual(list(c.pos_seq), [0, 0, 0, 1, 1])
        self.assertEqual(list(c.before_size), [0.0, 10000.0, 5000.0, 0.0, 2000.0])

    def test_fee_from_collateral(self):
        # partial decrease with a loss and no collateral out: usdOut = 0 <= fee, so the Vault takes the fee (6) from
        # collateral and emits fee 0 (usdOut - usdOutAfterFee)
        c = self.changes().iloc[:2].copy()
        c.loc[1, ["collateral_delta", "fee", "price", "realised_cum", "after_collateral"]] = [0.0, 0.0, 1900.0,
                                                                                             -250.0, 734.0]
        r = g1.reconstruct(c)
        self.assertAlmostEqual(r.realised.iloc[1], -250.0)
        self.assertAlmostEqual(r.fee_exact.iloc[1], 6.0)         # 990 - 250 - 0 - 734
        self.assertAlmostEqual(r.q.iloc[1], -256.0)
        self.assertAlmostEqual(r.withdrawal.iloc[1], 0.0)

    def test_unrealized_signs(self):
        u = g1.unrealized([1000.0, 1000.0], [100.0, 100.0], [110.0, 110.0], [True, False])
        self.assertEqual(list(np.round(u, 9)), [100.0, -100.0])

    def test_price_pnl_integer(self):
        self.assertEqual(g1.price_pnl(5000 * E30, 2000 * E30, 2200 * E30, True), 500 * E30)
        self.assertEqual(g1.price_pnl(5000 * E30, 2000 * E30, 2200 * E30, False), -500 * E30)


class TestGrid(unittest.TestCase):
    def test_aligned_on_r933(self):
        g = g1.v1_grid(1629422695, 1690848000)                 # first v1 event 2021-08-20, end 2023-08-01
        self.assertEqual(int(g["to"].iloc[-1]), 1690848000)     # R933's week 0 starts here (lab/rev3data.PRE[0])
        self.assertTrue(((1690848000 - g["from"].values) % (7 * 86400) == 0).all())
        self.assertLessEqual(int(g["from"].iloc[0]), 1629422695)
        self.assertGreater(int(g["to"].iloc[0]), 1629422695)
        self.assertEqual(int(g["from"].iloc[0]), 1629158400)    # 2021-08-17, a Tuesday
        self.assertEqual(len(g), 102)

    def test_week_of_block(self):
        # first blocks of weeks 1 and 2 are 100 and 200: a block equal to a boundary's first block opens that week
        self.assertEqual(list(g1.week_of_block([50, 99, 100, 150, 199, 200, 250], [100, 200])), [0, 0, 1, 1, 1, 2, 2])

    def test_interp(self):
        self.assertEqual(list(g1.interp_ts([5, 10, 15], [0, 10, 20], [100, 200, 400])), [150, 200, 300])


if __name__ == "__main__":
    unittest.main()
