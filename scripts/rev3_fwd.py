"""R933 x_revdyn_v1 forward T-FWD (REV3-PREREG, 2026-12-24): fetch and one-shot read, 2026-10-01..2027-06-29.

Both commands refuse to run before 2027-06-30T01:00Z (real clock, time.time()). The read refuses a second run: it
creates experiments/x_revdyn_v1/results/.fwd_read_started atomically before it loads any forward row.

fetch (repeatable, public endpoints, no key; at most 2 requests a second per host; every body sha256-hashed in
data/rev3_fwd_20270630/fetch_log.jsonl, the log scripts/kiro_forward_reads.py reads):
- data.binance.vision monthly zips, months 2026-09 (check month, before the cut) .. 2027-06, BTCUSDT and ETHUSDT:
  futures/um klines 1h, spot klines 1h, futures/um fundingRate. A month not yet published (HTTP 404) is logged and
  the fetch exits 3: rerun later (the read needs every file).
- GMX v2 Arbitrum indexer (Subsquid, as scripts/rev3_data.py): periodAccountStats for the 39 forward weeks and the
  end-state window starting 2027-06-30T00:00Z (only its start fields are used). Fallback when the indexer is gone:
  raw Arbitrum logs, in a new script that must first reproduce the indexer's evaluation frames within 1% (PREREG).

read (one shot): lab.prereg.verify on the PREREG, the PREREG's sha256 table, every held file used against
docs/provenance/rev3_gmx_20261224.json, a preflight (every fetched file present; the 2026-09 check month rebuilt
from the new zips equals the held hourly state and funding), then the marker, then lab/revdyn.decide on gate-0 weeks
(selection rule, best static expert) and the forward weeks; writes results/forward.json and prints the verdict.

usage:
  .venv/bin/python scripts/rev3_fwd.py fetch
  .venv/bin/python scripts/rev3_fwd.py read
"""
import argparse
import gzip
import hashlib
import io
import json
import re
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab import rev3data as r3  # noqa: E402
from lab import revdyn as rd  # noqa: E402
from lab import revtop_clone as rc  # noqa: E402

LANE = ROOT / "experiments" / "x_revdyn_v1"
PREREG = LANE / "PREREG.md"
MARKER = LANE / "results" / ".fwd_read_started"
OUTPUT = LANE / "results" / "forward.json"
HELD = ROOT / "data" / "rev3_gmx_20261224"
HELD_PROV = ROOT / "docs" / "provenance" / "rev3_gmx_20261224.json"
FWD = ROOT / "data" / "rev3_fwd_20270630"
BINANCE = "https://data.binance.vision/data/"
SQUID = "https://gmx.squids.live/gmx-synthetics-arbitrum:prod/api/graphql"
SYMS = ("BTCUSDT", "ETHUSDT")
MONTHS = ["2026-09"] + [f"2026-{m:02d}" for m in (10, 11, 12)] + [f"2027-{m:02d}" for m in range(1, 7)]
CHECK_MONTH = "2026-09"
MIN_GAP_S = 0.55
PREFLIGHT_EXIT = 3
H = 3600
PERIOD_FIELDS = ("id realizedFees realizedSwapFees positiveFundingFeesUsd realizedPriceImpact realizedSwapImpact "
                 "realizedPnl startUnrealizedFees startUnrealizedPriceImpact startUnrealizedPnl netCapital maxCapital "
                 "sumMaxSize volume cumsumSize cumsumCollateral closedCount wins losses")
HELD_FILES = ("experts/weekly_expert_returns.parquet", "market/state_hourly.parquet",
              "panel/weekly_accounts.parquet", "cohorts/top1pct_membership.parquet")


def utc_now():
    return time.time()


# ---------------------------------------------------------------- pure parsers (known-answer tests)
def binance_paths():
    """(key, url path) of every zip the read needs."""
    out = []
    for s in SYMS:
        for m in MONTHS:
            out.append((f"um_{s}_{m}", f"futures/um/monthly/klines/{s}/1h/{s}-1h-{m}.zip"))
            out.append((f"spot_{s}_{m}", f"spot/monthly/klines/{s}/1h/{s}-1h-{m}.zip"))
            out.append((f"fund_{s}_{m}", f"futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip"))
    return out


def _csv_of_zip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        return z.read(z.namelist()[0]).decode()


def parse_klines(text):
    """Binance 1h kline csv (header or not; ms or us open times) -> t (open, s), high, low, close, qv, tbq."""
    first = text.split("\n", 1)[0]
    df = pd.read_csv(io.StringIO(text), header=0 if first.startswith("open_time") else None).iloc[:, :11]
    df.columns = ["t", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "count",
                  "taker_buy_volume", "taker_buy_quote_volume"]
    t = df.t.astype("int64").values
    t = np.where(t > 10 ** 14, t // 1000, t) // 1000
    return pd.DataFrame({"t": t, "high": df.high.astype(float).values, "low": df.low.astype(float).values,
                         "close": df.close.astype(float).values, "qv": df.quote_volume.astype(float).values,
                         "tbq": df.taker_buy_quote_volume.astype(float).values})


def parse_funding(text):
    """Binance fundingRate csv (calc_time ms, funding_interval_hours, last_funding_rate) -> settle (s), interval, rate."""
    first = text.split("\n", 1)[0]
    df = pd.read_csv(io.StringIO(text), header=0 if not first[:1].isdigit() else None)
    df = df.iloc[:, :3]
    df.columns = ["calc_time", "interval", "rate"]
    settle = (df.calc_time.astype("int64").values // 1000) // H * H        # settlement, floored to the hour
    return pd.DataFrame({"settle": settle, "interval": df.interval.astype(int).values,
                         "rate": df.rate.astype(float).values})


def hourly_funding(rows, opens):
    """Per hour open: rate per hour (rate / interval, for each hour of [settle - interval h, settle)) and its settle
    time (as the pool's allvenue_funding panel). Hours without a row: NaN rate, settle +inf."""
    rate = np.full(len(opens), np.nan)
    settle = np.full(len(opens), np.inf)
    pos = {int(t): i for i, t in enumerate(opens)}
    for s, iv, r in zip(rows.settle.values, rows.interval.values, rows.rate.values):
        for k in range(1, int(iv) + 1):
            i = pos.get(int(s) - k * H)
            if i is not None:
                rate[i] = r / iv
                settle[i] = float(s)
    return rate, settle


def weekly_sums(x, opens, weeks):
    """Sum of an hourly series over each [from, to) week (hour opens)."""
    out = np.zeros(len(weeks))
    for j, (a, b) in enumerate(weeks):
        m = (opens >= a) & (opens < b)
        out[j] = np.nansum(x[m])
    return out


def expert_weeks(state, weeks):
    """Weekly (net at 1x/2x/3x, gross) per expert from an hourly BTC/ETH state (columns as market/state_hourly), with
    the same rules, delay and costs as scripts/rev3_data.py experts. Returns {c: weeks x experts}, gross."""
    names = [e for e in rd.EXPERTS if e != "CASH"]
    net = {c: np.zeros((len(weeks), len(rd.EXPERTS))) for c in (1, 2, 3)}
    gross = np.zeros((len(weeks), len(rd.EXPERTS)))
    for bs in SYMS:
        s = state[state.symbol == bs].sort_values("bar_open")
        opens = s.bar_open.values
        close, high, low = s.close.values, s.high.values, s.low.values
        sig = rc.price_signals(close, high, low)
        rate, settle = s.funding_rate_per_hour.values, s.funding_settle_s.values
        sig["CARRY"] = rc.carry_signal_fast(rate, settle, s.bar_close.values)
        sig["BASIS"] = rc.basis_signal(close, s.spot_close.values)
        sig["BETA_LONG"] = np.ones(len(s))
        sig["BETA_SHORT"] = -np.ones(len(s))
        ret = close / np.concatenate([[np.nan], close[:-1]]) - 1.0
        for j, name in enumerate(rd.EXPERTS):
            if name == "CASH":
                continue
            for c in (1, 2, 3):
                n_, g_, _, _ = rc.clone_leg(sig[name], ret, rate, rc.COST_BP * c, delay=1)
                net[c][:, j] += weekly_sums(n_, opens, weeks) / len(SYMS)
                if c == 1:
                    gross[:, j] += weekly_sums(g_, opens, weeks) / len(SYMS)
    days = np.array([(b - a) / 86400 for a, b in weeks])
    for c in (1, 2, 3):
        net[c][:, rd.CASH] = rd.CASH_BP_DAY * 1e-4 * days
    gross[:, rd.CASH] = rd.CASH_BP_DAY * 1e-4 * days
    assert names
    return net, gross


def forward_state(held_state, fwd_bars, fwd_fund):
    """Held hourly state (bar_open < cut) followed by forward hours [cut, 2027-06-30) built from the new zips with the
    held build's formulas (scripts/rev3_data.py market); only the columns the experts use."""
    opens = np.arange(rd.CUT_S, rd.FWD_END_S, H)
    parts = []
    for bs in SYMS:
        h = held_state[held_state.symbol == bs][["symbol", "bar_open", "bar_close", "close", "high", "low",
                                                 "spot_close", "funding_rate_per_hour", "funding_settle_s"]]
        perp = fwd_bars[("um", bs)].set_index("t").reindex(opens)
        spot = fwd_bars[("spot", bs)].set_index("t").reindex(opens)
        rate, settle = hourly_funding(fwd_fund[bs], opens)
        f = pd.DataFrame({"symbol": bs, "bar_open": opens, "bar_close": opens + H, "close": perp.close.values,
                          "high": perp.high.values, "low": perp.low.values, "spot_close": spot.close.values,
                          "funding_rate_per_hour": rate, "funding_settle_s": settle})
        parts += [h, f]
    out = pd.concat(parts, ignore_index=True)
    assert out.bar_open.max() < rd.FWD_END_S
    return out


def check_month(held_state, held_fund_rows, bars, fund, month=CHECK_MONTH):
    """Preflight: hourly closes of the check month from the new 1h zips against the held state (relative 1e-9), and the
    new funding rows against the held hourly rates (1e-12), each on >= 99% of the month's hours."""
    a = int(datetime.strptime(month + "-01", "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
    opens = np.arange(a, rd.CUT_S, H)
    res = {}
    for bs in SYMS:
        h = held_state[held_state.symbol == bs].set_index("bar_open").reindex(opens)
        b = bars[("um", bs)].set_index("t").reindex(opens)
        ok_c = np.isclose(b.close.values, h.close.values, rtol=1e-9, atol=0)
        rate, _ = hourly_funding(fund[bs], opens)
        hr = h.funding_rate_per_hour.values
        both = ~np.isnan(hr)
        ok_f = np.isclose(rate[both], hr[both], rtol=0, atol=1e-12)
        res[bs] = {"close_share": float(ok_c.mean()), "funding_share": float(ok_f.mean()) if both.any() else 0.0}
    good = all(v["close_share"] >= 0.99 and v["funding_share"] >= 0.99 for v in res.values())
    return good, res


# ---------------------------------------------------------------- pins and provenance
def check_pins(prereg_path=PREREG, root=ROOT):
    """Every `| path | sha256 |` row of the PREREG's pinned-input table must match the file on disk."""
    bad = []
    for line in Path(prereg_path).read_text().splitlines():
        m = re.match(r"^\| (\S+?)(?: \(.*?\))? \| ([0-9a-f]{64}) \|$", line.strip())
        if m:
            p = Path(root) / m.group(1)
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != m.group(2):
                bad.append(m.group(1))
    return bad


def check_held(files=HELD_FILES):
    prov = {r["path"]: r["sha256"] for r in json.loads(HELD_PROV.read_text())["file_hashes"]}
    return [f for f in files if hashlib.sha256((HELD / f).read_bytes()).hexdigest() != prov.get(f)]


# ---------------------------------------------------------------- fetch
_last = {}


def _get(url, data=None, timeout=120, tries=4):
    import requests
    host = url.split("/")[2]
    for k in range(tries):
        wait = _last.get(host, 0) + MIN_GAP_S - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()
        try:
            r = (requests.post(url, json=data, timeout=timeout) if data is not None
                 else requests.get(url, timeout=timeout))
        except requests.RequestException as e:
            if k == tries - 1:
                raise
            time.sleep(2 ** k * 5)
            continue
        if r.status_code in (429, 500, 502, 503, 504) and k < tries - 1:
            time.sleep(2 ** k * 5)
            continue
        return r
    return r


def _log(rec):
    FWD.mkdir(parents=True, exist_ok=True)
    with open(FWD / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def fetch(now_s=None):
    rd.refuse_before(utc_now() if now_s is None else now_s)
    missing = []
    for key, path in binance_paths():
        dest = FWD / "binance" / f"{key}.zip"
        if dest.exists():
            continue
        r = _get(BINANCE + path)
        body = r.content
        _log({"key": key, "url": BINANCE + path, "utc": datetime.now(timezone.utc).isoformat(), "status": r.status_code,
              "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
              "saved": f"binance/{key}.zip" if r.status_code == 200 else ""})
        if r.status_code == 200:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        else:
            missing.append(key)
    windows = rd.forward_weeks() + [(rd.FWD_END_S, rd.FWD_END_S + 86400)]
    for f, t in windows:
        key = f"frame_{f}_{t}"
        dest = FWD / "gmx" / f"{key}.json.gz"
        if dest.exists():
            continue
        q = f'{{periodAccountStats(limit:99999, where:{{from:{f}, to:{t}}}){{{PERIOD_FIELDS}}}}}'
        r = _get(SQUID, {"query": q})
        body = r.content
        good = r.status_code == 200 and b'"errors"' not in body[:200]
        _log({"key": key, "url": SQUID, "body": q, "utc": datetime.now(timezone.utc).isoformat(),
              "status": r.status_code, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
              "saved": f"gmx/{key}.json.gz" if good else ""})
        if good:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(gzip.compress(body))
        else:
            missing.append(key)
    print(json.dumps({"missing": missing, "folder": str(FWD.relative_to(ROOT))}))
    return PREFLIGHT_EXIT if missing else 0


# ---------------------------------------------------------------- read
def load_fetched():
    bars, fund = {}, {}
    for kind in ("um", "spot"):
        for bs in SYMS:
            bars[(kind, bs)] = pd.concat([parse_klines(_csv_of_zip((FWD / "binance" / f"{kind}_{bs}_{m}.zip")
                                                                   .read_bytes())) for m in MONTHS])
    for bs in SYMS:
        fund[bs] = pd.concat([parse_funding(_csv_of_zip((FWD / "binance" / f"fund_{bs}_{m}.zip").read_bytes()))
                              for m in MONTHS])
    return bars, fund


def bound(bars, fund, lo, hi):
    """Rows with bar open (or settlement) in [lo, hi) only."""
    b = {k: v[(v.t >= lo) & (v.t < hi)] for k, v in bars.items()}
    f = {k: v[(v.settle >= lo) & (v.settle <= hi)] for k, v in fund.items()}
    return b, f


def gmx_forward_frames():
    from lab.revgmx import usd
    rows = []
    for f, t in rd.forward_weeks() + [(rd.FWD_END_S, rd.FWD_END_S + 86400)]:
        d = json.loads(gzip.decompress((FWD / "gmx" / f"frame_{f}_{t}.json.gz").read_bytes()))
        for r in d["data"]["periodAccountStats"]:
            out = {"account": r["id"], "from": f, "to": t}
            for k in PERIOD_FIELDS.split()[1:]:
                out[k] = int(r[k]) if k in ("closedCount", "wins", "losses") else usd(r[k])
            rows.append(out)
    return pd.DataFrame(rows)


def cohort_inputs(n_gate):
    """members {week: account indices} and ret (accounts x all weeks) on the gate-0 grid plus the forward weeks."""
    import pyarrow.parquet as pq
    held = pq.read_table(HELD / "panel" / "weekly_accounts.parquet",
                         columns=["account", "week", "mtm_pnl", "volume", "max_capital", "active",
                                  "ret_on_max_capital"], filters=[("week", "<=", n_gate - 1)]).to_pandas()
    mem = pq.read_table(HELD / "cohorts" / "top1pct_membership.parquet").to_pandas()
    return cohort_inputs_from(held, mem, gmx_forward_frames(), n_gate)


def cohort_inputs_from(held, mem, fr, n_gate, weeks=None):
    """Pure part of cohort_inputs: held panel rows (weeks < n_gate), the held top-1% membership and the forward frame
    rows (weekly windows plus the end-state window starting at the last week's end)."""
    weeks = rd.forward_weeks() if weeks is None else weeks
    end_s = weeks[-1][1]
    # keep the cohort's accounts at every week, and every account in the forward ranking's trailing weeks
    held = held[held.account.isin(set(mem.account)) | (held.week >= n_gate - r3.TRAIL)]
    fgrid = pd.DataFrame([(j, "forward", a, b) for j, (a, b) in enumerate(weeks)],
                         columns=["week", "segment", "from", "to"])
    fgrid["days"] = (fgrid["to"] - fgrid["from"]) // 86400
    end = fr[fr["from"] == end_s]
    u_after = dict(zip(end.account, end.startUnrealizedPnl - end.startUnrealizedFees))
    fp = r3.weekly_panel(fr[fr["from"] < end_s], fgrid, u_after)
    fp["week"] = fp["week"] + n_gate
    allp = pd.concat([held, fp[held.columns]], ignore_index=True)
    accounts = np.sort(allp.account.unique())
    n = n_gate + len(weeks)
    pnl = r3.dense(allp, accounts, "mtm_pnl", n)
    vol = r3.dense(allp, accounts, "volume", n)
    ret = np.full((len(accounts), n), np.nan)
    ii = pd.Index(accounts).get_indexer(allp.account)
    ret[ii, allp.week.values] = allp.ret_on_max_capital.astype(float).values
    idx = pd.Index(accounts)
    members = {int(w): idx.get_indexer(g.account.values) for w, g in mem.groupby("week")}
    top, _ = r3.top_sets(r3.trailing_sum(pnl, r3.TRAIL), r3.trailing_sum(vol, r3.TRAIL), accounts,
                         range(n_gate, n))
    for w in range(n_gate, n):
        members[w] = np.where(top[:, w])[0]
    return members, ret, accounts


def read(now_s=None, marker=MARKER):
    rd.refuse_before(utc_now() if now_s is None else now_s)
    if Path(marker).exists():
        raise rd.AlreadyRead(f"refused: {marker} exists, R933's forward read already started once")
    prereg.verify(PREREG)
    bad = check_pins()
    if bad:
        raise SystemExit(f"refused: pinned inputs differ from the PREREG table: {bad}")
    try:
        bad = check_held()
    except FileNotFoundError as e:                # e.g. a runner without the lab's data pool: nothing is burned
        print(f"PREFLIGHT: held folder data/rev3_gmx_20261224 missing ({e})", file=sys.stderr)
        return PREFLIGHT_EXIT
    if bad:
        raise SystemExit(f"refused: held files differ from docs/provenance/rev3_gmx_20261224.json: {bad}")
    need = [FWD / "binance" / f"{k}.zip" for k, _ in binance_paths()]
    need += [FWD / "gmx" / f"frame_{f}_{t}.json.gz" for f, t in rd.forward_weeks() + [(rd.FWD_END_S, rd.FWD_END_S + 86400)]]
    miss = [str(p.relative_to(ROOT)) for p in need if not p.exists()]
    if miss:
        print(f"PREFLIGHT: {len(miss)} fetched files missing (run fetch): {miss[:5]}", file=sys.stderr)
        return PREFLIGHT_EXIT
    import pyarrow.parquet as pq
    state = pq.read_table(HELD / "market" / "state_hourly.parquet", filters=[("bar_open", "<", rd.CUT_S)]).to_pandas()
    bars_all, fund_all = load_fetched()
    a = int(datetime(2026, 9, 1, tzinfo=timezone.utc).timestamp())
    cb, cf = bound(bars_all, fund_all, a, rd.CUT_S)
    good, chk = check_month(state, None, cb, cf)
    if not good:
        print(f"PREFLIGHT: check month {CHECK_MONTH} differs from the held state: {chk}", file=sys.stderr)
        return PREFLIGHT_EXIT
    rd.claim_once(marker)                                    # one shot: nothing of the forward window read before
    fb, ff = bound(bars_all, fund_all, rd.CUT_S, rd.FWD_END_S)
    st = forward_state(state, fb, ff)
    fnet, fgross = expert_weeks(st, rd.forward_weeks())
    ex = pq.read_table(HELD / "experts" / "weekly_expert_returns.parquet").to_pandas()
    piv = lambda c, col: ex[ex.cost_mult == c].pivot(index="week", columns="expert", values=col).reindex(
        columns=list(rd.EXPERTS)).values
    n_gate = r3.N_WEEKS
    G2 = np.vstack([piv(2, "net"), fnet[2]])
    F1 = np.vstack([piv(1, "gross"), fgross])
    members, ret, _ = cohort_inputs(n_gate)
    coh = rd.cohort_returns(members, ret, range(1, n_gate + rd.N_FWD_WEEKS))
    res = rd.decide(G2, F1, coh, n_gate, rd.N_FWD_WEEKS)
    g0 = LANE / "results" / "gate0.json"
    if g0.exists():                         # the frozen choice printed at gate 0 must be the one recomputed here
        gj = json.loads(g0.read_text())
        same = (gj.get("selected"), gj.get("best_static_forward")) == (res["selected"], res["best_static"])
        res["gate0_choice_match"] = same
        if not same:
            res["verdict"] = "STOPPED_MISMATCH"
    else:
        res["gate0_choice_match"] = None
    res.update({"lane": "x_revdyn_v1", "rid": "R933", "read_utc": datetime.now(timezone.utc).isoformat(),
                "check_month": chk, "forward_weeks": rd.forward_weeks(),
                "labels_1x_3x": {c: {"meta": rd.run_variants(np.vstack([piv(c, "net"), fnet[c]]), F1, coh, c,
                                                             [res["selected"]])[res["selected"]][1][n_gate:].tolist()}
                                 for c in (1, 3)}})
    OUTPUT.write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
    print(f"R933 T-FWD {res['verdict']}: selected {res['selected']}, best static {res['best_static']}, "
          f"vs best t {res['vs_best_static']['nw_t']:.2f}, vs cash t {res['vs_cash']['nw_t']:.2f}")
    return 0


def main(argv=None, now_s=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("fetch", "read"))
    a = ap.parse_args(argv)
    try:
        return fetch(now_s) if a.cmd == "fetch" else read(now_s)
    except (rd.TooEarly, rd.AlreadyRead) as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
