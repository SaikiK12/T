import unittest

from scripts import run_mechanism_placebo as m


class Placebo(unittest.TestCase):
    def test_pairs(self):
        self.assertEqual(len(m.all_pairs()), 21)

    def test_contrast_and_placebo_on_a_floor_world(self):
        # a world where only mixed pairs earn: mixed 10, same-design 0
        fl = m.g.FLOORLESS
        ann = {frozenset(p): (10.0 if (p[0] in fl) != (p[1] in fl) else 0.0) for p in m.all_pairs()}
        self.assertAlmostEqual(m.contrast(ann, fl), 10.0)
        c0, allc, p = m.placebo(ann, fl)
        self.assertEqual(len(allc), 35)
        self.assertAlmostEqual(c0, 10.0)
        self.assertLessEqual(p, 2 / 35 + 1e-9)

    def test_placebo_on_a_dispersion_world(self):
        # every pair earns the same: no contrast, the true labeling is not special
        ann = {frozenset(p): 12.0 for p in m.all_pairs()}
        c0, allc, p = m.placebo(ann, m.g.FLOORLESS)
        self.assertAlmostEqual(c0, 0.0)
        self.assertEqual(p, 1.0)


    def test_reproduction_gaps(self):
        import json
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"pairs": {"kraken+binance": {"ann_1x_pct": 32.43}, "bitfinex+gate": {"ann_1x_pct": 4.33}}}, f)
        ours = {"kraken+binance": {"ann_1x_pct": 32.435}, "bitfinex+gate": {"ann_1x_pct": 4.5}}
        self.assertEqual(list(m.reproduction_gaps(ours, f.name)), ["bitfinex+gate"])


if __name__ == "__main__":
    unittest.main()
