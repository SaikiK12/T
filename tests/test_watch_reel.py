import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import watch_reel  # noqa: E402


class ReelId(unittest.TestCase):
    def test_instagram_reel_with_tracking_query(self):
        url = "https://www.instagram.com/reel/DgsK7acNyrf/?lqvp=em12aW5tdDJlZWEz"
        self.assertEqual(watch_reel.reel_id(url), "DgsK7acNyrf")

    def test_instagram_post_and_dash_in_id(self):
        self.assertEqual(watch_reel.reel_id("https://www.instagram.com/p/Df-njzUqrZn/"), "Df-njzUqrZn")

    def test_tiktok_and_shorts(self):
        self.assertEqual(watch_reel.reel_id("https://www.tiktok.com/@a.b/video/7301234567890"), "7301234567890")
        self.assertEqual(watch_reel.reel_id("https://youtube.com/shorts/abc_DEF-1"), "abc_DEF-1")

    def test_other_url_is_a_safe_slug(self):
        rid = watch_reel.reel_id("https://example.com/a b/../c?x=1")
        self.assertNotIn("/", rid)
        self.assertNotIn("..", rid.replace("_", ""))


class OutsideRepo(unittest.TestCase):
    def test_repo_and_subfolders_are_refused(self):
        self.assertFalse(watch_reel.outside_repo(watch_reel.REPO))
        self.assertFalse(watch_reel.outside_repo(watch_reel.REPO / "data" / "reels"))

    def test_scratch_is_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(watch_reel.outside_repo(d))

    def test_main_refuses_out_in_repo(self):
        with self.assertRaises(SystemExit):
            watch_reel.main(["https://www.instagram.com/reel/X/", "--out", str(watch_reel.REPO / "tmp_reels")])


if __name__ == "__main__":
    unittest.main()
