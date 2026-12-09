import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from scripts import run_stable_failure as sf

D0 = date(2024, 1, 1)


def series(n, f, start=D0):
    return {start + timedelta(days=i): f(i) for i in range(n)}


def inputs(lane, base="0x" + "e" * 40, with_map=True):
    """The PREREG's Inputs rows for a temporary lane: the runner and, unless left out, the lane's base map."""
    import hashlib
    bm = lane / "base_map.csv"
    if not bm.exists():
        bm.write_text(f"asset_addr,asset,issuer,base_addr,base_symbol,chain,depth\n0x1,W,w,{base},B,ethereum,1\n")
    script = "scripts/run_stable_failure.py"
    rows = f"| `{script}` | {hashlib.sha256((sf.ROOT / script).read_bytes()).hexdigest()} |\n"
    if with_map:
        rows += f"| `{bm}` | {hashlib.sha256(bm.read_bytes()).hexdigest()} |\n"
    return rows


def coin(i, sym, gecko):
    return {"id": str(i), "symbol": sym, "name": sym, "gecko_id": gecko, "peg": "peggedUSD", "mech": ""}


class CoinTests(unittest.TestCase):
    def test_break_even_formula(self):
        self.assertAlmostEqual(sf.h_star(2.8, 0.75), 365 * 1.28 / 7500)
        self.assertAlmostEqual(sf.h_star(2.2, 0.5), 0.0496, places=4)

    def test_failure_needs_seven_days_and_a_gap_breaks_the_main_reading(self):
        supply = series(400, lambda i: 50e6)
        px = series(400, lambda i: 0.5 if 100 <= i < 108 else 1.0)
        r = sf.coin_record(coin(1, "A", "a"), supply, px)
        self.assertEqual((r["fail_main"], r["fail_day_main"]), (1, D0 + timedelta(days=100)))
        self.assertAlmostEqual(r["years_main"], 100 / 365)                # exposure stops at the failure
        gap = dict(px)
        del gap[D0 + timedelta(days=104)]
        r = sf.coin_record(coin(1, "A", "a"), supply, gap)
        self.assertEqual((r["fail_main"], r["fail_carry"]), (0, 1))       # carry bridges the missing day
        self.assertAlmostEqual(r["years_carry"], 100 / 365)               # and stops at its own failure
        self.assertAlmostEqual(r["years_main"], 399 / 365)                # main: quoted days only
        short = series(400, lambda i: 0.5 if 100 <= i < 106 else 1.0)
        self.assertEqual(sf.coin_record(coin(1, "A", "a"), supply, short)["fail_main"], 0)   # six days

    def test_entry_on_its_own_history_and_constants_are_unmeasured(self):
        supply = series(400, lambda i: 5e6 if i < 200 else 20e6)
        r = sf.coin_record(coin(2, "B", "b"), supply, series(400, lambda i: 1.0))
        self.assertEqual(r["entry"], D0 + timedelta(days=200))           # born mid-year: still counted
        z = sf.coin_record(coin(3, "UST", "terrausd"), supply, series(400, lambda i: 0.0))
        self.assertEqual((z["measured"], z["fail_main"], z["censor"]), (0, 0, "unmeasured"))

    def test_quote_stop_below_the_threshold_is_a_failure(self):
        supply = series(1200, lambda i: 30e6, start=date(2023, 1, 1))
        px = series(300, lambda i: 1.0 if i < 299 else 0.6, start=date(2023, 1, 1))
        r = sf.coin_record(coin(4, "X", "x"), supply, px)
        self.assertEqual((r["fail_main"], r["fail_day_main"]), (1, date(2023, 1, 1) + timedelta(days=299)))
        px = series(300, lambda i: 1.0 + (i % 3) * 1e-4, start=date(2023, 1, 1))   # a constant would be unmeasured
        self.assertEqual(sf.coin_record(coin(4, "X", "x"), supply, px)["censor"],
                         "quote stop at or above the threshold")


    def test_unquoted_days_run_from_entry_to_the_exit(self):
        end = sf.END
        start = end - timedelta(days=200)
        supply = series(200, lambda i: 50e6, start=start)
        fresh = series(189, lambda i: 1.0 + (i % 2) * 1e-4, start=start)        # last quote 12 days before the end
        r = sf.coin_record(coin(11, "F", "f"), supply, fresh)
        self.assertEqual((r["exit_main"], round(r["unquoted_years"] * 365)), (end, 11))   # trailing days count
        stale = series(169, lambda i: 1.0 + (i % 2) * 1e-4, start=start)        # last quote 32 days before the end
        r = sf.coin_record(coin(12, "S", "s"), supply, stale)
        self.assertEqual((r["exit_main"], round(r["unquoted_years"] * 365)), (start + timedelta(days=168), 0))

    def test_a_price_that_is_not_finite_is_not_a_quote(self):
        p = sf.parse_prices([{"date": "2024-01-01", "prices": {"a": 1.0}}, {"date": "2024-01-02", "prices": {"a": float("nan")}}])
        self.assertEqual((list(p["a"]), sf.parse_prices.nonfinite), ([D0], 1))

    def test_supply_takes_the_first_non_empty_history(self):
        body = {"tokens": [], "totalCirculating": [{"date": 1704067200, "circulating": {"peggedUSD": 5.0}}]}
        self.assertEqual(sf.parse_supply(body), {D0: 5.0})
        self.assertEqual(sf.parse_supply({"tokens": []}), {})


class EndToEndTests(unittest.TestCase):
    def test_probe_then_compute_on_fake_responses(self):
        days = [D0 + timedelta(days=i) for i in range(800)]
        ts = lambda d: int(__import__("datetime").datetime(d.year, d.month, d.day,  # noqa: E731
                                                            tzinfo=__import__("datetime").timezone.utc).timestamp())
        lst = {"peggedAssets": [dict(id=1, symbol="USDe", name="USDe", gecko_id="ethena-usde", pegType="peggedUSD"),
                                dict(id=210, symbol="DEUSD", name="Elixir deUSD", gecko_id="xusd", pegType="peggedUSD"),
                                dict(id=3, symbol="EURC", name="EURC", gecko_id="eurc", pegType="peggedEUR")]}
        coin_body = {"tokens": [{"date": ts(d), "circulating": {"peggedUSD": 40e6}} for d in days]}
        prices = [{"date": ts(d), "prices": {"ethena-usde": 1.0 + (i % 2) * 1e-4, "xusd": 0.2 if i > 500 else 1.0}}
                  for i, d in enumerate(days)]

        def get(url, **kw):
            if url == sf.LIST:
                return 200, lst
            if url == sf.PRICES:
                return 200, prices
            return 200, coin_body
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            sf.probe(lane, get=get)
            probe = lane / "results" / "probe"
            self.assertEqual(sorted(p.name for p in probe.iterdir()),
                             ["coin_1.json", "coin_210.json", "list.json", "prices.json"])
            coins = sf.parse_list(json.loads((probe / "list.json").read_text()))
            sup = {p.stem.split("_", 1)[1]: sf.parse_supply(json.loads(p.read_text())) for p in probe.glob("coin_*")}
            px = sf.parse_prices(json.loads((probe / "prices.json").read_text()))
            A, B, C = "0x" + "a" * 40, "0x" + "b" * 40, "0x" + "c" * 40
            recs, s = sf.compute(coins, sup, px, {A, B, C}, {"1": A.upper().replace("0X", "0x"), "210": B})
        self.assertEqual((s["n_coins_peggedUSD"], s["n_entered"]), (2, 2))
        self.assertEqual(s["all"]["main"]["failures"], 1)
        self.assertEqual(s["known_failures"]["deUSD (Elixir)"]["fail_main"], "1")
        self.assertEqual(s["known_failures"]["UST (Terra)"], "not listed")
        self.assertEqual((s["book"]["n"], s["book_unmapped"]), (2, ["0x" + "c" * 40]))
        rows = sf.by_year([r for r in recs if r["entry"]])
        self.assertEqual([r["year"] for r in rows], [2024, 2025, 2026])
        self.assertEqual(sum(r["failures_main"] for r in rows), 1)

    def test_days_without_a_quote_are_not_exposure(self):
        supply = series(400, lambda i: 50e6)
        px = series(200, lambda i: 1.0 + (i % 2) * 1e-4, start=D0 + timedelta(days=200))   # priced from day 200
        r = sf.coin_record(coin(5, "C", "c"), supply, px)
        self.assertEqual(r["entry"], D0)
        self.assertAlmostEqual(r["years_main"], 200 / 365)
        self.assertAlmostEqual(r["unquoted_years"], 200 / 365)

    def test_the_bound_counts_ust_at_its_primary_date(self):
        supply = series(900, lambda i: 1e9, start=date(2021, 1, 1))
        zero = series(900, lambda i: 0.0, start=date(2021, 1, 1))                       # the API's set zero
        r = sf.coin_record(coin(3, "USTC", "terrausd"), supply, zero)
        self.assertEqual((r["measured"], r["censor"]), (0, "unmeasured"))
        b = sf.coin_record(coin(3, "USTC", "terrausd"), supply, zero, bound=True)
        self.assertEqual((b["measured"], b["fail_main"], b["fail_day_main"]), (1, 1, date(2022, 5, 11)))
        self.assertAlmostEqual(b["years_main"], (date(2022, 5, 11) - date(2021, 1, 1)).days / 365)

    def test_constancy_is_judged_in_the_window(self):
        supply = series(400, lambda i: 5e6 if i < 200 else 50e6)
        px = series(400, lambda i: 1.0 if i < 200 else 0.0)              # varies overall, constant after entry
        r = sf.coin_record(coin(6, "D", "d"), supply, px)
        self.assertEqual((r["measured"], r["fail_main"]), (0, 0))

    def test_no_history_and_other_chain_addresses_are_reported(self):
        coins = [coin(7, "E", "e"), coin(8, "F", "f")]
        sup = {"7": {}, "8": series(400, lambda i: 50e6)}
        px = {"f": series(400, lambda i: 1.0 + (i % 2) * 1e-4)}
        recs, s = sf.compute(coins, sup, px, {"0x" + "f" * 40}, {"8": "TXYZsomeTronAddress"})
        self.assertEqual((s["no_supply_history"], s["n_address_not_evm"], s["book"]["n"]), (["7"], 1, 0))

    def test_a_coin_body_with_no_history_raises(self):
        with self.assertRaises(ValueError):
            sf.parse_supply({"id": "1", "name": "x"})

    def test_poisson_interval(self):
        lo, hi = sf.poisson_exact(0, 100.0)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.036889, places=5)          # -ln(0.025) / 100
        lo, hi = sf.poisson_exact(5, 100.0)
        self.assertAlmostEqual(lo, 0.016235, places=5)          # Garwood, 5 events
        self.assertAlmostEqual(hi, 0.116683, places=5)

    def test_the_command_itself_runs(self):
        import subprocess
        import sys
        # The usage, never `run`: after the freeze, `run` on the real lane would be the measurement itself
        r = subprocess.run([sys.executable, "scripts/run_stable_failure.py", "usage"], cwd=sf.ROOT,
                           capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})
        self.assertEqual(r.returncode, 0, r.stderr)                 # not an import error (L102)
        self.assertIn("usage (from the repo root)", r.stdout)

    def test_run_refuses_a_probe_that_differs_from_the_frozen_one(self):
        import hashlib
        from lab.prereg import freeze
        script = "scripts/run_stable_failure.py"
        digest = hashlib.sha256((sf.ROOT / script).read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            probe = lane / "results" / "probe"
            probe.mkdir(parents=True)
            (probe / "list.json").write_text("{}")
            good = sf.probe_digest(probe)
            (lane / "PREREG.md").write_text(inputs(lane) + f"\nProbe sha256: `{good}`\n")
            freeze(lane / "PREREG.md")
            (probe / "prices.json").write_text("[]")              # a file added after the freeze
            with self.assertRaises(SystemExit) as e:
                sf.run(lane)
            self.assertIn("probe differs", str(e.exception))

    def test_run_refuses_a_coin_without_its_file(self):
        import hashlib
        from lab.prereg import freeze
        script = "scripts/run_stable_failure.py"
        digest = hashlib.sha256((sf.ROOT / script).read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            probe = lane / "results" / "probe"
            probe.mkdir(parents=True)
            (probe / "list.json").write_text(json.dumps({"peggedAssets": [
                dict(id=9, symbol="Z", name="Z", gecko_id="z", pegType="peggedUSD")]}))
            (probe / "prices.json").write_text("[]")
            (lane / "PREREG.md").write_text(inputs(lane) + f"\nProbe sha256: `{sf.probe_digest(probe)}`\n")
            freeze(lane / "PREREG.md")
            with self.assertRaises(SystemExit) as e:
                sf.run(lane)
            self.assertIn("no coin file", str(e.exception))

    def _frozen_lane(self, d, gecko, body, base="0x" + "e" * 40):
        import hashlib
        from lab.prereg import freeze
        script = "scripts/run_stable_failure.py"
        digest = hashlib.sha256((sf.ROOT / script).read_bytes()).hexdigest()
        lane = Path(d)
        probe = lane / "results" / "probe"
        probe.mkdir(parents=True)
        (probe / "list.json").write_text(json.dumps({"peggedAssets": [
            dict(id=9, symbol="Z", name="Z", gecko_id=gecko[0], pegType="peggedUSD"),
            dict(id=10, symbol="Y", name="Y", gecko_id=gecko[1], pegType="peggedUSD")]}))
        for i in (9, 10):
            (probe / f"coin_{i}.json").write_text(json.dumps(body))
        (probe / "prices.json").write_text("[]")
        with open(lane / "base_map.csv", "w") as f:
            f.write(f"asset_addr,asset,issuer,base_addr,base_symbol,chain,depth\n0x1,W,w,{base},B,ethereum,1\n")
        bm = lane / "base_map.csv"
        bdig = hashlib.sha256(bm.read_bytes()).hexdigest()
        (lane / "PREREG.md").write_text(f"| `{script}` | {digest} |\n| `{bm}` | {bdig} |\n\n"
                                        f"Probe sha256: `{sf.probe_digest(probe)}`\n")
        freeze(lane / "PREREG.md")
        return lane

    def test_run_refuses_a_shared_gecko_id(self):
        with tempfile.TemporaryDirectory() as d:
            lane = self._frozen_lane(d, ("z", "z"), {"tokens": []})
            with self.assertRaises(SystemExit) as e:
                sf.run(lane)
            self.assertIn("share a gecko_id", str(e.exception))

    def test_run_refuses_a_prereg_that_does_not_hash_the_base_map(self):
        from lab.prereg import freeze
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            probe = lane / "results" / "probe"
            probe.mkdir(parents=True)
            (probe / "list.json").write_text("{}")
            (lane / "PREREG.md").write_text(inputs(lane, with_map=False) + f"\nProbe sha256: `{sf.probe_digest(probe)}`\n")
            freeze(lane / "PREREG.md")
            with self.assertRaises(SystemExit) as e:
                sf.run(lane)
            self.assertIn("does not hash", str(e.exception))

    def test_a_base_address_in_another_form_refuses(self):
        with tempfile.TemporaryDirectory() as d:
            bm = Path(d) / "base_map.csv"
            bm.write_text("asset_addr,asset,issuer,base_addr,base_symbol,chain,depth\n0x1,W,w,ethereum:0xabc,B,e,1\n")
            with self.assertRaises(SystemExit) as e:
                sf.load_book_addresses(bm)
            self.assertIn("base addresses not in the form", str(e.exception))

    def test_run_refuses_a_changed_base_map(self):
        with tempfile.TemporaryDirectory() as d:
            lane = self._frozen_lane(d, ("z", "y"), {"tokens": []})
            with open(lane / "base_map.csv", "a") as f:
                f.write("0x2,V,v,0x" + "d" * 40 + ",C,ethereum,1\n")
            with self.assertRaises(SystemExit) as e:
                sf.run(lane)
            self.assertIn("changed since the freeze", str(e.exception))

    def test_run_refuses_a_book_that_matches_no_coin(self):
        with tempfile.TemporaryDirectory() as d:
            lane = self._frozen_lane(d, ("z", "y"), {"tokens": [], "address": "ethereum:0x" + "e" * 40})
            with self.assertRaises(SystemExit) as e:
                sf.run(lane)
            self.assertIn("no base address of the book matched", str(e.exception))

    def test_run_refuses_before_the_freeze(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                sf.run(Path(d))


if __name__ == "__main__":
    unittest.main()
