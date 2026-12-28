import unittest

from scripts import portfolio_board as pb


class PortfolioBoardTests(unittest.TestCase):
    def test_the_page_matches_the_board(self):
        self.assertEqual(pb.PAGE.read_text(encoding="utf-8"), pb.render(pb.rows()))

    def test_every_row_points_to_existing_pages(self):
        for r in pb.rows():
            for path in r["source"].split(";"):
                self.assertTrue((pb.ROOT / path).exists(), f"{r['id']}: {path}")

    def test_an_unknown_state_is_refused(self):
        with self.assertRaises(ValueError):
            pb.render([dict(pb.rows()[0], etat="peut-etre")])


if __name__ == "__main__":
    unittest.main()
