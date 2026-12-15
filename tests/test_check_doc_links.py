import tempfile
import unittest
from pathlib import Path

from scripts import check_doc_links as cl


class DocLinkTests(unittest.TestCase):
    def test_a_missing_relative_target_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "sub").mkdir()
            (root / "b.md").write_text("# b\n")
            (root / "sub" / "a.md").write_text("[ok](../b.md) [gone](c.md) [web](https://x.y) [anchor](#h) `[code](z.md)`\n")
            self.assertEqual(cl.broken(root, ["sub/a.md", "b.md"]), [("sub/a.md", "c.md")])

    def test_a_link_to_a_moved_page_is_redirected_not_broken(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs/archive").mkdir(parents=True)
            (root / "docs/archive/OLD.md").write_text("# old\n")
            (root / "docs/archive/README.md").write_text("## Moved paths\n| `docs/OLD.md` | `docs/archive/OLD.md` |\n"
                                                   "## Frozen files\n| `x/PREREG.md` | `docs/GONE.md` |\n")
            (root / "x").mkdir()
            (root / "x/PREREG.md").write_text("[a](../docs/OLD.md) [b](../docs/GONE.md)\n")
            redirected = []
            self.assertEqual(cl.broken(root, ["x/PREREG.md"], redirected), [("x/PREREG.md", "../docs/GONE.md")])
            self.assertEqual(redirected, [("x/PREREG.md", "../docs/OLD.md")])

    def test_the_repository_has_no_more_broken_links_than_its_three_historical_ones(self):
        # 3 links inside a dated room report (docs/reviews/room_20261208/audit_docs.md) point to files that never
        # existed or had already moved when it was written; a move that breaks a link raises the count.
        self.assertLessEqual(len(cl.broken()), 3, cl.broken())


if __name__ == "__main__":
    unittest.main()
