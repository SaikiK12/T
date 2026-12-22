"""Counts-only audit for R651 before the freeze: days per set and days with every needed price present. No return."""
import sys
from datetime import timedelta
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3]))  # repo root
from scripts import run_b_etffix as r  # noqa: E402

NEED = {"fix_long": [(0, 15, 0), (0, 16, 0)],
        "fix_chase": [(-1, 16, 0), (0, 14, 59), (0, 15, 0), (0, 16, 0)],
        "post_rev": [(0, 15, 0), (0, 15, 59), (0, 16, 0), (0, 17, 0)]}
want = r.provenance_hashes()
for coin in r.COINS:
    sets = r.day_sets("dev", coin)
    for market in ("um", "spot"):
        P = r.load_prices("dev", market, f"{coin}USDT", want)
        for name, days in sets.items():
            ok = {c: sum(all(r.price(P, r.ny_ms(d + timedelta(o), h, m)) is not None for o, h, m in NEED[c])
                         for d in days) for c in r.CELLS}
            print(coin, market, name, len(days), days[0] if days else None, days[-1] if days else None, ok, flush=True)
