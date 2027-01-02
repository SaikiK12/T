"""R1440: hand-worked days for the rehearsal (constant age, Lighter's own prices, the words, the locks)."""
import gzip
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "scripts")]
import run_people_fwd as w  # noqa: E402

B, M, D = np.full(86_400, 100.0), np.full(1440, 100.0), "2027-01-05"
T0 = w.r.day_ms(D)


def tape(*rows):
    x = pd.DataFrame(rows, columns="s side price usd kind".split()); return x.assign(q=x.usd / x.price, t=(x.s * 1000).astype("int64"), id=[f"{i:03}" for i in range(len(x))]).sort_values(["s", "id"], kind="stable")


class Folder(unittest.TestCase):
    def setUp(self): self.d = tempfile.TemporaryDirectory(); self.p = Path(self.d.name)
    def tearDown(self): self.d.cleanup()


class Fair(Folder):
    def job(self, *trades):
        pd.DataFrame([(i, T0 + int(round(s * 1000)), p) for i, (s, p) in enumerate(trades)], columns=["i", "t", "p"]).to_parquet(self.p / f"BTC_{D}.parquet"); return "BTC", D, None, self.p

    def test_last_trade_exactly_300_ms_before(self):
        j = self.job((999.0, 101.0), (1000.2, 102.0), (1000.201, 103.0), (1000.45, 104.0)); x = tape((1000.5, "SELL", 99, 1, "RPI"), (1000.501, "SELL", 99, 1, "RPI"), (1000.9, "SELL", 99, 1, "RPI"), (1000.9, "SELL", 99, 1, "FILL"))
        np.testing.assert_allclose(w.fair(j, x, B, M), [102, 103, 104]); np.testing.assert_allclose(w.fair(j, x, B, M, 0), [104, 104, 104]); np.testing.assert_allclose(w.fair(j, x, B, M, 1000), [101, 101, 101])

    def test_without_a_copy_the_last_closed_second(self):
        b = B.copy(); b[999] = 110; b[1000] = 120; x = tape((1000.2, "SELL", 99, 1, "RPI"), (1001.29, "SELL", 99, 1, "RPI"), (1001.3, "SELL", 99, 1, "RPI")); m = M * 1.0
        want = [100, 110, 120]; k = b[[999, 1000, 1000]]; got = w.fair(("BTC", D, None, self.p), x, b, m); np.testing.assert_allclose(got, np.array(want) * w.r.fair(np.array([1000, 1001, 1001]), b, m, 1) / k)

    def test_the_premium_of_the_mark_is_kept(self): np.testing.assert_allclose(w.fair(("BTC", D, None, self.p), tape((1000.5, "SELL", 99, 1, "RPI")), B, M * 1.01), [101])

    def test_a_stale_copy_never_beats_a_later_closed_second(self):
        b = B.copy(); b[999] = 110; j = self.job((990.0, 90.0)); x = tape((1000.5, "SELL", 99, 1, "RPI")); self.assertAlmostEqual(w.fair(j, x, b, M)[0], 110 * w.r.fair(np.array([1000]), b, M, 1)[0] / 110)


class Play(unittest.TestCase):
    x = tape((1000.5, "SELL", 99.70, 3000, "RPI"), (1100.5, "BUY", 100.05, 9000, "RPI"), (1200.5, "BUY", 100.21, 9000, "RPI"), (1300.2, "SELL", 99.97, 500, "RPI"), (1302.0, "SELL", 99.5, 9000, "FILL"))

    def test_same_as_the_parent_when_the_price_is_the_same(self):
        sec = np.floor(self.x[self.x.kind == "RPI"].s.to_numpy()).astype(int); pd.testing.assert_frame_equal(w.play(self.x, B, w.r.fair(sec, B, M, 1)), w.g.play(self.x, B, M))

    def test_same_as_the_parent_on_a_thousand_made_up_trades(self):
        g = np.random.default_rng(7); k = 1000; s = np.sort(np.round(g.uniform(500, 3000, k), 1)); x = tape(*zip(s, g.choice(["BUY", "SELL"], k), g.choice([99.5, 99.7, 99.8, 99.97, 99.98, 100, 100.02, 100.03, 100.2, 100.3], k), g.choice([10, 49, 60, 300, 1000, 1960, 5000], k), g.choice(["RPI", "RPI", "FILL"], k)))
        sec = np.floor(x[x.kind == "RPI"].s.to_numpy()).astype(int); f = w.play(x, B, w.r.fair(sec, B, M, 1)); self.assertGreater(len(f), 90); pd.testing.assert_frame_equal(f, w.g.play(x, B, M))

    def test_half_and_beyond(self):
        f = np.full(4, 100.0); np.testing.assert_allclose(w.play(self.x, B, f, part=0.5).usd, [1500, 1500 / 99.8 * 100.02, 2000, 250]); y = tape((1000.5, "SELL", 99.70, 300, "RPI"), (1000.9, "SELL", 99.79, 400, "RPI")); self.assertEqual(w.play(y, B, f[:2], beyond=2.0).usd.tolist(), [300])
        self.assertEqual(w.play(self.x, B, f, beyond=2.0).t.tolist(), [1000.5, 1100.5]); self.assertEqual(w.play(self.x, B, f, beyond=11.0).t.tolist(), [])
        b = B.copy(); b[1010] = 7; self.assertEqual(w.play(self.x, b, f, wait=10).h[0], 7)


class Hedge(Folder):
    def hour(self, h, *rows):
        (self.p / D).mkdir(exist_ok=True)
        with gzip.open(self.p / D / f"{h:02}.best.csv.gz", "wt") as f: f.write("s,coin,bid,ask,deep_bid,deep_ask\n" + "\n".join(rows))
    def minutes(self, *rows): pd.DataFrame([(T0 // 1000 + 60 * k, float(p), u) for k, p, u in rows], columns=["t", "close", "usd"]).to_parquet(self.p / f"BTC_{D}.parquet")

    def test_bid_ask_depth_and_silence(self):
        self.minutes((0, 7, 1), (60, 200, 1), (62, 300, 1), (63, 9, 0)); self.hour(0, "0,BTC,99,101,1,1", "5,BTC,98,102,0,1", "5,ETH,1,2,1,1", "9,BTC,97,103,1,0"); sell, buy, ok = w.lighter("BTC", D, self.p, self.p)
        np.testing.assert_allclose(sell[[0, 4, 5, 9, 3599]], [99, 99, 98 * .9998, 97, 97]); np.testing.assert_allclose(buy[[0, 5, 9]], [101, 102, 103 * 1.0002]); self.assertTrue(ok[:3600].all() and not ok[3600:].any())
        np.testing.assert_allclose(sell[[3600, 3659, 3660, 3720, 3780, 86_399]], np.array([200, 200, 300, 300, 300, 300]) * .9999); np.testing.assert_allclose(buy[3600], 200.02)

    def one(self, x, *hours):
        for h, row in hours: self.hour(h, row)
        real = w.lighter
        with mock.patch.object(w.n, "day", lambda *a: (x, B, M)), mock.patch.object(w.n, "holes", lambda *a: 3), mock.patch.object(w, "lighter", lambda c, d, minutes: real(c, d, self.p, minutes)), mock.patch.object(w, "fair", lambda j, x, b, m, a=300: np.full((x.kind == "RPI").sum(), 100.0)): return w.day(("BTC", D, None, self.p), minutes=self.p)

    def test_a_lot_closed_at_lighters_prices(self):
        self.minutes((0, 70, 1), (100, 71, 1)); x = tape((1000.5, "SELL", 99.70, 5000, "RPI"), (4000.5, "BUY", 100.05, 9000, "RPI")); c = 2000 / 99.8; q = self.one(x, (0, "0,BTC,99.9,100.1,1,1"), (1, "0,BTC,99.8,100.3,1,1"))
        self.assertAlmostEqual(q["gain"], c * (99.9 - 99.8) + c * (100.02 - 100.3) - c * (99.8 + 100.02) * .5 / 1e4, 9); self.assertAlmostEqual(q["hedge at Binance"], c * .22 - c * (99.8 + 100.02) * 1.5 / 1e4, 9); self.assertEqual((q["services"], q["heard"], q["people"]), (2, 2, 14_000))

    def test_reads_what_the_recorder_writes(self):
        import record_lighter_best as rec
        r, t = rec.Best(), T0 + 5 * 3_600_000
        for s, b, a, d in ((-1, 90, 91, 9e9), (0, 100, 101, 9e9), (0.5, 100, 101, 9e9), (700, 100, 101, 100), (701, 104, 105, 9e9), (3599.9, 106, 107, 9e9), (3601, 1, 2, 9e9)): r.quote("BTC", b, a, d, d, int(t + s * 1000))
        self.assertEqual(rec.write(self.p, r, [(t - 5000, t + 3_600_500)]), 1); self.minutes((0, 70, 1)); sell, buy, ok = w.lighter("BTC", D, self.p, self.p); h = 5 * 3600
        np.testing.assert_allclose(sell[[h, h + 699, h + 700, h + 701, h + 3598, h + 3599]], [100, 100, 100 * .9998, 104, 104, 106]); np.testing.assert_allclose(buy[h + 3599], 107); self.assertEqual(ok.sum(), 3600)

    def test_the_hedge_is_two_seconds_after_the_second_of_the_service(self):
        self.minutes((0, 70, 1)); x = tape((1000.5, "SELL", 99.70, 5000, "RPI")); c = 2000 / 99.8; self.hour(23, "0,BTC,100,100,1,1"); q = self.one(x, (0, "0,BTC,1,2,1,1\n1002,BTC,99.9,100.1,1,1\n1003,BTC,3,4,1,1"))
        self.assertAlmostEqual(q["gain"], c * (99.9 - 99.8) - c * 100 * 15 / 1e4 - (2000 + c * 100) * .5 / 1e4, 9)

    def test_what_is_left_is_bought_back_at_the_ask(self):
        self.minutes((0, 70, 1)); x = tape((1000.5, "SELL", 99.70, 5000, "RPI")); c = 2000 / 99.8; q = self.one(x, (0, "0,BTC,99.9,100.1,1,1"), (23, "0,BTC,99.95,100.4,1,1"))
        self.assertAlmostEqual(q["gain"], c * (99.9 - 99.8) + c * (100 - 100.4) - c * 100 * 15 / 1e4 - (2000 + c * 100) * .5 / 1e4, 9)
        x = tape((1000.5, "BUY", 100.30, 5000, "RPI")); c = 2000 / 100.2; self.assertAlmostEqual(self.one(x)["gain"], c * (100.2 - 100.1) + c * (99.95 - 100) - c * 100 * 15 / 1e4 - (2000 + c * 100) * .5 / 1e4, 9)

    def test_an_hour_not_heard_takes_lighters_minute(self):
        self.minutes((0, 70, 1), (16, 99.6, 1), (66, 100.4, 1)); x = tape((1000.5, "SELL", 99.70, 5000, "RPI"), (4000.5, "BUY", 100.05, 9000, "RPI")); c = 2000 / 99.8; q = self.one(x, (0, "0,BTC,99.9,100.1,1,1"))
        self.assertAlmostEqual(q["gain"], c * (99.9 - 99.8) + c * (100.02 - 100.4 * 1.0001) - c * (99.8 + 100.02) * .5 / 1e4, 9); self.assertEqual(q["heard"], 1)


class Words(unittest.TestCase):
    def test_words(self):
        y = pd.Series(np.tile([1.0, 4.0], 45)); W = lambda y, k, look, heard=1.0, spot=None: w.word(y, y if spot is None else spot, k, heard * k, look)
        self.assertEqual([W(y, 75, 2), W(y, 74, 2), W(y, 40, 1), W(y, 39, 1), W(y, 80, 1, .5), W(y, 80, 1, .49), W(y, 80, 2, .49), W(y, 80, 2, 1, y * .47)], ["PAYS", "TOO FEW", "PAYS", "CONTINUE", "PAYS", "CONTINUE", "UNDECIDED", "UNDECIDED"])
        self.assertEqual([W(y / 5, 80, 2), W(y / 5, 80, 1), W(-y, 80, 2), W(-y, 3, 1), W(y * .48, 80, 2)], ["TOO SMALL", "CONTINUE", "LOSES", "LOSES", "PAYS"])
        bad = pd.Series(np.tile([-9.0, 5.0], 45)); self.assertTrue(-4 < w.g.stat(bad)[1] < -2); self.assertEqual(W(bad, 80, 1), "LOSES"); self.assertEqual(W(pd.Series(np.r_[y, -200.0]), 80, 2), "LOSES"); self.assertEqual(W(pd.Series(np.r_[y, -199.0]), 80, 2), "UNDECIDED"); few = pd.Series(np.r_[np.full(5, 40.0), np.full(85, -.01)]); self.assertTrue(w.g.stat(few)[1] > 2); self.assertEqual(W(few, 80, 2), "UNDECIDED")
        mid = pd.Series(np.tile([-5.5, 9.0], 45)); self.assertTrue(2 < w.g.stat(mid)[1] < 2.8); self.assertEqual((W(mid, 80, 1), W(mid, 80, 2)), ("CONTINUE", "PAYS")); self.assertEqual(W(pd.Series(np.tile([-9.0, 10.0], 45)), 80, 2), "UNDECIDED")


class Locks(Folder):
    def setUp(self): super().setUp(); m = mock.patch.object(w, "LANE", self.p); m.start(); self.addCleanup(m.stop); (self.p / "results").mkdir()
    def say(self, f, text): (self.p / f).write_text(text)
    def refuse(self, call, why, when="2027-06-01"):
        with mock.patch.object(w, "datetime") as t:
            t.now.return_value = pd.Timestamp(when, tz="UTC")
            with self.assertRaises(SystemExit) as e: call()
        self.assertIn(why, str(e.exception))

    def test_order_and_dates(self):
        one, two = (lambda: w.look(1)), (lambda: w.look(2)); self.refuse(one, "not frozen"); self.say("PREREG.sha256", "x"); self.refuse(one, "not before two days after 2027-02-14", "2027-02-15T23:59"); self.refuse(two, "not before two days after 2027-03-31", "2027-04-01T12:00"); self.refuse(one, "90 coin-days missing", "2027-02-16"); self.refuse(two, "only after CONTINUE")
        self.say("results/look1.txt", "WORD at look 1: PAYS\n"); self.refuse(one, "already read"); self.refuse(two, "only after CONTINUE"); self.say("results/look1.txt", "WORD at look 1: CONTINUE\n"); self.refuse(two, "180 coin-days missing", "2027-04-02")

    def test_a_change_of_the_venue_ends_the_window_the_day_before(self):
        self.assertEqual(w.stop(), "2027-04-28"); self.say("PREREG.sha256", "x"); self.say("results/look1.txt", "WORD at look 1: CONTINUE\n"); self.say("change.csv", "date,url,quote,read_on\n2027-03-02,u,q,z\n2027-03-01,u,q,z\n"); self.assertEqual(w.stop(), "2027-02-28"); self.refuse(lambda: w.look(2), "118 coin-days missing", "2027-03-02")
        self.say("change.csv", "date,url,quote,read_on\n2027-02-14,u,q,z\n"); self.refuse(lambda: w.look(2), "before 45 days"); self.say("results/look1.txt", "WORD at look 1: PAYS\n"); self.refuse(w.then, "NO STAKE")

    def test_the_28_days_after(self):
        self.say("PREREG.sha256", "x"); self.refuse(w.then, "no look said PAYS"); self.say("results/look1.txt", "WORD at look 1: CONTINUE\n"); self.refuse(w.then, "no look said PAYS"); self.say("results/look1.txt", "WORD at look 1: PAYS\n"); self.refuse(w.then, "not before two days after 2027-03-14", "2027-03-15"); self.refuse(w.then, "56 coin-days missing", "2027-03-16")
        self.say("results/look1.txt", "WORD at look 1: CONTINUE\n"); self.say("results/look2.txt", "WORD at look 2: PAYS\n"); self.refuse(w.then, "not before two days after 2027-04-28", "2027-04-29"); self.assertEqual(w.jobs("2027-04-28", "2027-04-01")[0][1], "2027-04-01")
        for g, word in ((1.2, "STILL PAYS"), (1.19, "GONE")):
            q = pd.DataFrame(dict(coin="BTC", day=[f"2027-04-{i:02}" for i in range(1, 29)], people=1.0, services=1, usd=1.0, heard=1, nomark=0, gain=g)); q["hedge at Binance"] = q.gain
            with mock.patch.object(w, "ready"), mock.patch.object(w, "book", lambda *a: q), mock.patch.object(w, "due"): self.assertIn(word, w.then()); self.refuse(w.then, "already read"); (self.p / "results/then.txt").unlink()


class Missing(Folder):
    def test_lists_openings_closings_and_forgets_what_is_copied(self):
        x = tape((900.5, "BUY", 100.01, 100, "RPI"), (1000.5, "SELL", 99.70, 5000, "RPI"), (1050.5, "SELL", 99.95, 100, "RPI"), (1060.5, "BUY", 100.01, 100, "RPI"), (1100.5, "BUY", 100.05, 9000, "RPI"), (1200.5, "BUY", 100.05, 9000, "RPI"), (1300.5, "SELL", 99.85, 10, "RPI"))
        with mock.patch.object(w.n, "day", lambda *a: (x, B, M)):
            self.assertEqual(w.missing(("BTC", D, None, self.p))[2], [1000, 1060, 1100, 1300]); np.array([1100], "int32").tofile(self.p / f"BTC_{D}.sec"); self.assertEqual(w.missing(("BTC", D, None, self.p))[2], [1000, 1060, 1300])


if __name__ == "__main__":
    unittest.main()
