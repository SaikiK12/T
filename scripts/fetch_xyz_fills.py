"""Every fill of trade.xyz's 76 share contracts on closed days, with both sides, read from afar in the free copy that Hydromancer publishes (Hugging Face, CC BY 4.0).
Accounts are kept as a number made from a hash, never as an address. Only days already read by the lab (SPENT) are opened: a later day needs a frozen page.

usage: python scripts/fetch_xyz_fills.py PART PARTS     into data/xyz_fills/DAY.parquet (git-ignored)"""
import hashlib
import io
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
BASE = "https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir/resolve/main/"
DATA, SPENT = ROOT / "data/xyz_fills", ("2025-12-05", "2026-11-09")              # first Friday, last day
WANT = "coin price size side timestamp direction fee address crossed is_liquidation trade_id".split()


def request(url, headers=None, tries=7):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client", **(headers or {})}), timeout=90)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass
        time.sleep(3 * 2 ** k)
    raise OSError(url)


class Far(io.RawIOBase):
    """A file read by pieces where it stands."""

    def __init__(self, path):
        r = request(BASE + path, {"Range": "bytes=0-0"})
        self.url, self.size, self.at = r.geturl(), int(r.headers["Content-Range"].split("/")[1]), 0
        r.read()

    def seekable(self):
        return True

    def readable(self):
        return True

    def seek(self, offset, whence=0):
        self.at = [0, self.at, self.size][whence] + offset
        return self.at

    def tell(self):
        return self.at

    def read(self, n=-1):
        n = self.size - self.at if n is None or n < 0 else min(n, self.size - self.at)
        if n <= 0:
            return b""
        for k in range(5):
            try:
                d = request(self.url, {"Range": f"bytes={self.at}-{self.at + n - 1}"}).read()
                if len(d) == n:
                    self.at += n
                    return d
            except (OSError, ValueError):
                pass
            time.sleep(2 * 2 ** k)
        raise OSError("a piece was cut")

    def readinto(self, b):
        d = self.read(len(b))
        b[:len(d)] = d
        return len(d)


def number(address):
    return int.from_bytes(hashlib.sha256(address.encode()).digest()[:7], "big")


def day(d, names):
    q, out = pq.ParquetFile(Far(f"fills_perp/xyz/fills_perp_xyz_{d}.parquet")), []
    for g in range(q.metadata.num_row_groups):
        t = q.read_row_group(g, columns=WANT)
        t = t.filter(pc.is_in(t["coin"], value_set=pc.cast(pc.unique(t["coin"]), "string").filter(pc.is_in(pc.unique(t["coin"]), value_set=names))))
        who = pc.dictionary_encode(t["address"].combine_chunks())
        ids = np.array([number(a) for a in who.dictionary.to_pylist()], dtype="int64")
        out.append(pd.DataFrame({"t": t["timestamp"].cast(pa.timestamp("ms", tz="UTC")).cast("int64").to_numpy(), "coin": t["coin"].to_pandas().str[4:].astype("category"), "price": t["price"].cast("float64").to_numpy(), "size": t["size"].cast("float64").to_numpy(),
                                 "buy": pc.equal(t["side"], "buy").to_numpy(), "taker": t["crossed"].to_numpy(), "forced": t["is_liquidation"].to_numpy(), "who": ids[who.indices.to_numpy()],
                                 "trade": t["trade_id"].cast("int64").to_numpy(), "fee": t["fee"].cast("float64").to_numpy(), "how": t["direction"].to_pandas().astype("category")}))
    x = pd.concat([o.astype({"coin": str, "how": str}) for o in out]).astype({"coin": "category", "how": "category"})
    return x.sort_values("t", kind="stable")


def days():
    import run_resting_fwd as fwd
    out = []
    for start, bars in fwd.closures(SPENT[0], "2026-11-06"):
        out += [f"{start + pd.Timedelta(days=k):%Y-%m-%d}" for k in range(bars // 6 + 1)]     # the last one: the morning of the reopening, cut at 14:00 UTC
    assert max(out) <= SPENT[1]
    return out


if __name__ == "__main__":
    part, parts = int(sys.argv[1]), int(sys.argv[2])
    names = pa.array(["xyz:" + c for c in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin])
    DATA.mkdir(parents=True, exist_ok=True)
    open_again = {d for d in days() if f"{pd.Timestamp(d) + pd.Timedelta(days=-1):%Y-%m-%d}" in days() and f"{pd.Timestamp(d) + pd.Timedelta(days=1):%Y-%m-%d}" not in days()}
    for i, d in enumerate(days()):
        f = DATA / f"{d}.parquet"
        if i % parts == part and not f.exists():
            t0 = time.time()
            x = day(d, names)
            if d in open_again:
                x = x[x.t < pd.Timestamp(d).value // 10 ** 6 + 14 * 3600 * 1000]
            x.to_parquet(f.with_suffix(".part"), compression="zstd", index=False)
            f.with_suffix(".part").rename(f)
            print(d, len(x), f"{f.stat().st_size / 1e6:.0f} MB {time.time() - t0:.0f} s", flush=True)
