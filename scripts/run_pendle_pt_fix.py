"""R551 pendle_pt_fix_v1: R549's frozen rule (scripts/run_pendle_pt.py, PREREG sha 09bbd60d) with one change, the units.

The change (R549's FINDINGS, the contract code, and the critic of draft 3; experiments/pendle_pt_fix_v1/PREREG.md):
- Pendle's YT pays `SYUtils.assetToSy(index, amountPY) = amountPY * 1e18 / index` in raw units (PendleYieldToken.sol
  and SYUtils.sol, verified source of YT 0xce63..0dc4 on Blockscout). R549 valued one PT as
  W = ratio / (index / 1e18) x yield-token price, against A0, the asset's price at entry.
- Whether W and A0 are in the same unit depends on the SY's convention. A standard SY (index in asset base units per
  SY base unit) makes W 10^(SY decimals - PT decimals) too large; an SY that normalises its index to 1e18 makes W and
  A0 agree (the unit cancels in E = W / A0). No decimals field says which convention a contract follows.
- So k, the power of ten W is divided by, is one of two candidates, {0, kd} with kd = SY decimals - PT decimals (the
  PT's decimals are the SY's assetInfo decimals). With kd = 0 both conventions give 0. Otherwise the candidate is
  chosen by:
  - the value: the candidate nearest to log10(W_entry / A0), W read at the entry block exactly as R549 reads the exit;
  - the index: the candidate that puts the entry index I x 10^k nearest to 1 in log (an exchange rate of a dollar
    wrapper is O(1); the candidates are at least 10^2 apart).
  Both agree: that k. They disagree: "ambiguous", the bound. One only: that one. Neither: "units unread", the bound.
  The bound is reading 1 = 0 and reading 2 = the unitless accounting value A_exit x exchangeRate / I (or par).
- A market with no entry is outside the book; the universe context statistics read it with the exit index in place of
  the entry's.
- The verdict is withheld (the frozen rule's verdict is kept beside it) when:
  - a book exit that went through W reads E above 10, or below 1e-6 without the entry reads confirming its unit (a
    wrong k with a gap of 7 or more moves E by 10^7 or more, out of that window; a dead token whose unit was
    confirmed at entry is a real loss, counted);
  - with the k of every book exit through W whose gap is 1 to 6 flipped to the other candidate (a wrong k there
    stays inside the window), the verdict differs;
  - the book (markets and entry times) or the exit statuses as R549's code gives them differ from R549's markets.csv.
- Every request that reaches the network is listed in results/new_reads.csv. A failed entry read (not 200 after the
  retries) stops the run for `resume`: a transient error must not become a loss. A revert answers 200 (checked
  2026-12-09 on eth.drpc.org) and passes.

Everything else is R549's code, called as it is: the universe, the entry, the readings, the null, the decision.
The run re-reads R549's cached responses (results/raw.tar.gz of pendle_pt_v1) and the entry reads made before the
freeze (prefreeze/entry_cache.tar.gz), both hashed in the PREREG, and asks the network only for what they lack.

usage (from the repo root): python scripts/run_pendle_pt_fix.py run | resume
"""
import csv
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
R549_MARKETS = ROOT / "experiments" / "pendle_pt_v1" / "results" / "markets.csv"
E_SANE = (1e-6, 10.0)   # a book exit through W outside this is a unit, not a default: the verdict is withheld
MAX_LAG = 60            # seconds between a timestamp and the DefiLlama block before it
UCOLS = ["units_k", "units_kdec", "units_k_value", "units_k_index", "units_log10", "units_index_entry", "units_how",
         "w_entry", "entry_block", "exit_status_r549", "w_exit"]
SMALL_GAP = 6           # |kd| up to this: a wrong k moves E by 10^6 or less, inside E_SANE, so a flip is re-decided
LLAMA_BLOCK = "https://coins.llama.fi/block/ethereum/{ts}"


def block_at(ts, get=rp.get_json):
    """The last block at or before unix time `ts`, from DefiLlama (R549 used Blockscout, which rate-limits at 429;
    the two gave the same block on the three times checked on 2026-12-09)."""
    status, body = get(LLAMA_BLOCK.format(ts=int(ts)))
    try:
        ok = status == 200 and int(ts) - MAX_LAG <= int(body["timestamp"]) <= int(ts)
        return int(body["height"]) if ok else None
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


def entry_reads(u, t, a0, get=rp.get_json):
    """The entry block's reads: {block, index, w, log10, why}. `index` is max(exchangeRate, pyIndexStored) / 1e18."""
    out = {"block": None, "index": None, "w": None, "log10": None, "why": ""}
    sy, yt, tok = u["sy"], u["yt"], u["yield_token"]
    if not (sy and yt):
        out["why"] = "no SY or YT"
        return out
    b = block_at(t, get)
    out["block"] = b
    if b is None:
        out["why"] = "no entry block"
        return out
    er, st = rp.exchange_rate_at(sy, b, get), rp.py_index_stored_at(yt, b, get)
    out["index"] = idx = max(er, st) if er is not None and st is not None else None
    if not tok:
        out["why"] = "no yield token"
        return out
    sy_dec, tok_dec = rp.decimals(sy, get), rp.decimals(tok, get)
    ratio = rp.redeem_ratio(sy, tok, b, sy_dec, tok_dec, get) if sy_dec is not None and tok_dec is not None else None
    p = rp.price_at(tok, t, get)
    out["why"] = ("no index at entry" if not idx else "previewRedeem reverts at entry" if ratio is None else
                  "no yield-token price at entry" if not p else "no asset price at entry" if not a0 else "")
    if out["why"]:
        return out
    w = ratio * p / idx
    if w > 0:
        out.update(w=w, log10=math.log10(w / a0))
    else:
        out["why"] = "zero value at entry"
    return out


def choose_k(kd, lg, idx):
    """(k, k_value, k_index, how) over the candidates {0, kd}; k is None for the bound."""
    if kd is None:
        return None, None, None, "units unread (decimals)"
    if kd == 0:
        return 0, None, None, "no decimal gap"
    def pick(dist):          # the nearer candidate, or "tie" when both are as near
        d0, dk = dist(0), dist(kd)
        return 0 if d0 < dk else kd if dk < d0 else "tie"
    kv = pick(lambda k: abs(lg - k)) if lg is not None else None
    ki = pick(lambda k: abs(math.log10(idx) + k)) if idx else None
    if "tie" in (kv, ki):
        return None, kv, ki, "ambiguous (a read is midway between the candidates)"
    if kv is not None and ki is not None:
        return (kv, kv, ki, "value and index") if kv == ki else (None, kv, ki, "ambiguous (value and index differ)")
    if kv is not None:
        return kv, kv, None, "value"
    if ki is not None:
        return ki, None, ki, "index"
    return None, None, None, "units unread"


def decimals_k(u, get=rp.get_json):
    """SY decimals - PT decimals (the PT's decimals are the SY's assetInfo decimals), or None if either is unread."""
    sy_dec = rp.decimals(u["sy"], get) if u.get("sy") else None
    pt_dec = rp.decimals(u["pt"], get) if u.get("pt") else None
    return sy_dec - pt_dec if sy_dec is not None and pt_dec is not None else None


def market_record(u, get):
    """R549's market_record with the exit value in the asset's units (the one change)."""
    sg = strict(get)
    status, msg, rows, total = rp.history(u["market"], get)
    entry = rp.book_entry(u, rows, unread=status != 200 or len(rows) < max(total, 1))
    rec = {k: u.get(k, "") for k in ("market", "issuer", "asset", "known_failure", "listed", "flagged", "asset_type",
                                     "expiry_utc", "expiry_ts")}
    rec.update(hist_status=status, hist_rows=len(rows), hist_total=total, entry_how="", entry_ts="", implied="",
               tvl="", a0="")
    rec.update({c: "" for c in UCOLS})
    if entry:
        rec.update(entry_ts=entry[0], implied=entry[1], tvl=entry[2] if entry[2] is not None else "",
                   entry_how=entry[3], a0=rp.price_at(u["asset_addr"], entry[0], sg))
    rec.update(rp.exit_value(u, get))
    kd = decimals_k(u, sg)
    if entry:
        e = entry_reads(u, entry[0], rec["a0"], sg)
        k, kv, ki, how = choose_k(kd, e["log10"], e["index"])
        if e["why"] and how in ("value", "index", "units unread"):
            how = f"{how} ({e['why']})"
    else:   # outside the book: only the universe's context statistics read it
        e = {"block": None, "index": None, "w": None, "log10": None}
        idx = rec["index"] if rec["index"] not in ("", None) else None
        k, kv, ki, how = choose_k(kd, None, idx)
        how = "no entry; " + how
    rec.update(units_k="" if k is None else k, units_kdec="" if kd is None else kd,
               units_k_value="" if kv is None else kv, units_k_index="" if ki is None else ki,
               units_log10="" if e["log10"] is None else e["log10"],
               units_index_entry="" if e["index"] is None else e["index"], units_how=how,
               w_entry="" if e["w"] is None else e["w"], entry_block="" if e["block"] is None else e["block"])
    rec["exit_status_r549"] = rec["exit_status"]          # R549's code, R549's reads: compared with its csv
    if str(rec["exit_status"]).startswith("ok"):          # the value went through W: rescale it
        rec["w_exit"] = rec["v1"]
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
    if entry and rec["exit_status"] == "ok" and rec["v1"] / a0 < rp.LOSS_EVENT:   # R549's hit test, unchanged
        rec["p_yield_7d"] = rp.price_at(u["yield_token"], int(rec["exit_ts"]) + 7 * 86400, get)
    return rec


def e_of(r):
    return r["v1"] / (r["a0"] if r["a0"] not in ("", None) else 1.0)


def anchored(r):
    """True when the entry reads confirm the unit k: W_entry / A0 within 10x of 10^k, or, with no value read, the
    entry index x 10^k within 10^3 of 1 (a dollar wrapper's share is 0.02 to a few hundred)."""
    k, lg, idx = r["units_k"], r["units_log10"], r["units_index_entry"]
    if k in ("", None):
        return False
    if lg not in ("", None):
        return abs(lg - k) <= 1
    return idx not in ("", None) and idx > 0 and abs(math.log10(idx) + k) <= 3


def unit_suspect(r):
    """A book exit through W whose E is a unit, not a default: above 10 (nothing real pays 10x the asset), or below
    1e-6 when the entry reads do not confirm the unit. Below 1e-6 with the unit confirmed at entry is a dead token,
    a real loss, and is counted, not withheld (critic 2, item 4a)."""
    if not str(r["exit_status"]).startswith("ok"):
        return False
    e = e_of(r)
    return e > E_SANE[1] or (e < E_SANE[0] and not anchored(r))


def flip_small_gaps(recs):
    """Copies of the records with k flipped to the other candidate on every book exit through W whose decimal gap is
    1 to SMALL_GAP: there a wrong k leaves E inside E_SANE, so the gate cannot see it and the verdict is re-decided."""
    out, flipped = [], []
    for r in recs:
        r = dict(r)
        kd, k = r["units_kdec"], r["units_k"]
        if (rp.in_book(r) and str(r["exit_status"]).startswith("ok") and kd not in ("", None, 0)
                and abs(kd) <= SMALL_GAP and k not in ("", None)):
            alt = kd if k == 0 else 0
            r["v1"] = r["v2"] = r["w_exit"] / 10.0 ** alt
            flipped.append((r["market"], r["asset"], k, alt))
        out.append(r)
    return out, flipped


def units_summary(recs):
    """Counts of the unit choices, over the markets with an entry and over the book, and the unit-sized exits."""
    with_entry = [r for r in recs if r["entry_ts"] not in ("", None)]
    book = [r for r in with_entry if rp.in_book(r)]
    return {"units_k_counts": dict(Counter(str(r["units_k"]) for r in with_entry)),
            "units_how_counts": dict(Counter(r["units_how"] for r in with_entry)),
            "units_k_counts_book": dict(Counter(str(r["units_k"]) for r in book)),
            "units_how_counts_book": dict(Counter(r["units_how"] for r in book)),
            "n_units_rescaled_book": sum(1 for r in book if r["units_k"] not in ("", None, 0)
                                         and str(r["exit_status"]).startswith("ok")),
            "units_suspect_book": [(r["market"], r["asset"], r["issuer"], r["units_how"], r["units_k"], e_of(r))
                                   for r in book if unit_suspect(r)],
            "n_dead_anchored_book": sum(1 for r in book if str(r["exit_status"]).startswith("ok")
                                        and e_of(r) < E_SANE[0] and anchored(r)),
            "n_bound_units_book": sum(1 for r in book if r["exit_status"] == "units unread")}


def r549_book(path=R549_MARKETS):
    """The markets in R549's book (an entry, a token accounting asset), from its markets.csv."""
    if not Path(path).exists():
        return set()
    with open(path) as f:
        return {r["market"] for r in csv.DictReader(f) if r["entry_ts"] != "" and str(r["asset_type"]) == "0"}


def diff_vs_r549(recs, path=R549_MARKETS):
    """Rows whose history status, entry or exit status (as R549's code gave it, before the unit) differ from R549's
    markets.csv."""
    if not Path(path).exists():
        return [("R549 markets.csv", "missing", "", "")]
    with open(path) as f:
        old = {r["market"]: r for r in csv.DictReader(f)}
    out = []
    for r in recs:
        o = old.get(r["market"])
        if o is None:
            out.append((r["market"], "absent from R549", "", ""))
            continue
        new_exit = str(r.get("exit_status_r549") or r["exit_status"])
        for field, new in (("hist_status", str(r["hist_status"])), ("entry_ts", str(r["entry_ts"])),
                           ("entry_how", str(r["entry_how"])), ("exit_status", new_exit)):
            if str(o.get(field, "")) != new:
                out.append((r["market"], field, o.get(field, ""), new))
    return out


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
    asked = []

    def net(url, data=None, **kw):          # every request that reaches the network, listed
        status, body = get(url, data=data, **kw)
        asked.append({"url": url, "data": (data.decode()[:300] if data else ""), "status": status})
        return status, body
    recs = []
    orig = rp.market_record

    def keep(u, g):
        r = market_record(u, g)
        recs.append(r)
        return r
    rp.market_record = keep
    rp.MCOLS = rp.MCOLS + [c for c in UCOLS if c not in rp.MCOLS]
    try:
        out = rp.compute(lane, rp.cached(net, res / "raw"))
    finally:
        rp.market_record = orig
        with open(res / "new_reads.csv", "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["url", "data", "status"], lineterminator="\n")
            if f.tell() == 0:
                w.writeheader()
            w.writerows(asked)
    out.update(units_summary(recs))
    diff = diff_vs_r549(recs)
    book = {r["market"] for r in recs if rp.in_book(r)} | r549_book() | {"R549 markets.csv"}
    out["diff_vs_r549"] = diff
    out["n_diff_vs_r549_book"] = sum(1 for d in diff if d[0] in book)
    out["n_new_reads"] = len(asked)
    out["verdict_rule"] = out["verdict"]
    alt, flipped = flip_small_gaps(recs)
    out["small_gap_flipped"] = flipped
    if flipped:
        s_alt = rp.summarise(alt)[0]
        out["small_gap_verdict"], out["small_gap_y_book_1x"] = s_alt["verdict"], s_alt["y_book_1x"]
    why = []
    if flipped and out["small_gap_verdict"] != out["verdict_rule"]:
        why.append(f"the verdict moves when the unit of {len(flipped)} book exits with a decimal gap of "
                   f"{SMALL_GAP} or less is flipped")
    if out["units_suspect_book"]:
        why.append(f"{len(out['units_suspect_book'])} book exits read a unit-sized E")
    if out["n_diff_vs_r549_book"]:
        why.append(f"{out['n_diff_vs_r549_book']} book rows differ from R549's beyond the units")
    if why:
        out["verdict"] = "WITHHELD (" + "; ".join(why) + ")"
    (res / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out.get(k) for k in ("verdict", "verdict_rule", "units_how_counts_book", "n_units_rescaled_book",
                                              "n_diff_vs_r549_book", "n_new_reads", "small_gap_verdict")}, default=str))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["run"]:
        run()
    elif a == ["resume"]:
        run(resume=True)
    else:
        print(__doc__)
