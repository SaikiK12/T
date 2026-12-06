"""lab/forecast.py: causal scaling, fixed-weight combination, volatility targeting and buffers."""
import math
import unittest
from unittest import mock

import numpy as np

from lab import forecast


class ForecastScalarTests(unittest.TestCase):
    def test_mean_absolute_nonzero_history_sets_the_scalar(self):
        self.assertAlmostEqual(forecast.forecast_scalar([10.0, -10.0], target_abs=10.0), 1.0)
        self.assertAlmostEqual(forecast.forecast_scalar([0.0, 5.0, -15.0], target_abs=10.0), 1.0)
        self.assertEqual(forecast.forecast_scalar([0.0, 0.0]), 0.0)
        self.assertEqual(forecast.forecast_scalar([0.0, 0.0], target_abs=7.5), 0.0)

    def test_invalid_target_and_history_are_rejected(self):
        for bad in (0, -1, float("inf"), float("nan")):
            with self.subTest(target_abs=bad), self.assertRaises(ValueError):
                forecast.forecast_scalar([1.0], target_abs=bad)
        for bad in ([], [1.0, float("nan")], [1.0, float("inf")]):
            with self.subTest(history=bad), self.assertRaises(ValueError):
                forecast.forecast_scalar(bad)


class CausalForecastScalarTests(unittest.TestCase):
    def test_row_t_uses_only_prior_nonzero_observations(self):
        x = np.array([10.0, 20.0, 0.0, 40.0, 80.0])
        got = forecast.causal_forecast_scalar(x, target_abs=10.0, window=None, min_periods=1)
        np.testing.assert_allclose(got, [0.0, 1.0, 2.0 / 3.0, 2.0 / 3.0, 3.0 / 7.0],
                                   rtol=0, atol=1e-12)

    def test_window_and_min_periods_control_usable_history(self):
        x = np.array([10.0, 10.0, 10.0, 10.0])
        got = forecast.causal_forecast_scalar(x, target_abs=10.0, window=2, min_periods=2)
        np.testing.assert_allclose(got, [0.0, 0.0, 1.0, 1.0], rtol=0, atol=1e-12)
        # No backfill: early rows stay flat even though later history exists.
        self.assertEqual(got[0], 0.0)

    def test_matches_a_naive_loop_and_ignores_current_and_future_rows(self):
        rng = np.random.default_rng(7)
        x = rng.normal(size=200)
        x[rng.random(200) < 0.3] = 0.0
        got = forecast.causal_forecast_scalar(x, target_abs=7.5, window=30, min_periods=5)
        want = np.zeros(len(x))
        for t in range(len(x)):
            prior = x[max(0, t - 30):t]
            prior = prior[prior != 0]
            if len(prior) >= 5 and np.abs(prior).sum() > 0:
                want[t] = 7.5 / np.abs(prior).mean()
        np.testing.assert_allclose(got, want, rtol=1e-12, atol=1e-12)
        changed = x.copy()
        changed[100:] = 1e6
        later = forecast.causal_forecast_scalar(changed, target_abs=7.5, window=30, min_periods=5)
        np.testing.assert_allclose(later[:101], got[:101], rtol=0, atol=0)

    def test_invalid_window_min_periods_and_target_are_rejected(self):
        for kwargs in ({"min_periods": 0}, {"window": 0}, {"window": -2}, {"target_abs": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                forecast.causal_forecast_scalar([1.0, 2.0], **kwargs)

    def test_min_periods_above_window_is_rejected(self):
        for window, min_periods in ((5, 6), (1, 2), (2, 20), (252, 253)):
            with self.subTest(window=window, min_periods=min_periods), self.assertRaises(ValueError):
                forecast.causal_forecast_scalar([1.0] * 30, window=window, min_periods=min_periods)
        # The default min_periods=20 conflicts with a short window, so the caller must choose both.
        with self.assertRaises(ValueError):
            forecast.causal_forecast_scalar([1.0] * 30, window=5)

    def test_min_periods_equal_to_window_is_allowed(self):
        got = forecast.causal_forecast_scalar([10.0] * 5, target_abs=10.0, window=3, min_periods=3)
        np.testing.assert_allclose(got, [0.0, 0.0, 0.0, 1.0, 1.0], rtol=0, atol=1e-12)
        got = forecast.causal_forecast_scalar([10.0] * 3, target_abs=10.0, window=1, min_periods=1)
        np.testing.assert_allclose(got, [0.0, 1.0, 1.0], rtol=0, atol=1e-12)

    def test_window_none_ignores_the_min_periods_ceiling(self):
        got = forecast.causal_forecast_scalar([10.0] * 30, window=None, min_periods=25)
        self.assertEqual(int((got > 0).sum()), 5)

    def test_bool_window_and_min_periods_are_rejected(self):
        for kwargs in ({"window": True}, {"window": False}, {"min_periods": True},
                       {"min_periods": False}, {"window": True, "min_periods": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                forecast.causal_forecast_scalar([1.0, 2.0], **kwargs)

    def test_non_integer_window_and_min_periods_are_rejected(self):
        for kwargs in ({"window": 2.0}, {"window": "3"}, {"min_periods": 1.0}, {"min_periods": None}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                forecast.causal_forecast_scalar([1.0, 2.0], **kwargs)


class ScaleForecastTests(unittest.TestCase):
    def test_scales_broadcasts_and_caps(self):
        np.testing.assert_allclose(forecast.scale_forecast([5.0, -5.0, 30.0], 2.0, cap=20.0),
                                   [10.0, -10.0, 20.0])
        np.testing.assert_allclose(forecast.scale_forecast([[1.0], [2.0]], [1.0, 2.0, 3.0]),
                                   [[1.0, 2.0, 3.0], [2.0, 4.0, 6.0]])

    def test_nonfinite_inputs_and_bad_cap_are_rejected(self):
        with self.assertRaises(ValueError):
            forecast.scale_forecast([np.nan], 1.0)
        with self.assertRaises(ValueError):
            forecast.scale_forecast([1.0], np.inf)
        with self.assertRaises(ValueError):
            forecast.scale_forecast([1.0], 1.0, cap=0)


class DiversificationMultiplierTests(unittest.TestCase):
    def test_uncorrelated_equal_weights_get_sqrt_n_credit(self):
        self.assertAlmostEqual(
            forecast.diversification_multiplier([0.5, 0.5], [[1.0, 0.0], [0.0, 1.0]]), math.sqrt(2))
        self.assertAlmostEqual(forecast.diversification_multiplier([1.0], [[1.0]]), 1.0)

    def test_perfect_correlation_gets_no_credit_and_cap_binds(self):
        self.assertAlmostEqual(
            forecast.diversification_multiplier([0.5, 0.5], [[1.0, 1.0], [1.0, 1.0]]), 1.0)
        ten = [0.1] * 10
        self.assertAlmostEqual(
            forecast.diversification_multiplier(ten, np.eye(10), cap=2.5), 2.5)

    def test_negative_correlations_are_floored_at_zero_by_default(self):
        weights = [0.5, 0.5]
        corr = [[1.0, -0.5], [-0.5, 1.0]]
        self.assertAlmostEqual(forecast.diversification_multiplier(weights, corr), math.sqrt(2))
        self.assertAlmostEqual(
            forecast.diversification_multiplier(weights, corr, floor=-1.0), 2.0)

    def test_invalid_weights_and_correlations_are_rejected(self):
        for weights, corr in (([0.5, 0.6], np.eye(2)),
                              ([1.0, -1.0], np.eye(2)),
                              ([0.5, 0.5], [[1.0, 2.0], [0.0, 1.0]]),
                              ([0.5, 0.5], [[1.0, 0.2], [0.1, 1.0]])):
            with self.subTest(weights=weights, corr=corr), self.assertRaises(ValueError):
                forecast.diversification_multiplier(weights, corr)

    def test_zero_variance_returns_the_cap_not_one(self):
        # Equal weights with correlation -1 and no flooring: w'Hw = 0, so 1/sqrt diverges and the cap binds.
        anti = [[1.0, -1.0], [-1.0, 1.0]]
        self.assertEqual(forecast.diversification_multiplier([0.5, 0.5], anti, floor=-1.0), 2.5)
        self.assertEqual(forecast.diversification_multiplier([0.5, 0.5], anti, cap=1.7, floor=-1.0), 1.7)
        self.assertEqual(forecast.diversification_multiplier([0.5, 0.5], anti, floor=None), 2.5)

    def test_variance_just_above_the_zero_threshold_is_capped_by_the_formula(self):
        # w'Hw = 0.5 + 0.5 * rho. rho = -1 + 4e-12 gives 2e-12 > 1e-12, so 1/sqrt = 7.07e5 and the cap binds.
        corr = [[1.0, -1.0 + 4e-12], [-1.0 + 4e-12, 1.0]]
        self.assertEqual(forecast.diversification_multiplier([0.5, 0.5], corr, floor=-1.0), 2.5)
        # With a cap above 1/sqrt(2e-12) the formula value is returned, which shows the branch is not the cap.
        big = forecast.diversification_multiplier([0.5, 0.5], corr, cap=1e9, floor=-1.0)
        self.assertAlmostEqual(big / (1.0 / math.sqrt(2e-12)), 1.0, delta=1e-4)

    def test_variance_inside_the_zero_band_returns_the_cap(self):
        # rho = -1 + 1e-12 gives w'Hw = 5e-13 <= 1e-12: the cap, even with a cap far above 1/sqrt(variance).
        corr = [[1.0, -1.0 + 1e-12], [-1.0 + 1e-12, 1.0]]
        self.assertEqual(forecast.diversification_multiplier([0.5, 0.5], corr, cap=1e9, floor=-1.0), 1e9)

    def test_tiny_negative_variance_within_tolerance_returns_the_cap(self):
        # rho = -(1 + 5e-13) is inside the correlation tolerance; w'Hw = -2.5e-13 > -1e-12 and the smallest
        # eigenvalue -5e-13 > -1e-10, so this is rounding-level noise and not rejected.
        corr = [[1.0, -1.0 - 5e-13], [-1.0 - 5e-13, 1.0]]
        self.assertEqual(forecast.diversification_multiplier([0.5, 0.5], corr, floor=None), 2.5)

    def test_non_psd_matrix_is_rejected(self):
        # All off-diagonals -1 with three equal weights: w'Hw = -1/3, smallest eigenvalue -1.
        H = [[1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]]
        third = [1.0 / 3.0] * 3
        with self.assertRaises(ValueError):
            forecast.diversification_multiplier(third, H, floor=-1.0)
        with self.assertRaises(ValueError):
            forecast.diversification_multiplier(third, H, floor=None)

    def test_non_psd_matrix_is_rejected_even_when_w_h_w_is_positive(self):
        # The weights concentrate on one asset, so w'Hw > 0, but H itself is not PSD.
        H = [[1.0, 0.9, -0.9], [0.9, 1.0, 0.9], [-0.9, 0.9, 1.0]]
        self.assertLess(np.linalg.eigvalsh(np.array(H)).min(), -1e-10)
        w = [0.8, 0.1, 0.1]
        self.assertGreater(float(np.array(w) @ np.array(H) @ np.array(w)), 0.0)
        with self.assertRaises(ValueError):
            forecast.diversification_multiplier(w, H, floor=-1.0)

    def test_default_floor_makes_a_negative_matrix_psd(self):
        # With the default floor of 0 the same all -1 matrix becomes the identity and is accepted.
        H = [[1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]]
        self.assertAlmostEqual(forecast.diversification_multiplier([1.0 / 3.0] * 3, H), math.sqrt(3))

    def test_psd_boundary_matrix_with_zero_eigenvalue_is_accepted(self):
        # Perfect correlation has eigenvalues {0, 2}. The tiny negative rounding error must not raise.
        self.assertAlmostEqual(
            forecast.diversification_multiplier([0.5, 0.5], [[1.0, 1.0], [1.0, 1.0]]), 1.0)
        H = np.full((4, 4), 1.0 / 3.0)
        np.fill_diagonal(H, 1.0)
        # Eigenvalues are 0 (x3 within rounding) and 2.0, so the matrix is PSD to rounding.
        self.assertGreaterEqual(np.linalg.eigvalsh(H).min(), -1e-10)
        self.assertAlmostEqual(forecast.diversification_multiplier([0.25] * 4, H), 1.0 / math.sqrt(
            0.25 * 0.25 * (4 + 12.0 / 3.0)))

    def test_eigenvalue_threshold_is_minus_1e_10(self):
        # Eigenvalues of [[1, r], [r, 1]] are 1 +/- r. Force the smallest eigenvalue via a mocked eigvalsh.
        H = np.eye(2)
        w = [0.5, 0.5]
        with mock.patch.object(forecast.np.linalg, "eigvalsh", return_value=np.array([-0.9e-10, 1.0])):
            self.assertAlmostEqual(forecast.diversification_multiplier(w, H), math.sqrt(2))
        with mock.patch.object(forecast.np.linalg, "eigvalsh", return_value=np.array([-1.1e-10, 1.0])):
            with self.assertRaises(ValueError):
                forecast.diversification_multiplier(w, H)

    def test_negative_variance_beyond_tolerance_is_rejected_independently_of_eigenvalues(self):
        # Even if the eigenvalue check were satisfied, w'Hw < -1e-12 must raise.
        H = [[1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]]
        with mock.patch.object(forecast.np.linalg, "eigvalsh", return_value=np.zeros(3)):
            with self.assertRaises(ValueError):
                forecast.diversification_multiplier([1.0 / 3.0] * 3, H, floor=-1.0)

    def test_combine_forecasts_propagates_the_cap_and_the_rejection(self):
        F = np.array([[1.0, 1.0]])
        anti = [[1.0, -1.0], [-1.0, 1.0]]
        np.testing.assert_allclose(
            forecast.combine_forecasts(F, [0.5, 0.5], corr=anti, corr_floor=-1.0), [2.5])
        H = [[1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]]
        with self.assertRaises(ValueError):
            forecast.combine_forecasts([[1.0, 1.0, 1.0]], [1.0 / 3.0] * 3, corr=H, corr_floor=-1.0)


class CombineForecastsTests(unittest.TestCase):
    def test_no_diversification_credit_without_a_correlation_matrix(self):
        F = np.array([[10.0, 20.0], [0.0, -10.0]])
        np.testing.assert_allclose(forecast.combine_forecasts(F, [0.25, 0.75]), [17.5, -7.5])

    def test_correlation_matrix_adds_fdm_and_clips_to_cap(self):
        F = np.array([[10.0, 10.0]])
        got = forecast.combine_forecasts(F, [0.5, 0.5], corr=[[1.0, 0.0], [0.0, 1.0]])
        np.testing.assert_allclose(got, [10.0 * math.sqrt(2)])
        capped = forecast.combine_forecasts(F, [0.5, 0.5], corr=[[1.0, 0.0], [0.0, 1.0]], cap=12.0)
        np.testing.assert_allclose(capped, [12.0])

    def test_one_dimensional_input_is_a_single_strategy(self):
        np.testing.assert_allclose(forecast.combine_forecasts([1.0, -2.0], [1.0]), [1.0, -2.0])

    def test_invalid_forecasts_and_weights_are_rejected(self):
        with self.assertRaises(ValueError):
            forecast.combine_forecasts([[1.0, 2.0]], [0.5, 0.6])
        with self.assertRaises(ValueError):
            forecast.combine_forecasts([[1.0, np.nan]], [0.5, 0.5])
        with self.assertRaises(ValueError):
            forecast.combine_forecasts(np.zeros((0, 2)), [0.5, 0.5])


class VolatilityTargetPositionTests(unittest.TestCase):
    BASE = dict(forecast=10.0, capital=100_000.0, daily_vol=0.02, price=50_000.0,
                point_value=1.0, annual_vol_target=0.20)

    def test_matches_the_documented_formula(self):
        got = forecast.volatility_target_position(**self.BASE, trading_days=252)
        daily_cash = 100_000.0 * 0.20 / math.sqrt(252)
        self.assertAlmostEqual(float(got), daily_cash / (50_000.0 * 0.02), places=12)

    def test_forecast_weight_and_idm_scale_linearly(self):
        base = float(forecast.volatility_target_position(**self.BASE))
        half = float(forecast.volatility_target_position(
            **{**self.BASE, "forecast": 5.0}, weight=0.5, idm=2.0))
        self.assertAlmostEqual(half, base * 0.5, places=12)
        doubled = float(forecast.volatility_target_position(**self.BASE, weight=2.0))
        self.assertAlmostEqual(doubled, base * 2.0, places=12)

    def test_invalid_inputs_are_rejected(self):
        for patch in ({"capital": 0}, {"daily_vol": 0}, {"price": -1}, {"point_value": 0},
                      {"annual_vol_target": 0}, {"weight": -1}, {"idm": -1},
                      {"avg_abs_forecast": 0}, {"trading_days": 0}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                forecast.volatility_target_position(**{**self.BASE, **patch})


class BufferTests(unittest.TestCase):
    def test_position_buffer_is_a_fraction_of_absolute_average_position(self):
        np.testing.assert_allclose(forecast.position_buffer([-10.0, 20.0], 0.1), [1.0, 2.0])
        with self.assertRaises(ValueError):
            forecast.position_buffer([1.0], -0.1)

    def test_position_buffer_rejects_nonfinite_average_position(self):
        for bad in ([np.nan, 5.0], [np.inf, 5.0], [-np.inf], np.nan, [[1.0, np.nan]]):
            with self.subTest(average_position=bad), self.assertRaises(ValueError):
                forecast.position_buffer(bad)

    def test_position_buffer_boundaries(self):
        np.testing.assert_allclose(forecast.position_buffer([0.0, -0.0], 0.1), [0.0, 0.0])
        np.testing.assert_allclose(forecast.position_buffer([-10.0, 20.0], 0.0), [0.0, 0.0])
        self.assertAlmostEqual(float(forecast.position_buffer(-3.0, 0.5)), 1.5)
        for bad in (np.nan, np.inf):
            with self.subTest(fraction=bad), self.assertRaises(ValueError):
                forecast.position_buffer([1.0], bad)

    def test_trades_to_the_nearest_edge_and_holds_inside_the_band(self):
        got = forecast.buffer_position(current=[12.0, 8.0, 10.5], target=10.0, buffer=1.0)
        np.testing.assert_allclose(got, [11.0, 9.0, 10.5])
        np.testing.assert_allclose(forecast.buffer_position([5.0, 5.0], [0.0, 10.0], 1.0), [1.0, 9.0])

    def test_invalid_buffers_and_nonfinite_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            forecast.buffer_position([1.0], [1.0], -1.0)
        with self.assertRaises(ValueError):
            forecast.buffer_position([np.nan], [1.0], 1.0)


class CostSpeedLimitTests(unittest.TestCase):
    def test_annual_cost_and_limit(self):
        got = forecast.cost_speed_limit(4.0, 12.0, 0.005, max_annual_sr=0.13)
        self.assertAlmostEqual(got["annual_cost_sr"], 0.08)
        self.assertTrue(got["within_limit"])
        self.assertFalse(forecast.cost_speed_limit(20.0, 12.0, 0.005)["within_limit"])

    def test_negative_or_nonfinite_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            forecast.cost_speed_limit(-1.0, 12.0, 0.005)
        with self.assertRaises(ValueError):
            forecast.cost_speed_limit(1.0, float("nan"), 0.005)


if __name__ == "__main__":
    unittest.main()
