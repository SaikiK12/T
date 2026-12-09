"""Conservation check per market: the SY the YT holds must back every PT. Raw units throughout (SYUtils.assetToSy)."""
import csv, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3] / "scripts"))
import run_pendle_pt as rp
acc = {r["market"]: r for r in csv.DictReader(open(str(__import__("pathlib").Path(__file__).resolve().parents[3]) + "/data/pendle_census/accounting_20261209.csv"))}
u = {r["market"]: r for r in csv.DictReader(open(str(__import__("pathlib").Path(__file__).resolve().parents[3]) + "/experiments/pendle_pt_v1/universe.csv"))}
SEL_TS, SEL_BAL = "0x18160ddd", "0x70a08231"
def bal(tok, who): return rp.uint(rp.eth_call(tok, SEL_BAL + who[2:].lower().rjust(64, "0"), "latest"))
def ts(tok): return rp.uint(rp.eth_call(tok, SEL_TS, "latest"))
def prev(sy, tok, units):
    return rp.uint(rp.eth_call(sy, rp.SEL_PREVIEW_REDEEM + tok[2:].lower().rjust(64, "0") + f"{units:064x}", "latest"))
picks = {}
for m, r in u.items():
    k = (rp.decimals(r["sy"]), rp.decimals(r["pt"]))
    picks.setdefault(k, []).append(m)
todo = [m for k, ms in picks.items() for m in ms[:2]] + ["0x02972d8f8d0e9b82138f3cfddd3fb64dc548692f",
                                                         "0x3f94391a19c55c8a4f7e47d62bb978000d9cf6ec"]
for m in todo:
    a = acc[m]; sy, pt, yt, tok = a["sy"], a["pt"], a["yt"], a["yield_token"]
    syd, ptd, tokd = rp.decimals(sy), rp.decimals(pt), rp.decimals(tok) if tok else None
    er = rp.uint(rp.eth_call(sy, "0x3ba0b9a9", "latest")); st = rp.uint(rp.eth_call(yt, "0xd2a3584e", "latest"))
    idx = max(er or 0, st or 0)
    supply, held = ts(pt), bal(sy, yt)
    need = supply * 10**18 // idx if idx else None          # SY units owed to all PT (assetToSy)
    one_pt_sy = 10**ptd * 10**18 // idx if idx else None     # SY units one PT redeems to
    tok_units = prev(sy, tok, one_pt_sy) if (tok and one_pt_sy) else None
    print(f"{a['yield_symbol']:>10} sy/pt/tok dec {syd}/{ptd}/{tokd} idx_raw {idx:.4g} PTsupply {supply/10**ptd:.4g} "
          f"SYheld/SYowed {held/need if need else None:.4g} | 1 PT -> {one_pt_sy/10**syd if one_pt_sy else None:.4g} SY -> "
          f"{tok_units/10**tokd if tok_units is not None and tokd is not None else None} {a['yield_symbol']}")
