"""Known-answer tests of lab/allocator.py (brick 4, the Bayesian allocator) and scripts/allocate.py's guards. Offline."""
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from lab import allocator as al  # noqa: E402

import allocate  # noqa: E402


class Posterior(unittest.TestCase):
    def test_normal_normal_closed_form(self):
        # prior N(1, 4), one observation 3 with se 2: precision 1/4 + 1/4 = 1/2, mean (1/4 + 3/4) / (1/2) = 2
        m, v = al.normal_update(1.0, 4.0, [(3.0, 2.0)])
        self.assertAlmostEqual(m, 2.0, places=12)
        self.assertAlmostEqual(v, 2.0, places=12)
        # two observations are one with the pooled precision
        m2, v2 = al.normal_update(1.0, 4.0, [(3.0, 2.0), (3.0, 2.0)])
        self.assertAlmostEqual(v2, 1 / (1 / 4 + 2 / 4), places=12)
        self.assertAlmostEqual(m2, v2 * (1 / 4 + 6 / 4), places=12)

    def test_shrinkage_prior_by_hand(self):
        # IS 6.65 +- 0.9719, beta 0.158 [0.0485, 0.2814], tau 0.1038 (truth_math 'carry without R510')
        m, v = al.shrinkage_prior(6.65, 0.9719, 0.15821, 0.04852, 0.28144, 0.10382)
        sd_b = (0.28144 - 0.04852) / 3.92
        self.assertAlmostEqual(m, 0.15821 * 6.65, places=10)
        self.assertAlmostEqual(v, sd_b ** 2 * 6.65 ** 2 + 0.15821 ** 2 * 0.9719 ** 2 + (0.10382 * 6.65) ** 2, places=10)

    def test_reproduces_truth_math_without_se_is(self):
        # truth_math's posterior: prior variance (tau^2 + se_beta^2) IS^2, R510's raw 3.97 +- 3.97/2.96 -> 1.81 +- 0.68
        m0, v0 = al.shrinkage_prior(6.65, 0.0, 0.15821, 0.04852, 0.28144, 0.10382)
        m, v = al.normal_update(m0, v0, [(3.97, 3.97 / 2.96)])
        self.assertAlmostEqual(m, 1.811, places=2)
        self.assertAlmostEqual(math.sqrt(v), 0.685, places=2)

    def test_read_outcomes_probabilities(self):
        out = al.read_outcomes(1.0, 0.25, 90, 9.0, pass_mean=2.0, fail_mean=0.0)
        self.assertAlmostEqual(sum(p for p, _, _ in out.values()), 1.0, places=9)
        se = 9.0 / math.sqrt(90)
        self.assertAlmostEqual(out["PASS"][2], se, places=12)
        pred = math.sqrt(0.25 + se ** 2)
        from scipy import stats
        self.assertAlmostEqual(out["PASS"][0], stats.norm.sf(2.0, 1.0, pred), places=9)
        self.assertGreater(out["PASS"][1], 2.0)     # truncated mean above the bar
        self.assertLess(out["FAIL"][1], 0.0)


class Units(unittest.TestCase):
    def test_capital_per_notional(self):
        self.assertEqual(al.capital_per_notional(1.0), 2.0)    # two legs at 1x: 2 of capital per unit notional
        self.assertEqual(al.capital_per_notional(2.0), 1.0)
        self.assertAlmostEqual(al.capital_per_notional(3.0, legs=2), 2 / 3)
        with self.assertRaises(ValueError):
            al.capital_per_notional(0.0)

    def test_stake_return_net_times_L_over_2(self):
        # R620: 1.62 bp/day per unit notional of one leg -> 0.81 at L = 1, 2.43 at L = 3 (PREREG.md:51)
        self.assertAlmostEqual(al.stake_bp(1.62, 1.0), 0.81)
        self.assertAlmostEqual(al.stake_bp(1.62, 3.0), 2.43)

    def test_account_liquidation_move(self):
        # one account short at L = 2 with 16.7% maintenance: (1 - 2 mm) / (2 + 2 mm)
        mm = 1 / 6
        self.assertAlmostEqual(al.account_liq_move(2.0, mm, -1), (1 - 2 * mm) / (2 + 2 * mm), places=12)
        # long at L = 1 with 5%: (1 - 0.05) / (1 - 0.05) = 1, a 100% fall
        self.assertAlmostEqual(al.account_liq_move(1.0, 0.05, +1), 1.0, places=12)


def gaussian_matrix(mu, sd, S=200_000, seed=1):
    rng = np.random.default_rng(seed)
    return (mu + sd * rng.standard_normal(S))[:, None]


class Kelly(unittest.TestCase):
    def test_single_gaussian_recovers_mu_over_sigma2(self):
        R = gaussian_matrix(0.01, 0.1)
        w, info = al.kelly_cvar(R, 0.0, c=None, ub=np.array([10.0]), budget=None)
        self.assertAlmostEqual(w[0], 0.01 / 0.1 ** 2, delta=0.1)     # 1.0 within Monte Carlo and O(sigma^2)

    def test_binding_cvar_lowers_w_and_meets_c(self):
        R = gaussian_matrix(0.01, 0.1)
        w_free, _ = al.kelly_cvar(R, 0.0, c=None, ub=np.array([10.0]), budget=None)
        w, info = al.kelly_cvar(R, 0.0, c=0.10, ub=np.array([10.0]), budget=None)
        self.assertLess(w[0], w_free[0] - 0.2)
        self.assertLessEqual(info["cvar95"], 0.10 + 1e-3)
        # CVaR95 of w N(mu, sd^2) is w (sd phi(1.645) / 0.05 - mu): the bound gives w = 0.10 / 0.1963
        self.assertAlmostEqual(w[0], 0.10 / (0.1 * 2.0627 - 0.01), delta=0.03)

    def test_gating_gives_real_weight_zero(self):
        rng = np.random.default_rng(3)
        books = [al.Book("A", 5.0, 0.01, noise_sum_sd=10.0, real_ok=False),
                 al.Book("B", 0.5, 0.01, noise_sum_sd=10.0, real_ok=True)]
        base = al.scenario_base(books, [], {"events": 0, "exposure_years": 10.0, "rate": 0.0},
                                {"events": 0, "days": 1000, "down": 0.2, "up": 0.2, "alpha": 3.0}, S=5000, seed=5)
        real = al.allocate(books, base, 0.04, gated=True)
        paper = al.allocate(books, base, 0.04, gated=False)
        self.assertEqual(real["w"][0], 0.0)
        self.assertGreater(paper["w"][0], 0.1)
        del rng

    def test_venue_cap_holds(self):
        books = [al.Book("VAULT", 8.0, 0.01, noise_sum_sd=20.0)]
        base = al.scenario_base(books, [], {"events": 0, "exposure_years": 10.0, "rate": 0.0},
                                {"events": 0, "days": 1000, "down": 0.2, "up": 0.2, "alpha": 3.0}, S=5000, seed=6)
        best = al.allocate(books, base, 0.04, c=None, venue_caps={"VAULT": 0.20})
        self.assertLessEqual(best["w"][0], 0.20 + 1e-9)
        self.assertGreater(best["w"][0], 0.19)

    def test_hyperliquid_exposure_cap(self):
        books = [al.Book("CARRY", 6.0, 0.01, noise_sum_sd=20.0), al.Book("HLP", 6.0, 0.01, noise_sum_sd=20.0)]
        base = al.scenario_base(books, [], {"events": 0, "exposure_years": 10.0, "rate": 0.0},
                                {"events": 0, "days": 1000, "down": 0.2, "up": 0.2, "alpha": 3.0}, S=5000, seed=7)
        best = al.allocate(books, base, 0.04, c=None, hl_cap=0.3, hl_share={"CARRY": 0.5, "HLP": 1.0})
        self.assertLessEqual(0.5 * best["w"][0] + best["w"][1], 0.3 + 1e-6)

    def test_fractional_kelly_scales(self):
        books = [al.Book("A", 3.0, 0.01, noise_sum_sd=1500.0)]
        base = al.scenario_base(books, [], {"events": 0, "exposure_years": 10.0, "rate": 0.0},
                                {"events": 0, "days": 1000, "down": 0.2, "up": 0.2, "alpha": 3.0}, S=4000, seed=8)
        best = al.allocate(books, base, 0.04, c=0.10)
        fr = al.fractional(best, 0.04)
        self.assertAlmostEqual(fr[0.5]["w"][0], best["w"][0] / 2)
        self.assertLess(fr[0.25]["cvar95"], fr[1.0]["cvar95"])


class Shocks(unittest.TestCase):
    def test_common_shock_raises_joint_tail(self):
        books = [al.Book("CARRY", 2.0, 0.01, noise_sum_sd=5.0), al.Book("HLP", 2.0, 0.01, noise_sum_sd=5.0)]
        crash = {"events": 0, "exposure_years": 10.0, "rate": 0.0}
        basket = {"events": 0, "days": 1000, "down": 0.2, "up": 0.2, "alpha": 3.0}
        common = [al.Shock("hl", 4, 86.8, [0.95, 1.0], {"CARRY": 0.5, "HLP": 1.0}, rate=0.2)]
        indep = [al.Shock("hl_a", 4, 86.8, [0.95, 1.0], {"CARRY": 0.5}, rate=0.2),
                 al.Shock("hl_b", 4, 86.8, [0.95, 1.0], {"HLP": 1.0}, rate=0.2)]
        out = []
        for shocks in (common, indep):
            base = al.scenario_base(books, shocks, crash, basket, S=40_000, seed=11)
            R = np.column_stack([al.book_returns(b, base) for b in books])
            both = ((R[:, 0] < -0.2) & (R[:, 1] < -0.5)).mean()
            out.append((both, al.portfolio_stats(R, [0.5, 0.5], 0.0)["cvar95"]))
        self.assertGreater(out[0][0], 5 * out[1][0])
        self.assertGreater(out[0][1], out[1][1])

    def test_gamma_poisson_mean_loss(self):
        rng = np.random.default_rng(2)
        loss, counts = al.gamma_poisson_losses(4, 86.8, [0.5], rng, 200_000, rate=0.1)
        self.assertAlmostEqual(counts.mean(), 0.1, delta=0.003)
        self.assertAlmostEqual(loss.mean(), 1 - math.exp(-0.1 * 0.5), delta=0.003)  # E[1 - 0.5^N], N ~ Poisson(0.1)

    def test_leverage_raises_liquidation_loss(self):
        b = al.Book("C", 0.0, 1e-12, noise_sum_sd=0.0, levered=True, mm=(0.05, 1 / 6))
        base = al.scenario_base([b], [], {"events": 0, "exposure_years": 10.0, "rate": 0.0},
                                {"events": 1, "days": 1268, "down": 0.242, "up": 0.209, "alpha": 3.0}, S=20_000, seed=4)
        means = [al.book_returns(b, base, L).mean() for L in (1.0, 2.0, 3.0)]
        self.assertGreater(means[0], means[1])
        self.assertGreater(means[1], means[2])

    def test_seed_reproducibility(self):
        books = [al.Book("A", 1.0, 0.5, noise=np.arange(100.0), noise_block=7)]
        args = ([al.Shock("v", 4, 86.8, [0.5, 1.0], {"A": 1.0})], {"events": 1, "exposure_years": 3.5},
                {"events": 1, "days": 1268, "down": 0.242, "up": 0.209, "alpha": 3.0})
        a = al.book_returns(books[0], al.scenario_base(books, *args, S=3000, seed=42))
        b = al.book_returns(books[0], al.scenario_base(books, *args, S=3000, seed=42))
        c = al.book_returns(books[0], al.scenario_base(books, *args, S=3000, seed=43))
        np.testing.assert_array_equal(a, b)
        self.assertFalse(np.array_equal(a, c))


class StopRule(unittest.TestCase):
    def test_losing_ledger_stops(self):
        rng = np.random.default_rng(9)
        pnl = 2000 * (-20e-4 + 10e-4 * rng.standard_normal(120))     # -20 bp a day on 2,000 EUR
        res = al.stop_rule(pnl, 2000.0, drawdown_stop=10.0)            # drawdown stop off: the e-process decides
        self.assertEqual(res["decision"], "STOP")
        self.assertEqual(set(res), {"decision", "e_value"})

    def test_winning_ledger_continues(self):
        rng = np.random.default_rng(10)
        pnl = 2000 * (5e-4 + 10e-4 * rng.standard_normal(120))
        res = al.stop_rule(pnl, 2000.0)
        self.assertEqual(res["decision"], "CONTINUE")
        self.assertLess(res["e_value"], 1.0)

    def test_drawdown_stop(self):
        pnl = np.r_[np.zeros(10), -600.0, np.zeros(5)]    # one day takes 30% of a 2,000 stake
        self.assertEqual(al.stop_rule(pnl, 2000.0)["decision"], "STOP")

    def test_ledger_must_be_outside_repo(self):
        with self.assertRaises(SystemExit):
            allocate.outside_repo(ROOT / "research" / "allocator" / "ledger.csv")
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(allocate.outside_repo(Path(d) / "x.csv"), (Path(d) / "x.csv").resolve())


class Population(unittest.TestCase):
    def test_every_number_cites_a_source(self):
        pop = allocate.load_population()
        for k, r in pop.items():
            if r["is_effect"]:
                self.assertRegex(r["is_source"], r"[\w/.-]+:\d+|external_rates\.json", k)
            if r["fwd_mean"]:
                self.assertRegex(r["fwd_source"], r"[\w/.-]+:\d+", k)
            if r["beta"] and r["family"] not in ("cash", "contract term"):
                self.assertRegex(r["prior_source"], r"shrink_fits\.csv:\d+", k)

    def test_carry_observation_is_adjusted(self):
        r = allocate.load_population()["CARRY_KHL"]
        self.assertAlmostEqual(float(r["fwd_mean"]), 3.97 - 0.446 - 0.067, places=3)
        self.assertAlmostEqual(float(r["fwd_se"]), math.sqrt((3.97 / 2.96) ** 2 + (0.446 / 2.5) ** 2 +
                                                             (0.067 / 3.6) ** 2), places=3)

    def test_r510_gate_recomputed_from_the_published_table(self):
        g = allocate.r510_gate()          # FINDINGS.md:34: pass (n 30, hit 0.67, worst day -0.24%)
        self.assertTrue(g["pass"])
        self.assertEqual(g["n"], 30)
        self.assertAlmostEqual(g["hit"], 20 / 30)
        self.assertAlmostEqual(g["mean_bp"], 3.97, delta=0.01)
        self.assertAlmostEqual(g["worst_pct"], -0.237, delta=0.001)

    def test_owner_checks_example_lists_every_check_false(self):
        import json
        ex = json.loads(allocate.CHECKS_EXAMPLE.read_text())
        self.assertEqual(set(ex), set(allocate.CHECKS))
        self.assertFalse(any(ex.values()))


class V2Hooks(unittest.TestCase):
    """Known answers for the v2 hooks (docs/reviews/allocator_v2_20261223.md): units and signs by hand."""

    def test_capacity_mean_by_hand(self):
        # m 1.69, R510 netted 1.06, drag 0.904 at 2k/1x: m(S, 1) = 1.69 + 1.06 - 0.904 = 1.846 (+0.156)
        self.assertAlmostEqual(al.size_adjusted_mean(1.69, 1.06, 0.904, 1.0), 1.846, places=12)
        # at 2x the drag is per unit leverage: L m(S, L) = L (m + netted) - drag
        m2 = al.size_adjusted_mean(1.69, 1.06, 1.829, 2.0)
        self.assertAlmostEqual(2.0 * m2, 2.0 * (1.69 + 1.06) - 1.829, places=12)
        with self.assertRaises(ValueError):
            al.size_adjusted_mean(1.0, 1.0, 1.0, 0.0)

    def test_capacity_table_reproduces_capacity_review(self):
        t = allocate.capacity_table()
        self.assertEqual(sorted(t), [1.0, 2.0])
        d = lambda s, L: al.grid_cost(t, s, L)  # noqa: E731
        self.assertAlmostEqual(d(2000, 1.0), 0.904)
        # kraken_capacity_20261223.md:128-129: m rises by 0.16 at 2k and 0.04 at 50k (1x), +0.15 and -0.07 at 2x
        self.assertAlmostEqual(allocate.R510_NETTED - d(2000, 1.0), 0.16, delta=0.005)
        self.assertAlmostEqual(allocate.R510_NETTED - d(50000, 1.0), 0.04, delta=0.005)
        self.assertAlmostEqual(allocate.R510_NETTED - d(2000, 2.0) / 2, 0.15, delta=0.005)
        self.assertAlmostEqual(allocate.R510_NETTED - d(50000, 2.0) / 2, -0.07, delta=0.01)

    def test_grid_cost_interpolation(self):
        t = {1.0: [(2000, 0.9), (50000, 1.0)], 2.0: [(2000, 1.8), (50000, 2.0)]}
        self.assertAlmostEqual(al.grid_cost(t, 2000, 1.0), 0.9)
        self.assertAlmostEqual(al.grid_cost(t, 10000, 1.0), 0.95)            # 10k is the log midpoint
        self.assertAlmostEqual(al.grid_cost(t, 2000, 1.5), 1.35)
        self.assertAlmostEqual(al.grid_cost(t, 2000, 3.0), 2.7)              # extrapolated along 1x -> 2x
        self.assertAlmostEqual(al.grid_cost(t, 500, 1.0), 0.9)               # flat below the table
        self.assertAlmostEqual(al.grid_cost(t, 1000, 1.0, below="inverse"), 1.8)   # fixed cost on half the capital
        self.assertAlmostEqual(al.grid_cost(t, 1e6, 2.0), 2.0)               # flat above

    def test_transfer_cost_default_by_hand(self):
        # 2 USD a week, 52 weeks = 104 USD = 97.196 EUR at 1.07 on 10,000 EUR: 0.97196 %/yr = 0.26629 bp/day
        self.assertAlmostEqual(al.fixed_transfer_bp_day(2.0, 10_000, 1.07), 104 / 1.07 / 10_000 / 365 / 1e-4, places=12)
        self.assertAlmostEqual(al.fixed_transfer_bp_day(2.0, 10_000, 1.07), 0.26629, places=5)
        f = al.transfer_cost_fn({"usd_per_week": 2.0}, 1.07)
        self.assertAlmostEqual(f(10_000, 1.0), f(10_000, 2.0))              # the default ignores L
        self.assertAlmostEqual(f(2_000, 1.0), 5 * f(10_000, 1.0))           # a fixed cost: 1 / capital
        g = al.transfer_cost_fn({"rows": [{"stake_eur": 2000, "leverage": 1, "bp_day": 1.0},
                                          {"stake_eur": 50000, "leverage": 1, "bp_day": 0.1}]}, 1.07)
        self.assertAlmostEqual(g(2000, 1.0), 1.0)
        self.assertAlmostEqual(g(1000, 1.0), 2.0)                            # 1 / stake below the table

    def test_default_transfer_spec_is_the_fee_pages(self):
        self.assertEqual(allocate.DEFAULT_TRANSFERS["usd_per_week"], 1.0 + 1.0)   # HL 1 USDC + Kraken 1.00 USDC

    def test_weibull_mean_and_decay(self):
        self.assertAlmostEqual(al.weibull_mean_life(7.0, 1.0), 7.0 / math.log(2.0), places=12)   # exponential
        lam = 7.48484 / math.log(2) ** (1 / 0.825949)
        self.assertAlmostEqual(al.weibull_mean_life(7.48484, 0.825949), lam * math.gamma(1 + 1 / 0.825949), places=12)
        self.assertAlmostEqual(al.weibull_mean_life(7.48484, 0.825949), 12.93, delta=0.005)
        self.assertAlmostEqual(al.decay_factor(365.0, 365.0), 0.5 / math.log(2.0), places=12)
        self.assertAlmostEqual(al.decay_factor(1e9, 365.0), 1.0, places=6)

    def test_radar_caps(self):
        import datetime as dt
        now = dt.datetime(2026, 12, 23, 3, 0, tzinfo=dt.timezone.utc)
        doc = {"schema": "radar-alarms/1", "generated_utc": "2026-12-23T00:14:29Z",
               "strategies": [{"id": "CARRY_KHL", "level": "ALARM"}, {"id": "ORDERLY_CLAMP", "level": "REVIEW"}]}
        att = {"MARGIN_YIELD_KRAKEN": "CARRY_KHL", "MARGIN_YIELD_HL": "CARRY_KHL"}
        self.assertEqual(al.radar_caps(doc, now, attached=att),
                         {"CARRY_KHL": 0.0, "MARGIN_YIELD_KRAKEN": 0.0, "MARGIN_YIELD_HL": 0.0})
        self.assertEqual(al.radar_caps({**doc, "strategies": [{"id": "CARRY_KHL", "level": "KILL"}]}, now),
                         {"CARRY_KHL": 0.0})
        self.assertEqual(al.radar_caps({**doc, "strategies": [{"id": "CARRY_KHL", "level": "OK"}]}, now), {})
        self.assertEqual(al.radar_caps(doc, now + dt.timedelta(days=11)), {})          # stale
        self.assertEqual(al.radar_caps(doc, now - dt.timedelta(days=1)), {})           # from the future
        self.assertEqual(al.radar_caps({**doc, "schema": "x"}, now), {})
        self.assertEqual(al.radar_caps({**doc, "generated_utc": "bad"}, now), {})

    def test_eur_after_tax_by_hand(self):
        # +10% in USD while USD gains 5% on EUR: 0.10 + 1.10 x 0.05 = 0.155 in EUR, x 0.686 after the PFU
        R = al.eur_after_tax(np.array([[0.10, -0.10, 0.10]]), np.array([0.05]), [1.0, 1.0, 0.65], 0.314)
        self.assertAlmostEqual(R[0, 0], 0.155 * 0.686, places=12)
        self.assertAlmostEqual(R[0, 1], -0.10 + 0.90 * 0.05, places=12)               # a loss is not taxed
        self.assertAlmostEqual(R[0, 2], (0.10 + 0.75 * 0.05) * 0.686, places=12)      # EUR margin: u = 0.65

    def test_ladder_matches_eurbase(self):
        from lab import eur_base as eb
        rates = {"eur_cash": {"livret_a_pct": 1.7, "estr_pct": 2.445}}
        rate, placed = eb.cash_ladder(50_000, allocate.ladder_spec(rates))
        self.assertAlmostEqual(rate * 50_000, 22_950 * 0.017 + 12_000 * 0.017 + 15_050 * 0.02345 * 0.686, places=6)
        self.assertAlmostEqual(rate * 50_000, 836.25, delta=0.01)          # eur_base_20261223.md:50 (836 EUR/yr)
        self.assertAlmostEqual(eb.cash_ladder(2_000, allocate.ladder_spec(rates))[0], 0.017)
        lep = eb.cash_ladder(10_000, allocate.ladder_spec(rates, lep=True))[0]
        self.assertAlmostEqual(lep, 0.025)

    def test_beat_probability(self):
        R = np.array([[0.05], [-0.01]])
        self.assertAlmostEqual(al.beat_probability(R, [1.0], 0.017), 0.5)
        self.assertAlmostEqual(al.beat_probability(R, [0.0], 0.017), 0.0)              # cash ties cash

    def test_side_tail_recovers_a_pareto(self):
        grid = [0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8]
        p0 = 1.5 / 1268
        f = [p0 * (x / 0.2) ** -4.0 if x >= 0.15 else 1.0 for x in grid]          # the 10% point is ignored
        a, x0 = al.side_tail(grid, f, 1268)
        self.assertAlmostEqual(a, 4.0, places=9)
        self.assertAlmostEqual(x0, 0.2, places=9)

    def test_tail_hooks_reproduce_tailevt(self):
        one = allocate.tail_hook("evt1")      # docs/reviews/tail_evt_20261222/summary.json hook
        self.assertAlmostEqual(one["alpha"], 3.3570894522066355, places=9)
        self.assertAlmostEqual(one["down"], 0.34366676141271196, places=9)
        self.assertAlmostEqual(one["up"], 0.0876412142855557, places=9)
        two = allocate.tail_hook("evt")
        self.assertAlmostEqual(two["alpha_down"], one["alpha_by_side"]["down"], places=9)
        self.assertAlmostEqual(two["alpha_up"], one["alpha_by_side"]["up"], places=9)
        self.assertAlmostEqual(two["down"], one["down"], places=9)          # same slope on the down side

    def test_side_alphas_in_scenarios(self):
        b = al.Book("C", 0.0, 1e-12, noise_sum_sd=0.0)
        crash = {"events": 0, "exposure_years": 10.0, "rate": 0.0}
        basket = {"events": 1e7, "days": 1e10, "down": 0.2, "up": 0.2, "alpha": 3.0, "alpha_up": 8.0}
        base = al.scenario_base([b], [], crash, basket, S=100_000, seed=3)
        p0 = (1e7 + 0.5) / 1e10
        for key, a in (("move_down", 3.0), ("move_up", 8.0)):
            expect = 1 - math.exp(-365 * p0 * (0.3 / 0.2) ** -a)     # P(annual max >= 30%)
            self.assertAlmostEqual((base[key] >= 0.3).mean(), expect, delta=0.005)

    def test_allocate_hooks_off_is_identical(self):
        books = [al.Book("A", 3.0, 0.5, noise_sum_sd=300.0), al.Book("B", 1.0, 0.1, noise_sum_sd=100.0)]
        base = al.scenario_base(books, [], {"events": 0, "exposure_years": 10.0, "rate": 0.0},
                                {"events": 0, "days": 1000, "down": 0.2, "up": 0.2, "alpha": 3.0}, S=3000, seed=12)
        a = al.allocate(books, base, 0.04)
        b = al.allocate(books, base, 0.04, mean_fn=lambda bk, L: None, transform=None)
        np.testing.assert_array_equal(a["w"], b["w"])
        c = al.allocate(books, base, 0.04, transform=lambda R: R - 0.5)    # every book loses half: all cash
        self.assertEqual(float(c["w"].sum()), 0.0)
        d = al.allocate(books, base, 0.04, mean_fn=lambda bk, L: (bk.m - 50.0, bk.v) if bk.id == "A" else None)
        self.assertEqual(float(d["w"][0]), 0.0)                            # a -50 bp/day mean gets no weight

    def test_population_hook_columns_cite_sources(self):
        pop = allocate.load_population()
        for k in ("CARRY_KHL", "VAULT_LLP", "VAULT_HLP", "ORDERLY_CLAMP"):
            self.assertTrue(0 < float(pop[k]["usd_share"]) <= 1, k)
            self.assertRegex(pop[k]["usd_share_source"], r"[\w/.-]+(:\d+| usd_share)", k)
        self.assertRegex(pop["CARRY_KHL"]["episode_life_source"], r"halflife_by_class\.csv:2")
        self.assertAlmostEqual(float(pop["CARRY_KHL"]["episode_life_days"]),
                               al.weibull_mean_life(7.48484, 0.825949), delta=0.005)


class LegacyAndV2Runs(unittest.TestCase):
    def test_legacy_reproduces_the_v1_output(self):
        # tests/fixtures/allocator_legacy_s800.json: the v1 code at ebd122196, run --S 800, generated_utc removed
        import json
        with tempfile.TemporaryDirectory() as d:
            allocate.main(["run", "--legacy", "--S", "800", "--out-dir", d])
            got = json.loads((Path(d) / "allocation.json").read_text())
        got.pop("generated_utc")
        want = json.loads((ROOT / "tests/fixtures/allocator_legacy_s800.json").read_text())

        def same(a, b, path=""):
            if isinstance(a, dict):
                self.assertEqual(set(a), set(b), path)
                for k in a:
                    same(a[k], b[k], f"{path}/{k}")
            elif isinstance(a, list):
                self.assertEqual(len(a), len(b), path)
                for i, (x, y) in enumerate(zip(a, b)):
                    same(x, y, f"{path}[{i}]")
            elif isinstance(a, float) and isinstance(b, float):
                self.assertAlmostEqual(a, b, delta=1e-9 * max(1.0, abs(b)), msg=path)   # BLAS summation order only
            else:
                self.assertEqual(a, b, path)
        same(got, want)

    def test_v2_run_end_to_end(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            allocate.main(["run", "--S", "300", "--out-dir", d])
            js = json.loads((Path(d) / "allocation.json").read_text())
            md = next(Path(d).glob("*.md")).read_text().splitlines()
        self.assertEqual(js["schema"], "allocator/3")
        self.assertEqual(js["hooks"]["tail"], "netted")
        self.assertEqual({(r["stake_eur"], r["case"]) for r in js["owner_table"]},
                         {(s, c) for s in (2000.0, 10000.0, 25000.0, 50000.0) for c in "ab"})
        for r in js["owner_table"]:
            self.assertLessEqual(sum(r["1.0"]["weights"].values()), 1.0 + 1e-6)
            if r["case"] == "b":     # gated: only go_real passes (CARRY_KHL) may hold
                self.assertEqual(sum(v for k, v in r["1.0"]["weights"].items() if k != "CARRY_KHL"), 0.0)
        self.assertEqual(md[2], "## Résumé pour le propriétaire")
        self.assertLessEqual(len(md), 90)


class Barbell(unittest.TestCase):
    """M934 (SIZING, x_sizing_v1 R874): sleeve share with its 99% one-year loss at most the core's yearly interest."""

    def test_flat_core_closed_form(self):
        # flat 2% core, q99 10%: w 0.10 <= (1 - w) 0.02 -> w = 0.02 / 0.12 = 1/6
        w = al.barbell_weight(0.10, 1000.0, lambda a: 0.02 * a)
        self.assertAlmostEqual(w, 1 / 6, places=8)

    def test_ladder_with_cap_by_hand(self):
        # stake 10,000; 3% to 5,000 then 1%: core 10,000 (1 - w) earns 150 + 0.01 (10,000 (1 - w) - 5,000)
        # = 200 - 100 w; the sleeve loses 2,000 w at q99 20%: 2,100 w = 200 -> w = 0.0952381
        lad = [("a", 0.03, 0.0, 5000.0), ("m", 0.01, 0.0, None)]
        self.assertAlmostEqual(al.ladder_interest(10000.0, lad), 200.0, places=9)
        self.assertEqual(al.ladder_interest(0.0, lad), 0.0)
        w = al.barbell_weight(0.20, 10000.0, lambda a: al.ladder_interest(a, lad))
        self.assertAlmostEqual(w, 200.0 / 2100.0, places=8)
        # after-tax rung: 2% taxed at 31.4% earns 1.372%
        self.assertAlmostEqual(al.ladder_interest(1000.0, [("x", 0.02, 0.314, None)]), 13.72, places=9)

    def test_no_loss_gives_w_max(self):
        self.assertEqual(al.barbell_weight(0.0, 1000.0, lambda a: 0.02 * a, w_max=0.5), 0.5)
        self.assertEqual(al.barbell_weight(-0.05, 1000.0, lambda a: 0.02 * a), 1.0)

    def test_stats_by_hand(self):
        # sleeve 10% of 1,000 on R = (-50%, +10%, +10%, +10%); core 900 at 2% = 18; ladder alone 20
        st = al.barbell_stats([-0.5, 0.1, 0.1, 0.1], 0.1, 1000.0, lambda a: 0.02 * a)
        self.assertAlmostEqual(st["core_interest_eur"], 18.0, places=9)
        self.assertAlmostEqual(st["eur_yr"], 13.0, places=9)            # (-32 + 28 x 3) / 4
        self.assertAlmostEqual(st["over_ladder_eur_yr"], -7.0, places=9)
        self.assertAlmostEqual(st["p_loss_1y"], 0.25, places=12)
        self.assertAlmostEqual(st["p_beat_ladder"], 0.75, places=12)
        self.assertAlmostEqual(st["one_in_20_loss_eur"], 23.0, places=9)  # sorted -28 x 3, 32: -28 + 0.85 x 60
        self.assertAlmostEqual(st["one_in_100_loss_eur"], 30.2, places=9)  # -28 + 0.97 x 60


class NettedTailV3(unittest.TestCase):
    """M1103 netted account tail and the v3 venue inputs (ALLOCATOR3, docs/reviews/allocator_v3_20261223.md)."""

    def test_mixed_liq_moves_by_hand(self):
        # L 2: N = 1 a side. Centre split (lab.rebalance): x = (0.95 (1 - 1/6) + (7/6) 0.05) / (0.95 + 7/6)
        # = 0.85 / 2.116667 = 0.401575 = e_k; d_k = (0.401575 - 0.05) / 1.05 = 0.334833 (short-side formula, mixed);
        # e_h = 0.598425, d_h = (0.598425 - 1/6) / (7/6) = 0.370079. SIZING printed 33.5% / 37.0% at 2x.
        dk, dh = al.mixed_liq_moves(2.0, 0.05, 1 / 6)
        e_k = 0.85 / (0.95 + 7 / 6)
        self.assertAlmostEqual(dk, (e_k - 0.05) / 1.05, places=12)
        self.assertAlmostEqual(dh, (1 - e_k - 1 / 6) / (7 / 6), places=12)
        self.assertAlmostEqual(dk, 0.334833, places=6)
        self.assertAlmostEqual(dh, 0.370079, places=6)
        # 3x: N = 1.5, x = (0.95 (2/3 - 1/6) + (7/6) 0.05) / (0.95 + 7/6) = 0.533333 / 2.116667 = 0.251969 of N
        dk3, _ = al.mixed_liq_moves(3.0, 0.05, 1 / 6)
        self.assertAlmostEqual(dk3, (1.5 * 0.5333333333333333 / 2.1166666666666667 / 1.5 - 0.05) / 1.05, places=9)
        self.assertLess(dk3, dk)

    def test_annual_max_inversion_by_hand(self):
        x, f = [0.1, 0.2, 0.4], [1e-2, 1e-3, 1e-4]
        rng = np.random.default_rng(0)
        # u = exp(-365 f(0.2)) with g = 1: P(M >= 0.2) = 1 - u exactly, so the draw is 0.2
        u = np.array([math.exp(-365 * 1e-3), math.exp(-365 * 1e-2), 1.0 - 1e-15, 1e-300])
        m = al.annual_max_from_freq(x, f, rng, 4, 365, None, u)
        self.assertAlmostEqual(m[0], 0.2, places=12)
        self.assertAlmostEqual(m[1], 0.1, places=12)
        self.assertAlmostEqual(m[2], 0.4, places=12)     # target below the smallest frequency: last grid point
        self.assertAlmostEqual(m[3], 0.1, places=12)     # target above the largest: first grid point
        # between points: log-log interpolation; f(M) = sqrt(1e-3 x 1e-4) gives M = sqrt(0.2 x 0.4)
        t = math.sqrt(1e-3 * 1e-4)
        m2 = al.annual_max_from_freq(x, f, rng, 1, 365, np.array([2.0]), np.array([math.exp(-365 * 2.0 * t)]))
        self.assertAlmostEqual(m2[0], math.sqrt(0.08), places=12)

    def test_crash_floor_by_hand(self):
        k, h = al.netted_crash_floor([0.7, -0.3, 0.0], 0.438, 0.209)
        np.testing.assert_allclose(k, [0.7 * 0.438, 0.3 * 0.209, 0.0], atol=1e-15)
        np.testing.assert_allclose(h, [0.7 * 0.209, 0.3 * 0.438, 0.0], atol=1e-15)

    def test_book_returns_netted_by_hand(self):
        b = al.Book("C", 0.0, 0.0, levered=True, mm=(0.05, 1 / 6), venue_share=(0.5, 0.5), liq_extra=0.00175,
                    netted=True)
        base = {"z": {"C": np.zeros(2)}, "noise": {"C": np.zeros(2)}, "crash_n": np.zeros(2), "shock": {},
                "horizon": 365, "acct_kraken": np.array([0.40, 0.10]), "acct_hl": np.array([0.0, 0.38]),
                "move_down": np.array([0.9, 0.9]), "move_up": np.array([0.9, 0.9])}
        r = al.book_returns(b, base, 2.0)
        dk, dh = al.mixed_liq_moves(2.0, 0.05, 1 / 6)
        # scenario 0: Kraken liquidated, 0.5 x 2 x (0.05 (1 + d_k) + 0.00175); scenario 1: HL at 0.38 >= 0.370
        self.assertAlmostEqual(r[0], -(0.05 * (1 + dk) + 0.00175), places=12)
        self.assertAlmostEqual(r[1], -((1 / 6) * (1 + dh) + 0.00175), places=12)
        self.assertAlmostEqual(r[0], -0.0684917, places=6)
        base["acct_hl"] = np.array([0.0, 0.36])                       # below d_h: nothing at 2x
        self.assertEqual(al.book_returns(b, base, 2.0)[1], 0.0)
        del base["acct_kraken"]
        with self.assertRaises(ValueError):
            al.book_returns(b, base, 2.0)

    def test_scenario_base_unchanged_without_accounts(self):
        books = [al.Book("A", 1.0, 0.1, noise=np.arange(50.0), levered=True)]
        sh = [al.Shock("s", 2, 50.0, [0.5], {"A": 0.5})]
        crash = {"events": 1, "exposure_years": 3.0}
        bk = {"events": 1, "days": 1000, "alpha": 3.0, "down": 0.2, "up": 0.2}
        acc = {"x": [0.05, 0.5], "f_kraken": [1e-2, 1e-6], "f_hl": [1e-2, 1e-6], "net_share": [0.1, -0.2]}
        b0 = al.scenario_base(books, sh, crash, bk, S=300, seed=1, fx_sd_annual=0.08)
        b1 = al.scenario_base(books, sh, crash, {**bk, "accounts": acc}, S=300, seed=1, fx_sd_annual=0.08)
        for k in ("crash_n", "move_down", "move_up", "fx"):
            np.testing.assert_array_equal(b0[k], b1[k])
        np.testing.assert_array_equal(b0["noise"]["A"], b1["noise"]["A"])
        self.assertNotIn("acct_kraken", b0)
        self.assertTrue((b1["acct_kraken"] >= 0.05 - 1e-12).all())

    def test_netted_accounts_match_sizing(self):
        import json
        na = allocate.netted_accounts()
        s = json.loads((ROOT / "experiments/x_sizing_v1/results/summary.json").read_text())["tails"]["mixed"]
        self.assertEqual(na["days"], 297)
        self.assertLess(na["window"][1], "2026-10-01")
        for k in ("kraken", "hl"):
            self.assertAlmostEqual(na["x99"][k], s["x99"][k], places=7)
            for L in ("1.5", "2.0", "3.0"):   # the CSV's 8 digits move the GARCH fit a little: within a factor 1.4
                self.assertLess(abs(math.log(na["p_liq_per_year"][L][k] / s["p_liq_per_year"][L][k])), math.log(1.4))

    def test_tail_switch_and_venue_inputs(self):
        import json
        pop = allocate.load_population()
        post = allocate.posteriors(pop)
        rates = json.loads(allocate.RATES.read_text())
        checks = allocate.load_checks(None)
        args = type("A", (), {})()
        o = allocate.v2_options(args)
        self.assertEqual((o["tail"], o["venue"]), ("netted", "review"))
        books, shocks, _, basket, *_ = allocate.build_v2(pop, post, checks, rates, 10000.0, o)
        self.assertTrue(books[0].netted and "accounts" in basket)
        kr = next(x for x in shocks if x.name == "kraken_failure")
        self.assertEqual(kr.events, 0)
        books2, shocks2, _, basket2, *_ = allocate.build_v2(pop, post, checks, rates, 10000.0,
                                                             {**o, "tail": "evt", "venue": "v2"})
        self.assertFalse(books2[0].netted or "accounts" in basket2)
        kr2 = next(x for x in shocks2 if x.name == "kraken_failure")
        self.assertEqual((kr2.events, kr2.exposure_years, kr2.severities), (4, 4 / 0.015, [0.25]))
        # Garwood 90% for 0 events: upper chi2(0.95, 2) / 2 = -ln(0.05) = 2.995732 per exposure
        vi = allocate.venue_inputs("review")
        (ev, yrs), _, (lo, hi) = vi["kraken"]
        self.assertEqual((ev, lo), (0, 0.0))
        self.assertAlmostEqual(hi * yrs, -math.log(0.05), places=6)
        # 4 events (Hyperliquid at C4, ALLOCATOR3 = mode c4): chi2(0.05, 8) / 2 = 1.366318, chi2(0.95, 10) / 2 = 9.153519
        vi4 = allocate.venue_inputs("c4")
        (ev4, y4), _, (lo4, hi4) = vi4["hyperliquid"]
        self.assertEqual(ev4, 4)
        self.assertAlmostEqual(lo4 * y4, 1.366318, places=5)
        self.assertAlmostEqual(hi4 * y4, 9.153519, places=5)
        self.assertEqual(vi4["kraken"], vi["kraken"])
        self.assertEqual(vi4["dex_other"], vi["dex_other"])
        # VENUEHAZ2 default: Hyperliquid at C3 perp DEXs + bridges, 1 failure; Garwood chi2(0.05, 2) / 2 = -ln(0.95)
        # = 0.051293, chi2(0.95, 4) / 2 = 4.743865 per exposure
        (e1, y1), sev1, (lo1, hi1) = vi["hyperliquid"]
        self.assertEqual(e1, 1)
        self.assertAlmostEqual(lo1 * y1, -math.log(0.95), places=6)
        self.assertAlmostEqual(hi1 * y1, 4.743865, places=5)
        self.assertEqual(sorted(sev1), [0.0, 0.0, 0.9501568134415587, 1.0])
        self.assertGreater(y1, 20.0)
        (ea, ya), _, _ = allocate.venue_inputs("c3all")["hyperliquid"]
        self.assertEqual(ea, 1)
        self.assertGreater(ya, y1)
        with self.assertRaises(ValueError):
            allocate.venue_inputs("c5")

    def test_c3_class_functions(self):
        """VENUEHAZ2 known answers for scripts/venue_hazard_classes.py's C3 helpers (hand-computed)."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("vhc", ROOT / "scripts" / "venue_hazard_classes.py")
        vhc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vhc)
        Y = vhc.YEAR_S
        t0 = 1.6e9                                          # 2020-09-13, everything before the 2026-10-01 cut
        t = [t0, t0 + Y, t0 + 2 * Y, t0 + 2.5 * Y, t0 + 3 * Y]
        v = [2e9, 5e8, 9e8, 1.2e9, 3e8]
        # $2B at t0 is too young; $1.2B at 2.5 years is the first qualifying point
        self.assertAlmostEqual(vhc.c3_entry(t, v), t0 + 2.5 * Y, places=3)
        self.assertIsNone(vhc.c3_entry(t, [5e8] * 5))
        # aged from an earlier launch (first_s one year before the series): $9e8 still too small, so 2.5 y again;
        # with min_tvl 8e8 the 2-year point qualifies (age 3 y)
        self.assertAlmostEqual(vhc.c3_entry(t, v, min_tvl=8e8, first_s=t0 - Y), t0 + 1 * Y + Y, places=3)
        # absorbing: from 2.5 y to the last point + 7 days = 0.5 + 7 / 365.25 years
        self.assertAlmostEqual(vhc.c3_exposure(t, v, t0 + 2.5 * Y), 0.5 + 7 / 365.25, places=9)
        self.assertEqual(vhc.c3_exposure(t, v, None), 0.0)
        # strict: only the $1.2B point counts, for at most the 7-day gap
        self.assertAlmostEqual(vhc.c3_exposure_strict(vhc._vh(), t, v), 7 / 365.25, places=9)
        # severity: (126 - 26) / 1000 = 10%; compensated in full -> 0; capped at 1
        self.assertAlmostEqual(vhc.severity(126e6, 26e6, 1e9), 0.1, places=12)
        self.assertEqual(vhc.severity(126e6, None, 1e9, compensated=126e6), 0.0)
        self.assertEqual(vhc.severity(3e9, 0, 1e9), 1.0)
        self.assertEqual(vhc.severity(1e6, 0, 0.0), 0.0)
        self.assertEqual(vhc.tvl_before(t, v, t0 + 2.5 * Y), 9e8)
        # the cut: a point at 2026-10-01 00:00 UTC is dropped
        kept, dropped = vhc.c3_cut([{"date": vhc.CUT_S - 1, "totalLiquidityUSD": 5}, {"date": vhc.CUT_S, "totalLiquidityUSD": 7}])
        self.assertEqual((kept, dropped), ([(vhc.CUT_S - 1, 5.0)], 1))

    def test_lep_is_the_first_rung(self):
        import json
        from lab import eur_base as eb
        rates = json.loads(allocate.RATES.read_text())
        lad = allocate.ladder_spec(rates, lep=True)
        self.assertEqual(lad[0][0], "lep")
        # 10,000 EUR all in the LEP at 2.5% tax-free; 12,000: 10,000 at 2.5% + 2,000 in the Livret A
        self.assertAlmostEqual(eb.cash_ladder(10000.0, lad)[0], 0.025, places=12)
        la = rates["eur_cash"]["livret_a_pct"] / 100
        self.assertAlmostEqual(eb.cash_ladder(12000.0, lad)[0], (250.0 + 2000.0 * la) / 12000.0, places=12)
        self.assertEqual([x[0] for x in allocate.ladder_spec(rates)], ["livret_a", "ldds", "mmf"])


if __name__ == "__main__":
    unittest.main()
