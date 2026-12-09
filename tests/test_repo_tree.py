import unittest

from scripts import repo_tree as rt


class RepoTreeTests(unittest.TestCase):
    def test_every_entry_is_described(self):
        undescribed = [p for p, _, _ in rt.entries(rt.tracked()) if p not in rt.WHAT]
        self.assertEqual(undescribed, [], "describe these in scripts/repo_tree.py WHAT, then run it")

    def test_the_readme_tree_lists_every_entry(self):
        text = (rt.ROOT / "README.md").read_text(encoding="utf-8")
        block = text.split(rt.START, 1)[1].split(rt.END, 1)[0]
        missing = [p for p, d, _ in rt.entries(rt.tracked())
                   if (p.split("/")[-1] + ("/" if d else "")) not in block]
        self.assertEqual(missing, [], "run python scripts/repo_tree.py")

    def test_render_marks_an_unknown_folder(self):
        out = rt.render(["newfolder/a.py", "README.md"])
        self.assertIn("newfolder/", out)
        self.assertIn("(undescribed)", out)


if __name__ == "__main__":
    unittest.main()
