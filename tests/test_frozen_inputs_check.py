import unittest

from scripts import frozen_inputs_check as f

H1, H2, H3 = "a" * 64, "b" * 64, "c" * 64
PREREG_A = f"""# PREREG
| `engine/src/data.rs` | {H1} |
{H1} scripts/run_x.py
- `docs/GATES.md` SHA-256 at registration: {H2}. Gate-0
- two paths on one line are ambiguous: lab/a.py lab/b.py {H3}
"""
PREREG_B = f"""engine/src/data.rs  {H1}
docs/GATES.md {H3}
"""
TRACKED = {"engine/src/data.rs", "scripts/run_x.py", "docs/GATES.md", "lab/a.py", "lab/b.py"}


class FrozenInputs(unittest.TestCase):
    def test_map_counts_lanes_per_version_and_skips_ambiguous_lines(self):
        m = f.frozen_map([PREREG_A, PREREG_B], TRACKED)
        self.assertEqual(m["engine/src/data.rs"][H1], 2)
        self.assertEqual(m["scripts/run_x.py"][H1], 1)
        self.assertEqual(dict(m["docs/GATES.md"]), {H2: 1, H3: 1})
        self.assertNotIn("lab/a.py", m)

    def test_leaving_a_frozen_version_fails_moving_between_frozen_versions_passes(self):
        m = f.frozen_map([PREREG_A, PREREG_B], TRACKED)
        self.assertEqual(f.violations([("engine/src/data.rs", H1, "d" * 64)], m), [("engine/src/data.rs", 2)])
        self.assertEqual(f.violations([("docs/GATES.md", H2, H3)], m), [])        # a restore to another frozen version
        self.assertEqual(f.violations([("docs/GATES.md", "e" * 64, "d" * 64)], m), [])   # never frozen
        self.assertEqual(f.violations([("lab/new.py", None, "d" * 64)], m), [])

    def test_the_pins_of_inputs_json_count_like_a_page(self):
        m = f.frozen_map([f.pins({"scripts/run_x.py": H1, "data/x.parquet": H2, "note": 3}), f.pins(["other"])], TRACKED)
        self.assertEqual({p: dict(h) for p, h in m.items()}, {"scripts/run_x.py": {H1: 1}})
        real = f.load_map()["scripts/record_vol_books.py"]
        self.assertIn("c2f82ed1b5a8efd06f6a225e844eeabb78a5ca2822001181987838a1ab19c1b4", real)
        fixed = f.load_map().get("scripts/run_resting_1x_fwd_fixed.py", {})
        self.assertIn("e73efff02c1299ba094a4d64da388258557af46ab6ae50c92c6a04733f743372", fixed)

    def test_allow_and_deletion(self):
        m = f.frozen_map([PREREG_A], TRACKED)
        self.assertEqual(f.violations([("scripts/run_x.py", H1, None)], m), [("scripts/run_x.py", 1)])
        self.assertEqual(f.violations([("scripts/run_x.py", H1, None)], m, {"scripts/run_x.py"}), [])


if __name__ == "__main__":
    unittest.main()
