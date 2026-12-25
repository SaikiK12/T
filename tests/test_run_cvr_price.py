import pathlib, sys, tempfile, unittest, zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import run_cvr_price as r

HEAD = "SETTLEMENT DATE|CUSIP|SYMBOL|QUANTITY (FAILS)|DESCRIPTION|PRICE\n"


def store(folder, half, rows):
    with zipfile.ZipFile(pathlib.Path(folder) / ("cnsfails%s.zip" % half), "w") as z:
        z.writestr("x.txt", HEAD + "\n".join("%s|C|%s|5|NAME|%s" % x for x in rows) + "\nTrailer record count 3\n")


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.t.name)
        store(self.d, "202203a", [("20220301", "AAA", "10.00"), ("20220303", "AAA", "10.50"), ("20220304", "AAA", "."),
                                  ("20220303", "BIG", "50.00"), ("20220307", "BIG", "80.00"), ("20220308", "AAA", "99.00")])
        store(self.d, "202202b", [("20220216", "OLD", "7.00"), ("20220217", "OLD", "8.00")] + [("202202%d" % x, "ZZ", "1.00") for x in range(18, 29)])

    def tearDown(self):
        self.t.cleanup()

    def row(self, **k):
        b = dict(name="A", ticker="AAA", effective="2022-03-07", cash="10", ratio="", buyer_ticker="", max_usd="2", payments="", state="closed", evidence="record", note="")
        b.update(k)
        return b

    def test_halves(self):
        self.assertEqual(r.halves("2022-03-15"), ["202203a", "202202b"])
        self.assertEqual(r.halves("2022-03-16"), ["202203b", "202203a"])
        self.assertEqual(r.halves("2022-01-03"), ["202201a", "202112b"])

    def test_last_price_never_after_the_deal(self):
        self.assertEqual(r.last_price("AAA", "2022-03-07", self.d), (10.5, "2022-03-03", 2))
        self.assertEqual(r.last_price("AAA", "2022-03-08", self.d)[0], 99.0)
        self.assertEqual(r.last_price("AAA", "2022-03-08", self.d, on="2022-03-03")[0], 10.5)

    def test_too_old_absent_and_missing_file(self):
        self.assertEqual(r.last_price("OLD", "2022-03-07", self.d)[:2], (None, "last row too old"))
        self.assertEqual(r.last_price("NONE", "2022-03-07", self.d)[:2], (None, "no row"))
        self.assertIn("missing file", r.last_price("NONE", "2022-04-04", self.d)[1])

    def test_gain_by_hand(self):
        # price 10.5, cash 10: the right costs 0.5; 1 dollar exactly one year of 365.25 days later is 1/1.04
        o = r.outcome(self.row(payments="2023-03-07:1.00"), self.d)
        paid = 1.04 ** (-365 / 365.25)
        self.assertAlmostEqual(o["right"], 0.5)
        self.assertAlmostEqual(o["paid"], paid, 9)
        self.assertAlmostEqual(o["gain"], (paid - 0.5) / 10.5 - 0.0025, 9)

    def test_shares_of_the_buyer(self):
        o = r.outcome(self.row(cash="5", ratio="0.1", buyer_ticker="BIG"), self.d)
        self.assertAlmostEqual(o["base"], 10.0)
        self.assertAlmostEqual(o["gain"], -0.5 / 10.5 - 0.0035, 9)
        self.assertIn("buyer", r.outcome(self.row(cash="5", ratio="0.1", buyer_ticker="ZZ"), self.d)["why"])

    def test_an_open_right_at_its_cost(self):
        o = r.outcome(self.row(state="open"), self.d)
        self.assertAlmostEqual(o["gain"], -0.5 / 10.5 - 0.0025, 9)
        self.assertAlmostEqual(o["fair"], -0.0025, 9)
        o = r.outcome(self.row(state="closed"), self.d)
        self.assertAlmostEqual(o["fair"], o["gain"], 12)
        o = r.outcome(self.row(state="open", payments="2022-03-07:0.8"), self.d)
        self.assertAlmostEqual(o["fair"], 0.3 / 10.5 - 0.0025, 9)

    def test_a_smaller_stake_when_the_right_is_large(self):
        self.assertEqual(r.stake(2.0, 10.0), 1.0)
        self.assertEqual(r.stake(5.0, 10.0), 0.5)
        self.assertEqual(r.stake(0.0, 10.0), 1.0)
        o = r.outcome(self.row(max_usd="5.25"), self.d)
        self.assertAlmostEqual(o["gain"], 0.5 * (-0.5 / 10.5 - 0.0025), 9)
        self.assertAlmostEqual(o["fair"], o["gain"], 12)
        self.assertAlmostEqual(r.outcome(self.row(max_usd="5.25", state="open"), self.d)["fair"], -0.5 * 0.0025, 9)

    def test_two_payments(self):
        self.assertEqual(r.payments("2022-03-07:1.5; 2022-03-08:0.5"), [("2022-03-07", 1.5), ("2022-03-08", 0.5)])
        self.assertEqual(r.payments(""), [])

    def test_excluded(self):
        self.assertEqual(r.outcome(self.row(state="excluded", note="Toronto only"), self.d)["why"], "Toronto only")

    def test_words(self):
        up = [0.01, 0.02, 0.03, 0.02]
        self.assertEqual(r.word(up, up), "PAYS")
        self.assertEqual(r.word([-0.1, 0.05], up), "UNDECIDED")        # the count that leans against the rule is below zero
        self.assertEqual(r.word(up, [-0.01, 0.0, 0.0, 0.01]), "NOTHING")
        self.assertEqual(r.word(up, [-0.05, 0.04, 0.04, 0.02]), "UNDECIDED")   # t under the bar

    def test_word_needs_the_rest_above_zero(self):
        old, r.PASS_T = r.PASS_T, 0.5
        self.assertEqual(r.word([0.1, 0.1], [-0.01, -0.01, -0.01, 0.5]), "UNDECIDED")
        r.PASS_T = old
        self.assertEqual(r.PASS_T, 1.2)

    def test_tstat(self):
        self.assertAlmostEqual(r.tstat([1.0, 2.0, 3.0]), 2 / (1 / 3 ** 0.5))


if __name__ == "__main__":
    unittest.main()
