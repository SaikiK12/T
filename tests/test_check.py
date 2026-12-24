import contextlib
import io
import sys
import unittest

from scripts.check import Result, share, side_by_side, summarize_counts


class GateAccountingTests(unittest.TestCase):
    def test_reports_methods_blocked_by_class_fixture_separately(self):
        class PassingCase(unittest.TestCase):
            def test_pass(self):
                pass

        class DirectSkipCase(unittest.TestCase):
            def test_skip(self):
                self.skipTest("synthetic direct skip")

        class FixtureSkipCase(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                raise unittest.SkipTest("synthetic class fixture skip")

            def test_first(self):
                self.fail("fixture-skipped test must not run")

            def test_second(self):
                self.fail("fixture-skipped test must not run")

        selected = [
            PassingCase("test_pass"),
            DirectSkipCase("test_skip"),
            FixtureSkipCase("test_first"),
            FixtureSkipCase("test_second"),
        ]
        result = unittest.TextTestRunner(
            stream=io.StringIO(), verbosity=0, resultclass=Result
        ).run(unittest.TestSuite(selected))

        counts = summarize_counts(selected, result, suite="fast", collected_count=8)

        self.assertTrue(result.wasSuccessful())
        self.assertEqual(counts["selected"], 4)
        self.assertEqual(counts["started"], 2)
        self.assertEqual(counts["direct_skipped_methods"], 1)
        self.assertEqual(counts["class_fixture_skipped_methods"], 2)
        self.assertEqual(counts["fast_deferred_methods"], 4)
        self.assertEqual(len(result.skipped), 2)
        self.assertEqual(counts["class_fixture_skips"][0]["selected_methods"], 2)
        self.assertEqual(
            summarize_counts(selected, result, suite="full", collected_count=8)["fast_deferred_methods"],
            0,
        )


class SideBySideTests(unittest.TestCase):
    def test_shares_hold_whole_modules_and_every_test_once(self):
        tests = []
        for name, size in (("a", 7), ("b", 3), ("c", 3), ("d", 1), ("e", 1)):
            case = type("Case", (unittest.TestCase,), {"__module__": name, **{f"test_{i}": lambda self: None for i in range(size)}})
            tests += [case(f"test_{i}") for i in range(size)]
        shares = [share(tests, k, 3) for k in range(3)]
        self.assertEqual(sorted(id(t) for s in shares for t in s), sorted(map(id, tests)))
        self.assertEqual([sorted({type(t).__module__ for t in s}) for s in shares], [["a"], ["b", "d"], ["c", "e"]])

    def run_with(self, body):
        """Two processes of a stand-in for this script, which writes its report by `body` (k: its share; r: its report; exit code c)."""
        child = ("import json,sys;a=sys.argv;k=a[a.index('--share')+1][0];c=0;r=dict(tests_run=2,failures=[],errors=[],pytest=dict(tests=1,status='RAN'))\n" + body
                 + "\nif r: json.dump(r,open(a[a.index('--report')+1],'x'))\nsys.exit(c)")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = side_by_side("fast", 2, command=(sys.executable, "-c", child))
        return code, out.getvalue()

    def test_side_by_side_adds_up_and_fails_when_a_process_fails_or_says_nothing(self):
        code, out = self.run_with("")
        self.assertEqual(code, 0)
        self.assertIn("4 unittest and 2 pytest tests run, 0 failed", out)
        code, out = self.run_with("if k=='1': r['failures']=['tests.x.Y.test_z']; c=1")
        self.assertEqual(code, 1)
        self.assertIn("1 failed\n  tests.x.Y.test_z", out)
        code, out = self.run_with("if k=='1': r=None")
        self.assertEqual(code, 1)
        self.assertIn("1 process(es) without a report", out)
        self.assertEqual(self.run_with("c=int(k)")[0], 1)


if __name__ == "__main__":
    unittest.main()
