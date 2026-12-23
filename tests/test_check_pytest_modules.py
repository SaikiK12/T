"""scripts/check.py: pytest-style modules leave unittest discovery, run under pytest, and never count as passed
when pytest is missing."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from scripts import check

PYTEST_MODULE = "import pytest\n\n\ndef test_ok():\n    assert 1 == pytest.approx(1.0)\n"
UNITTEST_MODULE = ("import unittest\n\n\nclass Plain(unittest.TestCase):\n    def test_ok(self):\n"
                   "        import pytest  # inside a function: not an import-time dependency\n")


class ImportsPytest(unittest.TestCase):
    def test_import_time_statements_only(self):
        cases = {"import pytest\n": True, "from pytest import approx\n": True, "import pytest.mark as m\n": True,
                 "try:\n    import pytest\nexcept ImportError:\n    pytest = None\n": True,
                 "def f():\n    import pytest\n": False, "import pytest_extra\n": False,
                 "x = 'import pytest'\n": False, "import unittest\n": False, "def broken(:\n": False}
        with tempfile.TemporaryDirectory() as tmp:
            for source, expected in cases.items():
                path = Path(tmp) / "test_case.py"
                path.write_text(source, encoding="utf-8")
                self.assertEqual(check.imports_pytest(path), expected, source)


class Discovery(unittest.TestCase):
    def test_pytest_module_leaves_unittest_and_is_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "test_cifix_pyt_a.py").write_text(PYTEST_MODULE, encoding="utf-8")
            (Path(tmp) / "test_cifix_pyt_b.py").write_text(UNITTEST_MODULE, encoding="utf-8")
            loader = check.Loader()
            try:
                ids = [t.id() for t in check.flatten(loader.discover(tmp, top_level_dir=tmp))]
            finally:
                sys.path[:] = [p for p in sys.path if p != tmp]
                sys.modules.pop("test_cifix_pyt_b", None)
            self.assertEqual(ids, ["test_cifix_pyt_b.Plain.test_ok"])
            self.assertEqual([Path(p).name for p in loader.pytest_files], ["test_cifix_pyt_a.py"])

    def test_the_repository_modules_are_found(self):
        loader = check.Loader()
        loader.discover(str(check.ROOT / "tests"), top_level_dir=str(check.ROOT))
        self.assertIn("tests/test_rulebook.py", loader.pytest_files)


class RunPytest(unittest.TestCase):
    def test_missing_pytest_is_skipped_never_passed(self):
        with mock.patch.object(check.util, "find_spec", return_value=None):
            info = check.run_pytest(["tests/test_x.py"])
            required = check.run_pytest(["tests/test_x.py"], required=True)
        self.assertEqual((info["status"], info["passed"], info["tests"], info["ok"]), ("SKIPPED", 0, 0, True))
        self.assertEqual((required["status"], required["ok"], required["errors"]), ("SKIPPED", False, 1))
        self.assertEqual(check.run_pytest([])["status"], "NONE")

    @unittest.skipIf(check.util.find_spec("pytest") is None, "pytest is not installed (requirements-pytest.lock)")
    def test_counts_pass_and_fail_from_the_pytest_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test_cifix_pyt_run.py"
            path.write_text(PYTEST_MODULE + "\n\ndef test_bad():\n    assert 2 == pytest.approx(1.0)\n",
                            encoding="utf-8")
            info = check.run_pytest([str(path)])
        self.assertEqual((info["status"], info["tests"], info["passed"], info["failed"], info["ok"]),
                         ("RAN", 2, 1, 1, False))
        # A file outside --rootdir gets an empty JUnit classname; repository files read tests.test_x.test_y.
        self.assertEqual([ident.rsplit(".", 1)[-1] for ident in info["failures"]], ["test_bad"])


if __name__ == "__main__":
    unittest.main()
