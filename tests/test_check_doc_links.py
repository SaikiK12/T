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

    def test_the_repository_has_no_more_broken_links_than_its_three_historical_ones(self):
        # 3 links inside a dated room report (docs/reviews/room_20261208/audit_docs.md) point to files that never
        # existed or had already moved when it was written; a move that breaks a link raises the count.
        self.assertLessEqual(len(cl.broken()), 3, cl.broken())


if __name__ == "__main__":
    unittest.main()
