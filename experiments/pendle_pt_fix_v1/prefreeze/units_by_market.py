"""usage: python experiments/pendle_pt_fix_v1/prefreeze/units_by_market.py CACHE_DIR OUT_CSV

Pre-freeze table of R551's unit choice for every market with a book entry, from entry reads and decimals only: the
runner's own entry_reads, decimals_k and choose_k, on a cache of R549's responses plus the entry reads. No exit read
(exchangeRate, previewRedeem or price after expiry) is made or used.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import run_pendle_pt as rp  # noqa: E402
import run_pendle_pt_fix as fix  # noqa: E402

g = rp.cached(rp.get_json, Path(sys.argv[1]))
uni = list(csv.DictReader(open(ROOT / "experiments/pendle_pt_fix_v1/universe.csv")))
out = []
for u in uni:
    st, msg, rows, total = rp.history(u["market"], g)
    e = rp.book_entry(u, rows, unread=st != 200 or len(rows) < max(total, 1))
    if not e:
        continue
    a0 = rp.price_at(u["asset_addr"], e[0], g)
    r = fix.entry_reads(u, e[0], a0, g)
    kd = fix.decimals_k(u, g)
    k, kv, ki, how = fix.choose_k(kd, r["log10"], r["index"])
    out.append({"market": u["market"], "asset": u["asset"], "issuer": u["issuer"], "asset_type": u["asset_type"],
                "entry_how": e[3], "sy_dec": rp.decimals(u["sy"], g), "pt_dec": rp.decimals(u["pt"], g), "kd": kd,
                "index_entry": r["index"], "log10_w_a0": r["log10"], "k_value": kv, "k_index": ki, "k": k,
                "how": how, "why": r["why"]})
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
print(len(out))
