"""usage: python experiments/pendle_pt_fix_v1/prefreeze/entry_units.py SCRATCH_DIR

Pre-freeze design measurement for R551: the unit power k per market from entry reads only (no exit value)."""
import csv, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
import run_pendle_pt as rp, run_pendle_pt_fix as fix
S = Path(sys.argv[1])   # a scratch folder (outside the repo) for the cache and the csv
g = rp.cached(rp.get_json, S / "raw")
uni = list(csv.DictReader(open(ROOT / "experiments/pendle_pt_v1/universe.csv")))
def one(u):
    st, msg, rows, total = rp.history(u["market"], g)
    e = rp.book_entry(u, rows, unread=st != 200 or len(rows) < max(total, 1))
    r = {"market": u["market"], "asset": u["asset"], "issuer": u["issuer"], "type": u["asset_type"], "entry_how": "",
         "a0": "", "k": "", "log10": "", "how": "no entry", "W": "", "block": ""}
    if e:
        a0 = rp.price_at(u["asset_addr"], e[0], g)
        k, lg, how, w, b = fix.entry_units(u, e[0], a0, g)
        r.update(entry_how=e[3], a0=a0, k=k, log10=lg, how=how, W=w, block=b)
    return r
with ThreadPoolExecutor(3) as ex:
    out = list(ex.map(one, uni))
with open(S / "entry_units2.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n"); w.writeheader(); w.writerows(out)
print("done", len(out), flush=True)
