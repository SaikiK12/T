"""R551 pendle_pt_fix_v1: R549's frozen rule (scripts/run_pendle_pt.py, PREREG sha 09bbd60d) with one change, the units.

The change (R549's FINDINGS, then the contract code; experiments/pendle_pt_fix_v1/PREREG.md):
- Pendle's YT pays `SYUtils.assetToSy(index, amountPY) = amountPY * 1e18 / index` in raw units (PendleYieldToken.sol
  and SYUtils.sol, verified source of YT 0xce63..0dc4 on Blockscout). R549 valued one PT as
  W = ratio / (index / 1e18) x yield-token price, which assumes the index is "asset per SY" in whole tokens.
- That holds only when the PT's decimals and the SY's exchangeRate convention agree. Midas, YieldFi, Flux and the
  Concrete sUSDe SYs return the index in base units (W is 10^12, 10^2 or 10^9 times the value); xSolvBTC and RLP
  return it normalised while their PT declares 8 and 6 decimals. Neither the decimals nor assetInfo say which.
- So the unit is measured, at the entry, from the same formula: k = round(log10(W_entry / a0)), with W_entry read
  at the entry block exactly as R549 reads the exit, and a0 R549's asset price at the entry. Every exit value that
  goes through W is divided by 10^k. The unitless reading (A x exchangeRate / I) is unchanged.
- A market with no entry is outside the book; only the universe's context statistics read its value, with the
  decimals rule below.
- No W at the entry (a read missing, previewRedeem reverting, no price at entry): k falls back to the decimals rule,
  k = SY decimals - PT decimals, which every measured market of this universe followed (148 of 148 before the
  freeze, 27 of them non-zero). With neither, the unit is unknown: reading 1 takes the bound (0, "units unread")
  and reading 2 the unitless value, or par when nothing was read.

Everything else is R549's code, called as it is: the universe, the entry, the readings, the null, the decision.
The run re-reads R549's cached responses (results/raw.tar.gz of pendle_pt_v1) and the entry reads made before the
freeze (prefreeze/entry_cache.tar.gz), both hashed in the PREREG, and asks the network only for what they lack.

usage (from the repo root): python scripts/run_pendle_pt_fix.py run | resume
"""
import json
import math
import sys
import tarfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_pendle_pt as rp  # noqa: E402

LANE = ROOT / "experiments" / "pendle_pt_fix_v1"
R549_RAW = ROOT / "experiments" / "pendle_pt_v1" / "results" / "raw.tar.gz"
ENTRY_CACHE = LANE / "prefreeze" / "entry_cache.tar.gz"   # the entry reads made before the freeze, disclosed there
AMBIGUOUS = 0.3   # |log10(W_entry / a0) - k| above this is reported (a factor of 2 from a power of ten)
UCOLS = ["units_k", "units_kdec", "units_log10", "units_how", "w_entry", "entry_block"]
LLAMA_BLOCK = "https://coins.llama.fi/block/ethereum/{ts}"


def block_at(ts, get=rp.get_json):
    """The last block at or before unix time `ts`, from DefiLlama (R549 used Blockscout, which rate-limits at 429;
    the two gave the same block on the three times checked on 2026-12-09)."""
    status, body = get(LLAMA_BLOCK.format(ts=int(ts)))
    try:
        return int(body["height"]) if status == 200 and int(body["timestamp"]) <= int(ts) else None
    except (KeyError, TypeError, ValueError):
        return None


def strict(get):
    """A get that stops the run on a failed request (not 200 after the retries), so `resume` asks again later.

    The entry reads are new to R551. Without this, a rate limit (Blockscout answers 429 under load) would read as
    "units unread" and take the bound: a transient error must not become a loss. A revert is a 200 and passes.
    """
    def g(url, data=None, **kw):
        status, body = get(url, data=data, **kw)
        if status != 200:
            raise SystemExit(f"request failed ({status}) on {url[:70]}: run `resume` later")
        return status, body
    return g


def entry_units(u, t, a0, get=rp.get_json):
    """(k, log10, how, W_entry, block): the power of ten between R549's exit formula and the asset's price, at entry."""
    sy, yt, tok = u["sy"], u["yt"], u["yield_token"]
    if not (sy and yt and tok):
        return None, None, "units unread (no SY, YT or yield token)", None, None
    if not a0:
        return None, None, "units unread (no asset price at entry)", None, None
    b = block_at(t, get)
    if b is None:
        return None, None, "units unread (no entry block)", None, None
    er, st = rp.exchange_rate_at(sy, b, get), rp.py_index_stored_at(yt, b, get)
    idx = max(er, st) if er is not None and st is not None else None
    sy_dec, tok_dec = rp.decimals(sy, get), rp.decimals(tok, get)
    ratio = rp.redeem_ratio(sy, tok, b, sy_dec, tok_dec, get) if sy_dec is not None and tok_dec is not None else None
    p = rp.price_at(tok, t, get)
    if not idx:
        return None, None, "units unread (no index at entry)", None, b
    if ratio is None:
        return None, None, "units unread (previewRedeem reverts at entry)", None, b
    if not p:
        return None, None, "units unread (no yield-token price at entry)", None, b
    w = ratio * p / idx
    if w <= 0:
        return None, None, "units unread (zero value at entry)", w, b
    lg = math.log10(w / a0)
    k = round(lg)
    return k, lg, "ambiguous" if abs(lg - k) > AMBIGUOUS else "measured", w, b


def decimals_k(u, get=rp.get_json):
    """SY decimals - PT decimals (the PT's decimals are the SY's assetInfo decimals), or None if either is unread."""
    sy_dec = rp.decimals(u["sy"], get) if u.get("sy") else None
    pt_dec = rp.decimals(u["pt"], get) if u.get("pt") else None
    return sy_dec - pt_dec if sy_dec is not None and pt_dec is not None else None


def market_record(u, get):
    """R549's market_record with the exit value in the asset's units (the one change)."""
    status, msg, rows, total = rp.history(u["market"], get)
    entry = rp.book_entry(u, rows, unread=status != 200 or len(rows) < max(total, 1))
    rec = {k: u.get(k, "") for k in ("market", "issuer", "asset", "known_failure", "listed", "flagged", "asset_type",
                                     "expiry_utc", "expiry_ts")}
    rec.update(hist_status=status, hist_rows=len(rows), hist_total=total, entry_how="", entry_ts="", implied="",
               tvl="", a0="")
    rec.update({c: "" for c in UCOLS})
    if entry:
        rec.update(entry_ts=entry[0], implied=entry[1], tvl=entry[2] if entry[2] is not None else "",
                   entry_how=entry[3], a0=rp.price_at(u["asset_addr"], entry[0], get))
    rec.update(rp.exit_value(u, get))
    sg = strict(get)
    kd = decimals_k(u, sg)
    if entry:
        k, lg, how, w, b = entry_units(u, entry[0], rec["a0"], sg)
        if k is None and kd is not None:
            k, how = kd, "decimals" + how[len("units unread"):]
    else:   # outside the book: only the universe's context statistics read it, so the decimals rule alone
        k, lg, w, b = kd, None, None, None
        how = "no entry; decimals" if kd is not None else "no entry; units unread"
    rec.update(units_k="" if k is None else k, units_kdec="" if kd is None else kd,
               units_log10="" if lg is None else lg, units_how=how,
               w_entry="" if w is None else w, entry_block="" if b is None else b)
    if str(rec["exit_status"]).startswith("ok"):          # the value went through W: rescale it
        if k is None:
            rec["v1"] = 0.0                                  # the bound: a unit unknown is a value unknown
            er, idx = rec["exchange_rate"], rec["index"]
            rec["v2"] = ((rec["a_exit"] if rec["a_exit"] is not None else 1.0) * er / idx
                         if er not in ("", None) and idx else None)
            rec["exit_status"] = "units unread"
        else:
            rec["v1"] = rec["v2"] = rec["v1"] / 10.0 ** k
    rec["p_yield_7d"] = ""
    a0 = rec["a0"] if rec["a0"] not in ("", None) else 1.0
    if entry and str(rec["exit_status"]).startswith("ok") and rec["v1"] / a0 < rp.LOSS_EVENT:   # a hit: stale mark?
        rec["p_yield_7d"] = rp.price_at(u["yield_token"], int(rec["exit_ts"]) + 7 * 86400, get)
    return rec


def units_summary(recs):
    """Counts of the unit powers and how each was set, over the markets with an entry, and over the book."""
    with_entry = [r for r in recs if r["entry_ts"] not in ("", None)]
    book = [r for r in with_entry if rp.in_book(r)]
    return {"units_k_counts": dict(Counter(str(r["units_k"]) for r in with_entry)),
            "units_how_counts": dict(Counter(r["units_how"] for r in with_entry)),
            "units_k_counts_book": dict(Counter(str(r["units_k"]) for r in book)),
            "units_how_counts_book": dict(Counter(r["units_how"] for r in book)),
            "n_measured_differs_from_decimals_book": sum(
                1 for r in book if r["units_log10"] not in ("", None) and r["units_kdec"] not in ("", None)
                and r["units_k"] != r["units_kdec"]),
            "n_units_rescaled_book": sum(1 for r in book if r["units_k"] not in ("", None, 0)
                                         and str(r["exit_status"]).startswith("ok")),
            # an exit value 10^6 times too small or ten times too large is a unit, not a default: listed by name
            "units_suspect_book": [(r["market"], r["asset"], r["issuer"], r["units_how"], r["units_k"],
                                    r["v1"] / (r["a0"] if r["a0"] not in ("", None) else 1.0))
                                   for r in book if str(r["exit_status"]).startswith("ok")
                                   and not 1e-6 <= r["v1"] / (r["a0"] if r["a0"] not in ("", None) else 1.0) <= 10.0]}


def run(lane=LANE, resume=False, get=rp.get_json):
    prereg = lane / "PREREG.md"
    if not prereg.exists():
        raise SystemExit("R551 is not frozen: experiments/pendle_pt_fix_v1/PREREG.md does not exist")
    from lab.prereg import verify
    verify(prereg)
    rp.check_hashes(prereg)
    res = lane / "results"
    if resume:
        if not (res / ".read_started").exists() or (res / "summary.json").exists():
            raise SystemExit("resume continues a started run that has no summary yet")
    else:
        rp.start_read(res)
        for cache in (R549_RAW, lane / "prefreeze" / ENTRY_CACHE.name):   # re-read, never re-asked
            if cache.exists():
                with tarfile.open(cache) as t:
                    t.extractall(res, filter="data")
    recs = []
    orig = rp.market_record

    def keep(u, g):
        r = market_record(u, g)
        recs.append(r)
        return r
    rp.market_record = keep
    rp.MCOLS = rp.MCOLS + [c for c in UCOLS if c not in rp.MCOLS]
    try:
        out = rp.compute(lane, rp.cached(get, res / "raw"))
    finally:
        rp.market_record = orig
    out.update(units_summary(recs))
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out[k] for k in ("units_how_counts_book", "n_units_rescaled_book")}, default=str))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["run"]:
        run()
    elif a == ["resume"]:
        run(resume=True)
    else:
        print(__doc__)
