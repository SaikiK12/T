"""Pre-freeze basket for a_orderly_clamp_fwd (ORDERLYFWD, 2026-12-22): the radar's history selection, on live specs.

Ran once before the freeze, 2026-12-22T18:17Z, from the worktree root (`python experiments/a_orderly_clamp_fwd/build_basket.py`).
It never overwrites basket.csv, which the PREREG freezes."""
import csv, json, sys
from datetime import datetime, timezone
sys.path.insert(0, "scripts")
import radar
http = radar.Http(radar.ROOT / ".cache" / "radar" / "2026-12-22")
rows = radar.load_denylist()
(cl, dl, _), (ce, de, _) = radar.orderly_contracts(http), radar.extended_contracts(http)
cp, dp, _ = radar.pacifica_contracts(http)
ko = {m["key"]: s for s, m in cl.items()}
ke = {m["key"]: s for s, m in ce.items()}
kp = {m["key"]: s for s, m in cp.items()}
hist = json.loads((radar.ROOT / "experiments" / "a_orderly_clamp_fwd" / "in_sample" / "history_orderly_extended_repro_20261222.json").read_text())
out, why = [], {}
for k in sorted(set(ko) & set(ke)):
    o, e = ko[k], ke[k]
    mech = radar.mechanism(radar.interest_of("orderly", dl[o]), radar.interest_of("extended", de[e]),
                           radar.band_of("orderly", dl[o]), radar.band_of("extended", de[e]))
    if not mech.startswith("clamp gap"):
        continue
    if de[e]["source"] != "orderbook":
        why[k] = "extended " + de[e]["source"]
        continue
    try:
        radar.guard_contract("orderly", cl[o], k, "2026-12-22", "2027-06-21", "gap", rows)
        radar.guard_contract("extended", ce[e], k, "2026-12-22", "2027-06-21", "gap", rows)
    except radar.Reserved as x:
        why[k] = str(x)
        continue
    out.append({"key": k, "orderly": o, "extended": e, "pacifica": kp.get(k, ""),
                "orderly_cap_ir": dl[o]["cap_ir"], "orderly_interest": dl[o]["interest"],
                "orderly_funding_period_h": dl[o]["interval_h"], "extended_source": de[e]["source"],
                "extended_cap_h": de[e]["cap_h"],
                "in_sample_gap_bp_day": hist["per_coin_mean_bp_day"].get(k, "")})
print("basket", len(out), [r["key"] for r in out])
print("history coins", sorted(hist["per_coin_mean_bp_day"]) == sorted(r["key"] for r in out))
print("excluded clamp-gap coins", json.dumps(why)[:1500])
print("pacifica-listed", sum(1 for r in out if r["pacifica"]))
p = radar.ROOT / "experiments" / "a_orderly_clamp_fwd" / "basket.csv"
if p.exists():
    raise SystemExit(f"{p} exists and is frozen: not overwritten")
with open(p, "w", newline="") as f:
    w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
print("specs read", datetime.now(timezone.utc).isoformat(timespec="seconds"), "calls", dict(http.calls))
