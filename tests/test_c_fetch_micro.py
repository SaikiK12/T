"""Track C downloader: manifest planning, skip/resume, checksum and provenance records, without network."""
import gzip
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import c_fetch_micro as f


def fake_zip(rows):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.csv", "update_id,best_bid_price\n" + "".join(f"{i},1.0\n" for i in range(rows)))
    return b.getvalue()


class Server:
    """Stands in for head(), download() and fetch_text() over an in-memory {url: bytes}."""

    def __init__(self, files, checksums=None):
        self.files, self.checksums, self.downloads = files, checksums or {}, []

    def head(self, url):
        return ("ok", len(self.files[url])) if url in self.files else ("missing", None)

    def get(self, url, dest, size=None, timeout=None):
        self.downloads.append(url)
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        Path(dest).write_bytes(self.files[url])

    def text(self, url):
        return self.checksums[url]


class FetchMicroTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.prov = f.Provenance("t", "test", self.dir / "t.json")

    def tearDown(self):
        self.tmp.cleanup()

    def item(self, url, name, checksum=None):
        it = {"url": url, "dest": str(self.dir / name), "group": "g"}
        if checksum:
            it["checksum_url"] = checksum
        return it

    def test_ok_with_checksum_and_rows(self):
        body = fake_zip(5)
        sha = hashlib.sha256(body).hexdigest()
        s = Server({"u/a.zip": body}, {"u/a.zip.CHECKSUM": f"{sha}  a.zip\n"})
        rec = f.fetch_one(self.item("u/a.zip", "a.zip", "u/a.zip.CHECKSUM"), self.prov,
                          get_head=s.head, get=s.get, get_text=s.text)
        self.assertEqual(rec["status"], "ok")
        self.assertEqual(rec["sha256"], sha)
        self.assertEqual(rec["bytes"], len(body))
        self.assertTrue(rec["checksum_verified"])
        self.assertEqual(rec["rows"], 5)
        doc = json.loads((self.dir / "t.json").read_text())
        self.assertEqual(doc["summary"]["ok"], 1)
        self.assertEqual(doc["summary"]["bytes_ok"], len(body))

    def test_checksum_mismatch_is_failed(self):
        s = Server({"u/a.zip": fake_zip(1)}, {"u/a.zip.CHECKSUM": "00" * 32 + "  a.zip"})
        rec = f.fetch_one(self.item("u/a.zip", "a.zip", "u/a.zip.CHECKSUM"), self.prov,
                          get_head=s.head, get=s.get, get_text=s.text)
        self.assertEqual(rec["status"], "failed")
        self.assertFalse(rec["checksum_verified"])

    def test_missing_is_recorded(self):
        s = Server({})
        rec = f.fetch_one(self.item("u/none.csv.gz", "none.csv.gz"), self.prov, get_head=s.head, get=s.get)
        self.assertEqual(rec["status"], "missing")
        self.assertEqual(s.downloads, [])
        self.assertEqual(json.loads((self.dir / "t.json").read_text())["summary"]["missing"], 1)

    def test_existing_file_with_matching_size_is_skipped(self):
        body = gzip.compress(b"exchange,symbol,timestamp\nx,y,1\nx,y,2\n")
        s = Server({"u/q.csv.gz": body})
        it = self.item("u/q.csv.gz", "q.csv.gz")
        first = f.fetch_one(it, self.prov, get_head=s.head, get=s.get)
        self.assertEqual(first["rows"], 2)
        again = f.fetch_one(it, self.prov, get_head=s.head, get=s.get)
        self.assertEqual(len(s.downloads), 1)
        self.assertEqual(again["sha256"], first["sha256"])

    def test_download_error_is_failed_after_retries(self):
        s = Server({"u/a.zip": b"x"})

        def boom(*a, **k):
            raise IOError("reset")
        orig = f.time.sleep
        f.time.sleep = lambda s: None
        try:
            rec = f.fetch_one(self.item("u/a.zip", "a.zip"), self.prov, retries=2, get_head=s.head, get=boom)
        finally:
            f.time.sleep = orig
        self.assertEqual(rec["status"], "failed")
        self.assertIn("reset", rec["error"])

    def test_corrupt_archive_is_failed(self):
        s = Server({"u/a.zip": b"not a zip"})
        rec = f.fetch_one(self.item("u/a.zip", "a.zip"), self.prov, get_head=s.head, get=s.get)
        self.assertEqual(rec["status"], "failed")
        self.assertIn("corrupt", rec["error"])

    def test_local_download_resumes_part_file(self):
        src = self.dir / "src.bin"
        src.write_bytes(b"abcdef")
        dest = self.dir / "out.bin"
        f.download(src.as_uri(), dest, size=6)
        self.assertEqual(dest.read_bytes(), b"abcdef")
        with self.assertRaises(IOError):
            f.download(src.as_uri(), self.dir / "bad.bin", size=7)

    def test_plans_follow_sample(self):
        sample = {"binance_um_symbols": ["SOLUSDT", "DOGEUSDT"], "d1_discovery_days": ["2023-07-13"],
                  "d1_validation_days": ["2024-01-01", "2024-01-12"],
                  "tardis_fom": {"holdout_binance_days": ["2025-07-01"], "leadlag_discovery_days": ["2023-06-01"],
                                 "leadlag_validation_days": [], "leadlag_holdout_days": ["2025-07-01"],
                                 "leadlag_coins": ["SOL"],
                                 "leadlag_venues": {"binance-futures": "{C}USDT", "okex-swap": "{C}-USDT-SWAP"},
                                 "queue_calibration": {"symbols": ["SOLUSDT"], "days": ["2024-02-01"],
                                                       "types": ["incremental_book_L2"]}}}
        d1 = f.plan_d1(sample)
        self.assertEqual(len(d1["items"]), 2 * 3 * 2)
        self.assertTrue(all(i["checksum_url"] == i["url"] + ".CHECKSUM" for i in d1["items"]))
        d2 = f.plan_d2(sample)
        urls = [i["url"] for i in d2["items"]]
        self.assertEqual(len(urls), len(set(urls)))      # holdout binance SOL quotes are not listed twice
        self.assertIn("https://datasets.tardis.dev/v1/okex-swap/quotes/2023/06/01/SOL-USDT-SWAP.csv.gz", urls)
        self.assertIn("https://datasets.tardis.dev/v1/binance-futures/incremental_book_L2/2024/02/01/SOLUSDT.csv.gz",
                      urls)

    def test_server_md5_is_verified(self):
        body = gzip.compress(b"a,b\n1,2\n")
        good = hashlib.md5(body).hexdigest()
        s = Server({"u/g.csv.gz": body, "u/b.csv.gz": body})
        heads = {"u/g.csv.gz": good, "u/b.csv.gz": "0" * 32}
        hd = lambda u: ("ok", len(body), heads[u])
        ok = f.fetch_one(self.item("u/g.csv.gz", "g.csv.gz"), self.prov, get_head=hd, get=s.get)
        bad = f.fetch_one(self.item("u/b.csv.gz", "b.csv.gz"), self.prov, get_head=hd, get=s.get)
        self.assertEqual((ok["status"], ok["checksum_verified"], ok["md5"]), ("ok", True, good))
        self.assertEqual((bad["status"], bad["checksum_verified"]), ("failed", False))

    def test_rate_limit_wait_reads_headers(self):
        class E:
            headers = {"x-ratelimit-reset-after": "46"}
        self.assertEqual(f.rate_wait(E(), 0), 47)
        self.assertEqual(f.rate_wait(object(), 1), 60)

    def test_skipped_items_are_explicit(self):
        m = {"dataset": "t", "items": [{"url": "u/x", "dest": str(self.dir / "x"), "group": "g", "size": 9,
                                        "skip": "budget"}]}
        mp = self.dir / "m.json"
        mp.write_text(json.dumps(m))
        f.run_fetch(mp, workers=1, prov_path=self.dir / "t.json")
        doc = json.loads((self.dir / "t.json").read_text())
        self.assertEqual(doc["summary"]["skipped_budget"], 1)

    def d3(self):
        sample = {"d1_discovery_days": [f"2023-0{i}-01" for i in range(9, 0, -1)] + ["2023-12-31"],
                  "d1_validation_days": [f"2024-0{i}-01" for i in range(1, 9)]}
        return f.sample_d3(sample)

    def test_d3_sample_rule(self):
        s = self.d3()
        self.assertEqual(s["discovery_days"], [f"2023-0{i}-01" for i in range(1, 7)])
        self.assertEqual(s["validation_days"], [f"2024-0{i}-01" for i in range(1, 7)])
        self.assertEqual(len(s["holdout_days"]), 8)
        m = f.plan_d3(s)
        self.assertEqual(len(m["items"]), 20 * 3 * 3)
        okx = [i["url"] for i in m["items"] if i["group"].startswith("okx")][0]
        self.assertIn("/daily/20230101/SOL-USDT-SWAP-trades-2023-01-01.zip", okx)

    def test_d3_trim_order_and_ob200_fallback(self):
        m = f.plan_d3(self.d3())
        for i in m["items"]:
            i["head"], i["size"] = "ok", int(0.01e9)
        self.assertEqual(f.trim_d3(m), [])                     # 180 x 0.01 GB = 1.8 GB: under budget
        m = f.plan_d3(self.d3())
        for i in m["items"]:                                   # 14.4 GB -> 9.6 without LINK -> 8.64 at 6 holdout days
            i["head"], i["size"] = "ok", int(0.08e9)
        self.assertEqual(f.trim_d3(m), ["drop LINKUSDT", "holdout to 6 days"])
        kept = [i for i in m["items"] if not i.get("skip")]
        self.assertFalse(any(i["sym"] == "LINKUSDT" for i in kept))
        self.assertEqual(len({i["day"] for i in kept if i["split"] == "holdout"}), 6)
        m = f.plan_d3(self.d3())
        ob = [i for i in m["items"] if i["group"].startswith("bybit_ob500")][0]
        ob["head"] = "missing"
        f.ob200_fallback(m, get_head=lambda u: ("ok", 5))
        self.assertTrue(ob["url"].endswith("_ob200.data.zip") and ob["dest"].endswith("_ob200.data.zip"))
        self.assertEqual((ob["head"], ob["size"]), ("ok", 5))


if __name__ == "__main__":
    unittest.main()
