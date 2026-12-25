"""Audit of the holdout/split guards (BUGINFER unit, sub-agent C). Small synthetic panels only; runs in seconds."""
import csv
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from lab import engine, panel, registry, research, screen
from lab.config import split_of
from scripts.check_research_integrity import standing_copy

ROOT = Path(__file__).resolve().parents[1]


def small_universe(S=3, start="2023-12-01", end="2025-08-01", seed=0):
    """Hourly panel across the validation/holdout boundary; the holdout bar H (2025-07-01 00:00) is present."""
    t = np.arange(panel.ms(start), panel.ms(end), 3_600_000)
    T = len(t)
    rng = np.random.default_rng(seed)
    ret = (0.004 * rng.standard_normal((T, S))).astype(np.float32)
    return SimpleNamespace(p=SimpleNamespace(t=t, T=T), elig=np.ones((T, S), bool), ret=ret,
                           cmat=np.full((T, S), 0.0006, np.float32))


class TestForwardReturnConvention(unittest.TestCase):
    def test_final_return_of_rows_t0_t1_uses_close_t1_only(self):
        close = np.linspace(100.0, 110.0, 50)[:, None]
        fund = np.full_like(close, np.nan)
        t1 = 24
        base = engine.forward_returns(close, fund)
        bumped = close.copy()
        bumped[t1] *= 1.5
        later = close.copy()
        later[t1 + 1] *= 1.5
        self.assertFalse(np.allclose(engine.forward_returns(bumped, fund)[t1 - 1], base[t1 - 1]))
        np.testing.assert_array_equal(engine.forward_returns(later, fund)[:t1], base[:t1])


class TestEvalRulesGuard(unittest.TestCase):
    def guard(self, fn, H, T):
        u = SimpleNamespace(holdout_row=H, p=SimpleNamespace(T=T))
        for t1 in (H, H + 24):
            with self.assertRaises(PermissionError):
                fn(u, H - 48, t1)
        try:  # the last legal end on the daily grid must not be refused
            fn(u, H - 48, H - 24)
        except PermissionError:
            self.fail("guard refused t1 = H - 24, whose final return uses close[H-24]")
        except Exception:
            pass
        try:  # no holdout data present: ending at H == T reads no holdout price
            fn(SimpleNamespace(holdout_row=T, p=SimpleNamespace(T=T)), T - 48, T)
        except PermissionError:
            self.fail("guard refused t1 == T when the panel has no holdout rows")
        except Exception:
            pass

    def test_research_eval_rules_guard_is_exact(self):
        self.guard(lambda u, a, b: research.eval_rules(u, None, [], a, b), 240, 480)

    def test_evaluation_rule_days_guard_is_exact(self):
        from lab import evaluation
        self.guard(lambda u, a, b: evaluation.rule_days(u, None, [], a, b), 240, 480)


def check_screen_validation_ignores_holdout(test, make_screen):
    """A pre-holdout window's book must not depend on close[H] (H = first holdout row), i.e. on ret[H-1]."""
    u = small_universe()
    H = research.row_of(u.p, research.HOLDOUT)
    test.assertLess(H, u.p.T)
    ind = np.zeros_like(u.elig)
    ind[:, 0] = True
    parts, K = [(ind, 1)], 1.0
    s = make_screen(u)
    a, b = s.rows["validation"]
    base = s.run(parts, K, a, b)
    u.ret[H - 1, 0] += 0.5  # move close[H] for coin 0 only (the universe hedge cannot cancel it)
    moved = s.run(parts, K, a, b)
    for x, y in zip(base, moved):
        np.testing.assert_array_equal(x, y)


class TestScreenHoldoutBoundary(unittest.TestCase):
    def test_screen_validation_window_does_not_read_holdout_price(self):
        check_screen_validation_ignores_holdout(self, screen.Screen)

    def test_screen_holdout_window_is_whole_days_and_unread_by_default(self):
        u = small_universe()
        s = screen.Screen(u)
        a, b = s.rows["holdout"]
        self.assertEqual((b - a) % 24, 0)
        self.assertLessEqual(b, u.p.T)


def check_shift_ignores_price_at_limit(test, fn):
    """search.shifted_returns docstring: with limit = a window end, no later return leaks into the placebo."""
    close = np.cumprod(1 + 0.01 * np.random.default_rng(1).standard_normal((96, 2)), axis=0)
    fund = np.full_like(close, np.nan)
    limit = 48
    base = fn(SimpleNamespace(ret=engine.forward_returns(close, fund)), 5, limit)
    moved_close = close.copy()
    moved_close[limit:] *= 1.7  # every price from row `limit` on belongs to the later window
    moved = fn(SimpleNamespace(ret=engine.forward_returns(moved_close, fund)), 5, limit)
    np.testing.assert_array_equal(base[:limit], moved[:limit])


class TestSearchShiftBoundary(unittest.TestCase):
    def test_unfixed_shifted_returns_reproduces_boundary_leak(self):
        from lab import search  # outside this unit's edit scope; documents the one-row leak until fixed there
        with self.assertRaises(AssertionError):
            check_shift_ignores_price_at_limit(self, search.shifted_returns)


class TestSplitOf(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual([split_of(date(2023, 12, 31)), split_of(date(2024, 1, 1)), split_of(date(2025, 6, 30)),
                          split_of(date(2025, 7, 1))], ["disc", "val", "val", "hold"])

    def test_datetime_inputs_fail_loudly_not_silently(self):
        for x in (datetime(2025, 7, 1, 12), datetime(2025, 7, 1, tzinfo=timezone.utc)):
            with self.assertRaises(TypeError):
                split_of(x)


class TestProgramTrials(unittest.TestCase):
    def test_real_registry_matches_independent_count(self):
        path = ROOT / "registry" / "rounds.csv"
        with tempfile.TemporaryDirectory() as directory:
            registry.validate(standing_copy(path, directory))
        with open(path, newline="") as f:
            body = list(csv.reader(f))
        head = body[0]
        self.assertTrue(all(len(r) == len(head) for r in body))
        k = head.index("trials")
        values = [r[k] for r in body[1:] if r[k] != ""]
        self.assertTrue(all(v.isdigit() for v in values))  # no negative, decimal or text trial counts
        self.assertEqual(registry.program_trials(path), sum(int(v) for v in values))


if __name__ == "__main__":
    unittest.main()
