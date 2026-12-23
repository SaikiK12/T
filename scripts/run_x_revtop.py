"""R930 x_revtop_v1 runner (REVERSE track, REV-READ 2026-12-23). The frozen PREREG is experiments/x_revtop_v1/PREREG.md.

    python scripts/run_x_revtop.py fetch    # GMX market config + Binance USD-M 1h zips 2024-08..2026-09 (T2 markets
                                            # chosen from formation rows only); writes data/rev_px_20261223 + provenance
    python scripts/run_x_revtop.py dryrun   # T2/T3/T1/T4 code paths on formation rows only (formation used as a stand-in
                                            # evaluation window); no evaluation row is opened; prints no outcome
    python scripts/run_x_revtop.py read     # the frozen read, once: refuses if results/.read_started exists

Every read is bounded before 2026-10-01: frames with pyarrow filters on `from`/`to`, fills and position changes with
`ts < 1790812800`, klines with `t < 1790812800000`, funding with `hour` and `settle_ms` < 1790812800000, Binance monthly
zips only for months up to 2026-09, macro releases before 2026-10-01.
"""
import argparse
import hashlib
import io
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg, revtop as rt, revtop_clone as rc  # noqa: E402

LANE = ROOT / "experiments" / "x_revtop_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
MARK = RES / ".read_started"
D = ROOT / "data" / "rev_gmx_20261223"
PX = ROOT / "data" / "rev_px_20261223"
PX_PROV = ROOT / "docs" / "provenance" / "rev_px_20261223.json"
POOL = ROOT / "data"
CUT = 1790812800
CUT_MS = CUT * 1000
PRE_END = 1727740800
FORM = (1727740800, 1759276800)
EVAL = (1759276800, 1790812800)
SCORED_WEEKS = rt.EVAL_SCORED
G0 = 1722470400                               # 2024-08-01 00:00Z, start of the hourly grid
NH = (CUT - G0) // rc.HOUR
M0 = G0                                       # 1-minute grid start
NM = (CUT - G0) // 60
MONTHS = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13) if (2024, 8) <= (y, m) <= (2026, 9)]
ONE_MIN = ("BTCUSDT", "ETHUSDT", "SOLUSDT")
POOL_1H = ("BTCUSDT", "ETHUSDT")
H_1M = {"1m": 60, "5m": 300, "1h": 3600, "1d": 86400, "7d": 604800}
H_1H = {"1h": 3600, "1d": 86400, "7d": 604800}
UA = {"User-Agent": "Mozilla/5.0 (research; SaikiK12/T REV-READ)"}


def utc(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ----------------------------------------------------------------------------------------------- input verification
def prereg_table():
    rows = {}
    for line in PREREG.read_text().splitlines():
        m = re.match(r"^\| (\S+) .*\| ([0-9a-f]{64}) \|$", line)
        if m:
            rows[m.group(1)] = m.group(2)
    return rows


def verify_inputs(check_px=True):
    out = {"prereg_sha256": prereg.verify(PREREG)}
    table = prereg_table()
    assert len(table) == 15, f"PREREG sha table has {len(table)} rows, expected 15"
    for path, want in table.items():
        got = sha_file(ROOT / path)
        if got != want:
            raise SystemExit(f"REFUSE: {path} sha256 {got} != frozen {want}")
    out["prereg_table"] = {"rows": len(table), "all_match": True}
    prov = json.loads((ROOT / "docs/provenance/rev_gmx_20261223.json").read_text())
    used = [r for r in prov["file_hashes"] if r["path"].split("/")[0] in ("frame", "fills", "positions", "formation")
            or r["path"] in ("sample.csv", "account_code.csv", "windows.json")]
    for r in used:
        if sha_file(D / r["path"]) != r["sha256"]:
            raise SystemExit(f"REFUSE: data/rev_gmx_20261223/{r['path']} differs from its provenance")
    out["rev_gmx_files_checked"] = len(used)
    if check_px:
        pp = json.loads(PX_PROV.read_text())
        for r in pp["file_hashes"]:
            if sha_file(PX / r["path"]) != r["sha256"]:
                raise SystemExit(f"REFUSE: data/rev_px_20261223/{r['path']} differs from its provenance")
        out["rev_px_files_checked"] = len(pp["file_hashes"])
        out["rev_px_combined_sha256"] = pp["combined_sha256"]
    return out


# ----------------------------------------------------------------------------------------------- formation (frozen T1)
def load_formation():
    frame = pq.read_table(D / "frame" / "weekly_formation.parquet",
                          filters=[("from", ">=", FORM[0]), ("to", "<=", FORM[1])]).to_pandas()
    assert frame["to"].max() <= FORM[1] and frame["from"].min() >= FORM[0]
    bnd = pq.read_table(D / "frame" / "boundary_20251001.parquet").to_pandas()
    u_end = dict(zip(bnd.account, bnd.u_net_20251001))
    pf = rt.panel(frame, rt.FORMATION_WINDOWS, u_end=u_end)
    assert pf["mtm"].shape[1] == rt.FORMATION_WINDOWS
    feat = rt.formation_features(pf)
    el = rt.eligible(feat)
    order = rt.ranked(el)
    top = order[:rt.TOP_N]
    pool = sorted(set(el.index) - set(order[:rt.CONTROL_EXCLUDE]))
    ctrl = rt.match_controls(feat, top, pool)
    return {"frame": frame, "pf": pf, "feat": feat, "el": el, "order": order, "top": top, "pool": pool,
            "ctrl": ctrl}


# ----------------------------------------------------------------------------------------------- GMX config, markets
def gmx_config():
    mk = (PX / "config" / "markets.ts").read_text()
    tk = (PX / "config" / "tokens.ts").read_text()
    a = mk.index("[ARBITRUM]: {")
    b = mk.index("[ARBITRUM_SEPOLIA]: {", a)
    markets = {}
    for m in re.finditer(r'marketTokenAddress:\s*"(0x[0-9a-fA-F]{40})",\s*indexTokenAddress:\s*"(0x[0-9a-fA-F]{40})"',
                         mk[a:b]):
        markets[m.group(1).lower()] = m.group(2).lower()
    ta = tk.index("[ARBITRUM]: [")
    tb = tk.index("[AVALANCHE]: [", ta)
    tokens = {}
    for blk in re.split(r"\n    \{", tk[ta:tb])[1:]:
        s = re.search(r'\n      symbol:\s*"([^"]+)"', "\n      " + blk)
        d = re.search(r'\n      decimals:\s*(\d+)', "\n      " + blk)
        ad = re.search(r'\n      address:\s*"(0x[0-9a-fA-F]{40})"', "\n      " + blk)
        if s and d and ad:
            tokens[ad.group(1).lower()] = (s.group(1), int(d.group(1)))
    return markets, tokens


def candidates(symbol):
    s = symbol.upper()
    if s in ("BTC", "WBTC"):
        return ["BTCUSDT"]
    if s in ("ETH", "WETH"):
        return ["ETHUSDT"]
    if not re.fullmatch(r"[A-Z0-9]+", s):
        return []
    return [f"{s}USDT", f"1000{s}USDT"]


def fills(segment, accounts, columns=None, lo=None, hi=None):
    lo = {"pre": 0, "formation": FORM[0], "evaluation": EVAL[0]}[segment] if lo is None else lo
    hi = {"pre": PRE_END, "formation": FORM[1], "evaluation": EVAL[1]}[segment] if hi is None else hi
    f = [("ts", ">=", lo), ("ts", "<", min(hi, CUT)), ("account", "in", list(accounts))]
    return pq.read_table(D / "fills" / f"{segment}.parquet", columns=columns, filters=f).to_pandas()


def positions(segment, accounts, hi=None):
    hi = {"pre": PRE_END, "formation": FORM[1], "evaluation": EVAL[1]}[segment] if hi is None else hi
    f = [("ts", "<", min(hi, CUT)), ("account", "in", list(accounts))]
    cols = ["account", "ts", "market", "collateral_token", "is_long", "size_after_usd", "type"]
    return pq.read_table(D / "positions" / f"{segment}.parquet", columns=cols, filters=f).to_pandas()


def t2_markets(top, cfg):
    """Each top trader's markets with >= 5% of its formation fill volume (at most 5), and their symbols."""
    markets, tokens = cfg
    f = fills("formation", top, columns=["account", "market", "order_type", "size_delta_usd", "is_funding_settle"])
    f = f[~f.order_type.isin([0, 1]) & ~f.is_funding_settle]
    f["market"] = f.market.str.lower()
    vol = f.groupby(["account", "market"]).size_delta_usd.sum()
    out, unmapped_share = {}, {}
    for a in top:
        v = vol.loc[a].sort_values(ascending=False) if a in vol.index.get_level_values(0) else pd.Series(dtype=float)
        tot = v.sum()
        sel = [m for m, x in v.items() if tot > 0 and x / tot >= rc.MARKET_MIN_SHARE][:rc.MARKET_MAX]
        legs = []
        um = 0.0
        for m in sel:
            idx = markets.get(m)
            tok = tokens.get(idx) if idx else None
            if tok is None:
                um += v[m]
                legs.append({"market": m, "symbol": None, "token": None, "decimals": None, "vshare": v[m] / tot})
            else:
                legs.append({"market": m, "symbol": tok[0], "token": idx, "decimals": tok[1], "vshare": v[m] / tot})
        out[a] = legs
        unmapped_share[a] = float(um / tot) if tot > 0 else 0.0
    return out, unmapped_share, float(vol.sum())


# ----------------------------------------------------------------------------------------------- fetch (prices)
def _get(url):
    req = urllib.request.Request(url, headers=UA)
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (k + 1))
                continue
            return e.code, e.read() if hasattr(e, "read") else b""
    return 429, b""


def cmd_fetch(_args):
    prereg.verify(PREREG)
    PX.mkdir(parents=True, exist_ok=True)
    man = PX / "manifest.jsonl"
    form = load_formation()
    cfg = gmx_config()
    legs, _, _ = t2_markets(form["top"], cfg)
    syms = sorted({leg["symbol"] for ls in legs.values() for leg in ls if leg["symbol"]})
    mapping = {}
    done = set()
    if man.exists():
        for line in man.read_text().splitlines():
            done.add(json.loads(line)["key"])
    last = 0.0

    def log(rec):
        with open(man, "a") as fh:
            fh.write(json.dumps(rec) + "\n")

    def throttle():
        nonlocal last
        w = 0.55 - (time.time() - last)
        if w > 0:
            time.sleep(w)
        last = time.time()

    for s in syms:
        cands = candidates(s)
        mapping[s] = None
        for bs in cands:
            if bs in POOL_1H:
                mapping[s] = bs
                break
            key = f"list_{bs}"
            lst = PX / "list" / f"{bs}.xml"
            if key not in done:
                throttle()
                url = ("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/monthly/"
                       f"klines/{bs}/1h/&delimiter=/")
                t0 = time.time()
                st, body = _get(url)
                lst.parent.mkdir(exist_ok=True)
                lst.write_bytes(body)
                log({"key": key, "url": url, "fetched_utc": utc(t0), "status": st, "bytes": len(body),
                     "sha256": hashlib.sha256(body).hexdigest(), "file": f"list/{bs}.xml"})
            keys = re.findall(r"<Key>([^<]+)</Key>", lst.read_text())
            months = [m for m in MONTHS if any(k.endswith(f"{bs}-1h-{m}.zip") for k in keys)]
            if not months:
                continue
            mapping[s] = bs
            for m in months:
                key = f"um1h_{bs}_{m}"
                if key in done:
                    continue
                throttle()
                url = f"https://data.binance.vision/data/futures/um/monthly/klines/{bs}/1h/{bs}-1h-{m}.zip"
                t0 = time.time()
                st, body = _get(url)
                rel = f"um_1h/{bs}/{bs}-1h-{m}.zip"
                if st == 200:
                    (PX / rel).parent.mkdir(parents=True, exist_ok=True)
                    (PX / rel).write_bytes(body)
                log({"key": key, "url": url, "fetched_utc": utc(t0), "status": st, "bytes": len(body),
                     "sha256": hashlib.sha256(body).hexdigest(), "file": rel if st == 200 else None})
            break
    (PX / "symbol_map.json").write_text(json.dumps(mapping, indent=1, sort_keys=True) + "\n")
    write_px_provenance()
    print(json.dumps({"symbols": len(syms), "mapped": sum(v is not None for v in mapping.values()),
                      "unmapped": sorted(k for k, v in mapping.items() if v is None)}, indent=1))


def write_px_provenance():
    recs, total = [], 0
    comb = hashlib.sha256()
    for p in sorted(PX.rglob("*")):
        if p.is_file():
            rel = p.relative_to(PX).as_posix()
            sh = sha_file(p)
            n = p.stat().st_size
            recs.append({"path": rel, "bytes": n, "sha256": sh})
            total += n
            comb.update(f"{rel}\0{n}\0{sh}\n".encode())
    prov = {"folder": "data/rev_px_20261223",
            "source": "data.binance.vision USD-M futures monthly 1h kline zips (futures/um/monthly/klines/<SYM>/1h), "
                      "months 2024-08..2026-09 only, symbol listing via the bucket's S3 index; GMX interface "
                      "release sdk/src/configs markets.ts and tokens.ts (static facts, live 2026-12-23)",
            "script": "scripts/run_x_revtop.py fetch", "recorded_utc": utc(time.time()), "cut": "2026-10-01T00:00:00Z",
            "rule": "bounded at request time: only monthly zips of months <= 2026-09 (every row before 2026-10-01); "
                    "manifest.jsonl holds URL, UTC fetch time, HTTP status, bytes and sha256 of every response",
            "files": len(recs), "bytes": total, "combined_sha256": comb.hexdigest(), "file_hashes": recs}
    PX_PROV.parent.mkdir(parents=True, exist_ok=True)
    PX_PROV.write_text(json.dumps(prov, indent=1) + "\n")


# ----------------------------------------------------------------------------------------------- prices
def read_um_zip(path):
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0]).decode()
    first = raw.split("\n", 1)[0]
    df = pd.read_csv(io.StringIO(raw), header=0 if first.startswith("open_time") else None)
    df = df.iloc[:, :6]
    df.columns = ["t", "open", "high", "low", "close", "volume"]
    t = df.t.astype("int64")
    t = np.where(t > 10 ** 14, t // 1000, t)          # microseconds in some newer files
    return pd.DataFrame({"t": t // 1000, "high": df.high.astype(float), "low": df.low.astype(float),
                         "close": df.close.astype(float)})


class Prices:
    """Hourly bars on the global grid (bar i opens at G0 + i h), 1-minute closes for BTC/ETH/SOL, funding, basis."""

    def __init__(self, symbol_map):
        self.map = symbol_map
        self._h, self._m, self._f = {}, {}, {}
        self.basis = {}

    def hourly(self, bs):
        if bs in self._h:
            return self._h[bs]
        close = np.full(NH, np.nan)
        high = np.full(NH, np.nan)
        low = np.full(NH, np.nan)
        if bs in POOL_1H:
            t = pq.read_table(POOL / "klines_1h" / f"{bs}.parquet", columns=["t", "high", "low", "close"],
                              filters=[("t", ">=", G0 * 1000), ("t", "<", CUT_MS)]).to_pandas()
            t["t"] = t.t // 1000
        else:
            parts = [read_um_zip(p) for p in sorted((PX / "um_1h" / bs).glob("*.zip"))]
            t = pd.concat(parts) if parts else pd.DataFrame(columns=["t", "high", "low", "close"])
            t = t[(t.t >= G0) & (t.t < CUT)]
        i = ((t.t.values - G0) // rc.HOUR).astype(int)
        close[i], high[i], low[i] = t.close.values, t.high.values, t.low.values
        self._h[bs] = (close, high, low)
        return self._h[bs]

    def minute(self, bs):
        if bs not in self._m:
            c = np.full(NM, np.nan)
            t = pq.read_table(POOL / "klines_1m" / f"{bs}.parquet", columns=["t", "close"],
                              filters=[("t", ">=", M0 * 1000), ("t", "<", CUT_MS)]).to_pandas()
            c[((t.t.values // 1000 - M0) // 60).astype(int)] = t.close.values
            self._m[bs] = c
        return self._m[bs]

    def funding(self, bs):
        if bs not in self._f:
            t = pq.read_table(POOL / "allvenue_funding" / "panel_funding_hourly.parquet",
                              columns=["hour", "rate_per_hour", "settle_ms"],
                              filters=[("venue", "=", "binance"), ("symbol", "=", bs), ("hour", ">=", G0 * 1000),
                                       ("hour", "<", CUT_MS), ("settle_ms", "<", CUT_MS)]).to_pandas()
            rate = np.full(NH, np.nan)
            settle = np.full(NH, np.inf)
            i = ((t.hour.values // 1000 - G0) // rc.HOUR).astype(int)
            rate[i] = t.rate_per_hour.values
            settle[i] = t.settle_ms.values / 1000.0
            self._f[bs] = (rate, settle)
        return self._f[bs]

    def basis_close(self, bs):
        """Hourly spot and USD-M closes (last 1-minute bar of each hour) from the pool's binance_1m zips."""
        if bs in self.basis:
            return self.basis[bs]
        out = []
        for kind in ("spot", "um"):
            c = np.full(NH, np.nan)
            for m in MONTHS:
                p = POOL / "binance_1m" / kind / bs / f"{bs}-1m-{m}.zip"
                if not p.exists():
                    continue
                df = read_um_zip(p)
                df = df[(df.t >= G0) & (df.t < CUT) & ((df.t + 60) % rc.HOUR == 0)]
                c[((df.t.values + 60 - G0) // rc.HOUR - 1).astype(int)] = df.close.values
            out.append(c)
        self.basis[bs] = tuple(out)
        return self.basis[bs]


def grid_end():
    return G0 + (np.arange(NH) + 1) * rc.HOUR


def signals_for(px, bs, listing_ts):
    """10 x NH rule signals for one market (price rules on its Binance symbol, LISTING from its GMX listing)."""
    close, high, low = px.hourly(bs)
    s = rc.price_signals(close, high, low)
    rate, settle = px.funding(bs)
    s["CARRY"] = rc.carry_signal_fast(rate, settle, grid_end())
    if bs in POOL_1H:
        spot, perp = px.basis_close(bs)
        s["BASIS"] = rc.basis_signal(perp, spot)
    else:
        s["BASIS"] = np.zeros(NH)
    s["LISTING_SHORT"] = rc.listing_signal(grid_end(), listing_ts)
    return np.vstack([s[r] for r in rc.RULES])


# ----------------------------------------------------------------------------------------------- T2
def listing_times(segments, accounts):
    first = {}
    for seg in segments:
        for kind in ("fills", "positions"):
            hi = {"pre": PRE_END, "formation": FORM[1], "evaluation": EVAL[1]}[seg]
            t = pq.read_table(D / kind / f"{seg}.parquet", columns=["market", "ts"],
                              filters=[("ts", "<", min(hi, CUT))]).to_pandas()
            g = t.assign(market=t.market.str.lower()).groupby("market").ts.min()
            for m, v in g.items():
                first[m] = min(first.get(m, v), v)
    return first


def trader_t2(a, legs, pos_all, fl_seg, seg_bounds, px, sigcache, listing, coef=None):
    """T2 measures of one trader on one segment. pos_all: its position changes up to the segment end (earlier
    segments included for the carried state); fl_seg: its fills in the segment."""
    legs = [lg for lg in legs if lg["symbol"] and px.map.get(lg["symbol"])]
    if not legs:
        return None
    mk = [lg["market"] for lg in legs]
    p_seg = pos_all[(pos_all.ts >= seg_bounds[0]) & (pos_all.ts < seg_bounds[1])]
    if p_seg.empty:
        return None
    i0 = int((p_seg.ts.min() - G0) // rc.HOUR)
    i1 = int((p_seg.ts.max() - G0) // rc.HOUR)
    ge = G0 + (np.arange(i0, i1 + 1) + 1) * rc.HOUR
    E, gl, gs = rc.exposure(pos_all, mk, ge)
    y = np.sign(E)
    S = []
    for lg in legs:
        key = lg["market"]
        if key not in sigcache:
            sigcache[key] = signals_for(px, px.map[lg["symbol"]], listing.get(key, np.inf))
        S.append(sigcache[key][:, i0:i1 + 1])
    S = np.stack(S)                                           # markets x rules x hours
    f = fl_seg[fl_seg.market.isin(mk)]
    d = rc.fill_direction(f.order_type.values, f.is_long.values)
    hidx = ((f.ts.values - G0) // rc.HOUR).astype(int)
    two = rc.two_sided_share(hidx, f.market.values, d)
    ar1 = rc.ar1_pooled(E)
    hed = rc.hedged_share(gl, gs)
    b_abs, b_sign = rc.beta_score(y)
    ac = {r: rc.agreement_coverage(y, S[:, k, :]) for k, r in enumerate(rc.RULES)}
    Y = y.ravel()
    X = S.transpose(0, 2, 1).reshape(-1, len(rc.RULES))
    out = {"account": a, "hours": int(i1 - i0 + 1), "markets": len(mk), "two_sided_share": two, "ar1": ar1,
           "hedged_share": hed, "beta_abs": b_abs, "beta_sign": b_sign,
           "exposure_hour_share": float((np.abs(E).sum(axis=0) > 0).mean())}
    for r in rc.RULES:
        out[f"A_{r}"], out[f"C_{r}"] = ac[r]
    if coef is None:
        b, r2 = rc.ols_fit(Y, X)
        out["r2"] = r2
        out["_coef"] = b
        out["type"], out["best_rule"] = rc.classify(two, ar1, hed, ac, b_abs, b_sign)
    else:
        out["r2_oos"] = rc.oos_r2(coef, Y, X)
    return out


def trader_markouts(a, legs, fl_seg, px):
    """Fill-level markouts (bp) and oracle edge of one trader's non-liquidation fills in its mapped T2 markets."""
    rows = []
    for lg in legs:
        bs = px.map.get(lg["symbol"]) if lg["symbol"] else None
        if not bs:
            continue
        f = fl_seg[(fl_seg.market == lg["market"]) & ~fl_seg.order_type.isin([0, 1, rc.LIQUIDATION])
                   & ~fl_seg.is_funding_settle & (fl_seg.size_delta_usd > 0)]
        if f.empty:
            continue
        d = rc.fill_direction(f.order_type.values, f.is_long.values)
        keep = d != 0
        f, d = f[keep], d[keep]
        t = f.ts.values.astype(float)
        rec = pd.DataFrame({"trader": a, "market": lg["market"], "symbol": bs, "ts": f.ts.values,
                            "day": (f.ts.values // rc.DAY).astype(int), "weight": f.size_delta_usd.values, "d": d,
                            "increase": np.isin(f.order_type.values, rc.INCREASE)})
        scale = 1000.0 if bs.startswith("1000") else 1.0
        # post hoc label: GMX's own execution price (executionPrice, 1e30 per token base unit) instead of the frozen
        # size_delta_usd / tokens, which for a decrease returns the position's average entry price
        px_exec = np.array([int(x) for x in f.execution_price_raw.values], dtype=float) / 10.0 ** (30 - lg["decimals"])
        bars = (px.minute(bs), M0, 60) if bs in ONE_MIN else (px.hourly(bs)[0], G0, rc.HOUR)
        ib = rc.bar_index(t, bars[1], bars[2])
        pb = np.where((ib >= 0) & (ib < len(bars[0])), bars[0][np.clip(ib, 0, len(bars[0]) - 1)], np.nan) / scale
        rec["oracle_exec"] = d * (pb - px_exec) / pb * 1e4
        if bs in ONE_MIN:
            c = px.minute(bs)
            for k, h in H_1M.items():
                rec[f"mk_{k}"] = rc.markout_bp(d, t, c, M0, 60, h, CUT)
            rec["oracle"] = rc.oracle_edge_bp(d, t, f.size_delta_usd.values, f.size_delta_tokens_raw.values,
                                              lg["decimals"], c, M0, 60, scale)
        else:
            c = px.hourly(bs)[0]
            for k, h in H_1H.items():
                rec[f"mk_{k}"] = rc.markout_bp(d, t, c, G0, rc.HOUR, h, CUT)
            rec["oracle"] = rc.oracle_edge_bp(d, t, f.size_delta_usd.values, f.size_delta_tokens_raw.values,
                                              lg["decimals"], c, G0, rc.HOUR, scale)
        rows.append(rec)
    return pd.concat(rows) if rows else None


def macro_releases():
    r = pd.read_csv(POOL / "macro_calendar" / "releases.csv")
    t = pd.to_datetime(r.release_ts_utc, utc=True).astype("int64") // 10 ** 9
    return np.sort(t[t < CUT].values.astype(float))


def trader_timing(fl_seg, rel):
    f = fl_seg[~fl_seg.order_type.isin([0, 1]) & ~fl_seg.is_funding_settle]
    if f.empty:
        return {"chi2": float("nan"), "chi2_p": float("nan"), "macro_lift": float("nan")}
    t = f.ts.values.astype(float)
    chi, p = rc.hour_chi2((t // rc.HOUR) % 24)
    fs = rc.near_share(t, rel)
    ss = rc.span_near_share(t.min(), t.max(), rel)
    return {"chi2": chi, "chi2_p": p, "fill_near_macro": fs, "span_near_macro": ss,
            "macro_lift": fs / ss if ss > 0 else float("nan")}


# ----------------------------------------------------------------------------------------------- T3
def leg_series(sig, px, bs, w0, w1, cost_bp, one_minute=False, delay=1):
    """Hourly net, gross, cost and funding of one leg over bars starting in [w0, w1), flat at w0."""
    i0 = (w0 - G0) // rc.HOUR
    i1 = (w1 - G0) // rc.HOUR
    rate, _ = px.funding(bs)
    if one_minute:
        c = px.minute(bs)
        # P'(i) = close of the 1-minute bar that opens at bar i's hour end (it closes one minute after the signal)
        idx = ((grid_end() - M0) // 60).astype(int)
        pc = np.where(idx < NM, c[np.clip(idx, 0, NM - 1)], np.nan)
        ret = pc / np.concatenate([[np.nan], pc[:-1]]) - 1.0
        # shifted bar k spans P'(k-1) -> P'(k); position = signal at bar k-1's close (delay 0)
        sl = slice(i0, i1)
        return rc.clone_leg(sig[sl], ret[sl], rate[sl], cost_bp, delay=0)
    close = px.hourly(bs)[0]
    ret = close / np.concatenate([[np.nan], close[:-1]]) - 1.0
    sl = slice(i0, i1)
    return rc.clone_leg(sig[sl], ret[sl], rate[sl], cost_bp, delay=delay)


def family_run(legs, px, w0, n_weeks, one_minute=False):
    """Equal capital per leg: weekly net at 1x/2x/3x cost, gross, funding (sums of hourly leg means)."""
    w1 = w0 + n_weeks * rc.WEEK
    hs = np.arange(w0, w1, rc.HOUR)
    acc = {c: np.zeros(len(hs)) for c in (1, 2, 3)}
    gross = np.zeros(len(hs))
    fund = np.zeros(len(hs))
    for sig, bs in legs:
        for c in (1, 2, 3):
            net, g, _, fu = leg_series(sig, px, bs, w0, w1, rc.COST_BP * c, one_minute)
            acc[c] += net
            if c == 1:
                gross += g
                fund += fu
    n = max(len(legs), 1)
    wk = {c: rc.weekly_sums(acc[c] / n, hs, w0, n_weeks) for c in (1, 2, 3)}
    out = {"legs": len(legs)}
    for c in (1, 2, 3):
        m, lrsd, t = rc.nw_t(wk[c])
        out[f"annual_{c}x"] = float(wk[c].sum() * 52.0 / n_weeks)
        out[f"bp_day_{c}x"] = float(wk[c].sum() / (n_weeks * 7) * 1e4)
        out[f"nw_t_{c}x"] = t
    out["annual_gross"] = float(rc.weekly_sums(gross / n, hs, w0, n_weeks).sum() * 52.0 / n_weeks)
    out["annual_funding"] = float(rc.weekly_sums(fund / n, hs, w0, n_weeks).sum() * 52.0 / n_weeks)
    out["after_tax_1x"] = rc.after_tax(out["annual_1x"])
    out["weekly_1x"] = [float(x) for x in wk[1]]
    return out


def mirror_signal(pos_all, market, w0):
    """Sign of the trader's exposure in one market at every hour end of the global grid (state carried)."""
    E, _, _ = rc.exposure(pos_all, [market], grid_end())
    return np.sign(E[0])


# ----------------------------------------------------------------------------------------------- the analysis
def run_t1(form, pe, code, rt_week_btc):
    feat, el, order, top, pool, ctrl = (form[k] for k in ("feat", "el", "order", "top", "pool", "ctrl"))
    mtm, accts = pe["mtm"], pe["accounts"]
    res = rt.boot_t1(mtm, accts, top, ctrl)
    verdict = rt.t1_verdict(res["z_top"], res["top"], res["z_diff"], res["diff"])
    out = {"primary": res, "verdict": verdict, "n_top": len(top), "n_pool": len(pool)}
    lab = {}
    # L1 sizes
    for n in (50, 250):
        tn = order[:n]
        cn = rt.match_controls(feat, tn, pool)
        lab[f"L1_top{n}"] = rt.boot_t1(mtm, accts, tn, cn)
    # L2 money view
    r = rt.weekly_returns(mtm, pe["cap"])
    tw, cw, dw = rt.group_series(r, accts, top, ctrl)
    lab["L2"] = {k: dict(zip(("mean_week", "lrsd", "nw_t"), rt.nw_t(s))) | {"annual_simple": float(s.mean() * 52)}
                 for k, s in (("top", tw), ("ctrl", cw), ("diff", dw))}
    # L3 costs
    for c in (2, 3):
        mc = mtm - (c - 1) * pe["cost"]
        b = rt.boot_t1(mc, accts, top, ctrl)
        rc_ = rt.weekly_returns(mc, pe["cap"])
        t2, c2, d2 = rt.group_series(rc_, accts, top, ctrl)
        lab[f"L3_cost{c}x"] = b | {"L2_top_annual": float(t2.mean() * 52), "L2_diff_annual": float(d2.mean() * 52),
                                   "L2_top_nw_t": rt.nw_t(t2)[2], "L2_diff_nw_t": rt.nw_t(d2)[2]}
    # L4 contracts
    plain = set(code.account[(code.code_bytes.fillna(0) > 0) & ~code.eip7702.astype(bool)])
    d7702 = set(code.account[code.eip7702.astype(bool)])
    for name, drop in (("L4_no_plain_contracts", plain), ("L4_no_eip7702", d7702)):
        tn = [a for a in top if a not in drop]
        lab[name] = rt.boot_t1(mtm, accts, tn, {a: ctrl[a] for a in tn}) | {"n": len(tn)}
    # L5 USD totals
    idx = {a: i for i, a in enumerate(accts)}
    tot = {a: float(mtm[idx[a]].sum()) if a in idx else 0.0 for a in set(top) | {c for a in top for c in ctrl[a]}}
    lab["L5_usd"] = {"top_total": sum(tot[a] for a in top),
                     "ctrl_total_mean5": sum(np.mean([tot[c] for c in ctrl[a]]) for a in top),
                     "top_median_account": float(np.median([tot[a] for a in top])),
                     "top_positive_accounts": int(sum(tot[a] > 0 for a in top))}
    # L6 individual skill
    tv = rt.account_t(mtm)
    tmap = {a: float(tv[idx[a]]) if a in idx else 0.0 for a in el.index}
    p1 = np.array([stats.t.sf(tmap[a], SCORED_WEEKS - 1) for a in top])
    p2 = np.array([2 * stats.t.sf(abs(tmap[a]), SCORED_WEEKS - 1) for a in el.index])
    lab["L6"] = {"bh_q010_top100": rt.bh_count(p1, 0.10), "min_p_top100": float(p1.min()),
                 "bsw_eligible": rt.bsw_shares([tmap[a] for a in el.index], p2),
                 "n_eligible": int(len(el))}
    # L7 attrition
    act = (pe["volume"] > 0) | (pe["closed"] > 0)

    def share(accs, fn):
        return float(np.mean([fn(a) for a in accs]))
    cflat = [c for a in top for c in ctrl[a]]
    noact = lambda a: (a not in idx) or (not act[idx[a]].any())                      # noqa: E731
    wk51 = lambda a: (a in idx) and bool(pe["present"][idx[a], SCORED_WEEKS - 1])    # noqa: E731
    lab["L7"] = {"top_no_activity": share(top, noact), "ctrl_no_activity": share(cflat, noact),
                 "top_record_week51": share(top, wk51), "ctrl_record_week51": share(cflat, wk51)}
    # L8 BTC beta of L2's difference
    a_, ta, b_, tb = rc.ols_nw(dw, rt_week_btc)
    lab["L8"] = {"alpha_week": a_, "alpha_nw_t": ta, "beta_btc": b_, "beta_nw_t": tb,
                 "alpha_annual_simple": a_ * 52}
    # L9 leaderboard view (formation total mtm USD)
    lb = list(el.reset_index().sort_values(["pnl", "account"], ascending=[False, True]).account)
    t9 = lb[:rt.TOP_N]
    pool9 = sorted(set(el.index) - set(lb[:rt.CONTROL_EXCLUDE]))
    c9 = rt.match_controls(feat, t9, pool9)
    lab["L9_leaderboard"] = rt.boot_t1(mtm, accts, t9, c9) | {"overlap_with_top100": len(set(t9) & set(top))}
    # L10 fragility
    ranked_eval = sorted(top, key=lambda a: -tmap.get(a, 0.0))
    t10 = [a for a in top if a not in set(ranked_eval[:5])]
    lab["L10_drop5"] = rt.boot_t1(mtm, accts, t10, {a: ctrl[a] for a in t10})
    out["labels"] = lab
    out["top_eval_t"] = {a: tmap.get(a, 0.0) for a in top}
    out["L2_top_r_annual"] = {a: float(r[idx[a]].mean() * 52) if a in idx else 0.0 for a in top}
    return out


def btc_weekly(w0, n):
    t = pq.read_table(POOL / "klines_1h" / "BTCUSDT.parquet", columns=["t", "close"],
                      filters=[("t", ">=", (w0 - 7200) * 1000), ("t", "<", CUT_MS)]).to_pandas()
    s = pd.Series(t.close.values, index=t.t.values // 1000)
    p = np.array([s.get(w0 + k * rc.WEEK - rc.HOUR, np.nan) for k in range(n + 1)])
    return p[1:] / p[:-1] - 1.0


def run_t4(form, pe_accounts, pe_mtm, pe_cap, eval_frame_first):
    """T4 primary (pre -> formation) and replication (formation -> evaluation)."""
    pre = pq.read_table(D / "frame" / "monthly_pre.parquet", filters=[("to", "<=", PRE_END)]).to_pandas()
    out = {}
    early = rt.early_features(pre)
    cohort = early[early.first_from <= 1719792000]
    small = cohort[cohort.early_cap <= rt.SMALL_CAP_USD]
    feat = form["feat"]
    n_top = int(round(rt.TOP_SHARE * len(feat)))
    topf = set(feat.reset_index().sort_values(["pnl", "account"], ascending=[False, True]).account[:n_top])
    capmax = pd.Series(form["pf"]["cap"].max(axis=1), index=form["pf"]["accounts"])
    large = set(capmax.index[capmax >= rt.LARGE_CAP_USD])
    out["primary"] = t4_stats(small, topf, large, set(feat.index), n_top)
    # replication: no pre record, first formation record 2024-10..2025-06; early from the weekly formation frame
    fr = form["frame"]
    new = fr[~fr.account.isin(set(pre.account))]
    e2 = rt.early_features(new)
    c2 = e2[e2.first_from < 1751328000]
    s2 = c2[c2.early_cap <= rt.SMALL_CAP_USD]
    tot = pd.Series(pe_mtm.sum(axis=1), index=pe_accounts)
    n_top2 = int(round(rt.TOP_SHARE * len(tot)))
    top2 = set(tot.reset_index().set_axis(["account", "pnl"], axis=1)
               .sort_values(["pnl", "account"], ascending=[False, True]).account[:n_top2])
    cap2 = pd.Series(pe_cap.max(axis=1), index=pe_accounts)
    large2 = set(cap2.index[cap2 >= rt.LARGE_CAP_USD])
    out["replication"] = t4_stats(s2, top2, large2, set(pe_accounts), n_top2)
    out["primary"]["cohort_first_month_le_2024_07"] = int(len(cohort))
    out["replication"]["cohort_new_first_le_2025_06"] = int(len(c2))
    return out


def t4_stats(small, top, large, later_accounts, n_top):
    sm = set(small.index)
    k_top, k_lg = len(sm & top), len(sm & large)
    surv = sm & later_accounts
    o = {"small_start": len(sm), "top_slots": n_top, "small_with_later_record": len(surv)}
    for name, k, n in (("p_top_given_small", k_top, len(sm)), ("p_large_given_small", k_lg, len(sm)),
                       ("p_top_given_small_survivor", k_top, len(surv)),
                       ("p_large_given_small_survivor", k_lg, len(surv)),
                       ("p_small_given_top", k_top, len(top))):
        p, lo, hi = rc.wilson(k, n)
        o[name] = {"k": k, "n": n, "p": p, "wilson95": [lo, hi]}
    base = o["p_top_given_small"]["p"]
    winners = sm & top
    look = rt.lookalike(small, winners) if winners else float("nan")
    o["lookalike_rate"] = look
    o["lookalike_lift"] = look / base if base and base > 0 else float("nan")
    cols = ["early_cap", "early_volume", "early_closed", "win_share", "leverage", "early_ret"]
    o["early_median_small_top"] = {c: float(small.loc[sorted(winners), c].median()) if winners else None
                                   for c in cols}
    o["early_median_small_all"] = {c: float(small[c].median()) for c in cols}
    lw = sm & large
    look_l = rt.lookalike(small, lw) if lw else float("nan")
    pl = o["p_large_given_small"]["p"]
    o["lookalike_rate_large"] = look_l
    o["lookalike_lift_large"] = look_l / pl if pl and pl > 0 else float("nan")
    return o


def analysis(stage, eval_bounds, n_eval_windows, eval_scored, dry=False, out_dir=None):
    """stage 'read': the frozen read. stage 'dry': formation used as the stand-in evaluation (code-path check only)."""
    t_start = time.time()
    form = load_formation()
    top, ctrl = form["top"], form["ctrl"]
    code = pd.read_csv(D / "account_code.csv")
    # --------------------------------------------------- evaluation frame (first read of evaluation rows in 'read')
    if dry:
        ef = form["frame"]
        pe = rt.panel(ef, rt.FORMATION_WINDOWS, scored=eval_scored)
    else:
        ef = pq.read_table(D / "frame" / "weekly_evaluation.parquet",
                           filters=[("from", ">=", eval_bounds[0]), ("to", "<=", eval_bounds[1])]).to_pandas()
        assert ef["to"].max() <= CUT and ef["from"].min() >= eval_bounds[0]
        assert ef["from"].nunique() == n_eval_windows, ef["from"].nunique()
        pe = rt.panel(ef, n_eval_windows, scored=eval_scored)
    btc = btc_weekly(eval_bounds[0], eval_scored)
    t1 = run_t1(form, pe, code, btc)
    print(f"T1 {'(DRY, formation stand-in) ' if dry else ''}verdict: {t1['verdict']}  TOP {t1['primary']['top']:.3f} "
          f"(z {t1['primary']['z_top']:.2f})  CTRL {t1['primary']['ctrl']:.3f}  DIFF {t1['primary']['diff']:.3f} "
          f"(z {t1['primary']['z_diff']:.2f})", flush=True)
    t4 = run_t4(form, pe["accounts"], pe["mtm"], pe["cap"], None)
    save(out_dir, "t1.json", t1)
    save(out_dir, "t4.json", t4)
    # --------------------------------------------------- T2
    cfg = gmx_config()
    legs, unm, vol_all = t2_markets(top, cfg)
    smap = json.loads((PX / "symbol_map.json").read_text())
    px = Prices(smap)
    segs = ["pre", "formation"] + ([] if dry else ["evaluation"])
    listing = listing_times(segs, None)
    pos_pf = pd.concat([positions("pre", top), positions("formation", top)])
    pos_pf["market"] = pos_pf.market.str.lower()
    fl_f = fills("formation", top)
    fl_f["market"] = fl_f.market.str.lower()
    if dry:
        pos_pe, fl_e = pos_pf, fl_f
        seg_e = FORM
    else:
        pe_pos = positions("evaluation", top)
        pe_pos["market"] = pe_pos.market.str.lower()
        pos_pe = pd.concat([pos_pf, pe_pos])
        fl_e = fills("evaluation", top)
        fl_e["market"] = fl_e.market.str.lower()
        seg_e = EVAL
    rel = macro_releases()
    sigcache = {}
    rows, mk_f, mk_e = [], [], []
    tv = t1["top_eval_t"]
    for a in top:
        pa_f = pos_pf[pos_pf.account == a]
        fa_f = fl_f[fl_f.account == a]
        m_f = trader_t2(a, legs[a], pa_f, fa_f, FORM, px, sigcache, listing)
        unm_b = sum(lg["vshare"] for lg in legs[a] if not (lg["symbol"] and smap.get(lg["symbol"])))
        rec = {"account": a, "unmapped_volume_share": unm[a], "unmapped_t2_volume_share": unm_b, "eval_t": tv[a],
               "own_r_annual": t1["L2_top_r_annual"][a]}
        if m_f is None:
            rec["type"] = "NO_MAPPED_MARKET"
            rows.append(rec)
            continue
        coef = m_f.pop("_coef")
        rec.update(m_f)
        pa_e = pos_pe[pos_pe.account == a]
        fa_e = fl_e[fl_e.account == a]
        m_e = trader_t2(a, legs[a], pa_e, fa_e, seg_e, px, sigcache, listing, coef=coef)
        rec["r2_oos"] = m_e["r2_oos"] if m_e else float("nan")
        rec["eval_exposure"] = m_e is not None
        for tag, fa, store in (("form", fa_f, mk_f), ("eval", fa_e, mk_e)):
            mo = trader_markouts(a, legs[a], fa, px)
            if mo is not None:
                store.append(mo)
            tm = trader_timing(fa, rel)
            for k, v in tm.items():
                rec[f"{tag}_{k}"] = v
        rows.append(rec)
    tr = pd.DataFrame(rows)
    mkf = pd.concat(mk_f) if mk_f else pd.DataFrame()
    mke = pd.concat(mk_e) if mk_e else pd.DataFrame()
    catalog = t2_catalog(tr, mkf, mke)
    catalog["unmapped_volume_share_top100"] = float(tr.unmapped_t2_volume_share.mean())
    catalog["symbol_map"] = smap
    if out_dir:
        tr.to_csv(out_dir / "t2_traders.csv", index=False)
        save(out_dir, "t2_catalog.json", catalog)
    print(f"T2 types: {catalog['type_counts']}", flush=True)
    # --------------------------------------------------- T3
    t3 = run_t3(tr, legs, pos_pe, px, seg_e, eval_scored, t1, sigcache, listing)
    save(out_dir, "t3.json", t3)
    print("T3 verdicts:", {k: v["verdict"] for k, v in t3["families"].items()}, flush=True)
    summary = {"stage": stage, "t1_verdict": t1["verdict"], "seconds": time.time() - t_start}
    save(out_dir, "summary.json", summary)
    return t1, catalog, t3, t4


def t2_catalog(tr, mkf, mke):
    out = {"type_counts": tr["type"].value_counts().to_dict(), "n": int(len(tr))}
    out["type_share"] = {k: v / len(tr) for k, v in out["type_counts"].items()}
    per = {}
    for ty, g in tr.groupby("type"):
        accs = set(g.account)
        d = {"n": int(len(g)), "eval_t_mean": float(g.eval_t.mean()), "eval_t_median": float(g.eval_t.median()),
             "own_r_annual_median": float(g.own_r_annual.median())}
        for c in ("r2", "r2_oos", "two_sided_share", "hedged_share", "beta_abs", "ar1", "form_macro_lift",
                  "form_chi2_p"):
            if c in g:
                d[f"{c}_median"] = float(g[c].median()) if g[c].notna().any() else None
        if "best_rule" in g:
            d["best_rules"] = g.best_rule.dropna().value_counts().to_dict()
        for tag, mk in (("form", mkf), ("eval", mke)):
            if mk.empty:
                continue
            sub = mk[mk.trader.isin(accs)]
            for col in [c for c in mk.columns if c.startswith("mk_")] + ["oracle", "oracle_exec"]:
                d[f"{tag}_{col}"] = rc.group_markout(sub, col) if not sub.empty else None
            if not sub.empty:
                d[f"{tag}_oracle_increases"] = rc.group_markout(sub[sub.increase], "oracle")
        per[ty] = d
    out["per_type"] = per
    for tag, mk in (("form", mkf), ("eval", mke)):
        if not mk.empty:
            out[f"all_{tag}"] = {col: rc.group_markout(mk, col) for col in
                                 [c for c in mk.columns if c.startswith("mk_")] + ["oracle", "oracle_exec"]}
            out[f"all_{tag}"]["oracle_increases"] = rc.group_markout(mk[mk.increase], "oracle")
            if "mk_1m" in mk:
                one = mk[mk.symbol.isin(ONE_MIN)]
                out[f"all_{tag}"]["btc_eth_sol"] = {col: rc.group_markout(one, col) for col in
                                                    [c for c in mk.columns if c.startswith("mk_")] + ["oracle_exec"]}
    return out


def run_t3(tr, legs, pos_pe, px, seg_e, n_weeks, t1, sigcache, listing):
    fam_traders = {}
    typed = tr[tr.type.isin(set(rc.FAMILY.values()))]
    for fam, g in typed.groupby("type"):
        if len(g) >= 3:
            fam_traders[fam] = list(g.account)
    beta = tr[tr.type.isin(["BETA_LONG", "BETA_SHORT"])]
    out = {"families": {}, "rule_type_counts": typed.type.value_counts().to_dict()}

    def rule_legs(accts):
        L = []
        for a in accts:
            br = tr.loc[tr.account == a, "best_rule"].iloc[0]
            k = rc.RULES.index(br)
            for lg in legs[a]:
                bs = px.map.get(lg["symbol"]) if lg["symbol"] else None
                if not bs:
                    continue
                key = lg["market"]
                if key not in sigcache:
                    sigcache[key] = signals_for(px, bs, listing.get(key, np.inf))
                L.append((sigcache[key][k], bs))
        return L

    fams = {fam: rule_legs(acc) for fam, acc in fam_traders.items()}
    if len(beta):
        L = []
        for _, r in beta.iterrows():
            for lg in legs[r.account]:
                bs = px.map.get(lg["symbol"]) if lg["symbol"] else None
                if bs:
                    L.append((np.full(NH, 1.0 if r.type == "BETA_LONG" else -1.0), bs))
        fams["BETA"] = L
        fam_traders["BETA"] = list(beta.account)
    L = []
    for a in tr.account:
        pa = pos_pe[pos_pe.account == a]
        for lg in legs[a]:
            bs = px.map.get(lg["symbol"]) if lg["symbol"] else None
            if bs and not pa.empty:
                L.append((mirror_signal(pa, lg["market"], seg_e[0]), bs))
    fams["MIRROR"] = L
    fam_traders["MIRROR"] = list(tr.account)
    own = t1["L2_top_r_annual"]
    for fam, L in fams.items():
        ev = family_run(L, px, seg_e[0], n_weeks)
        fo = family_run(L, px, FORM[0], 52)
        one = [(s, b) for s, b in L if b in ONE_MIN]
        lab = {}
        if one:
            lab = {"legs": len(one), "latency_1h": family_run(one, px, seg_e[0], n_weeks),
                   "latency_1m": family_run(one, px, seg_e[0], n_weeks, one_minute=True)}
            for k in ("latency_1h", "latency_1m"):
                lab[k].pop("weekly_1x")
        fo.pop("weekly_1x")
        out["families"][fam] = {"traders": len(fam_traders[fam]), "evaluation": ev, "formation_in_sample": fo,
                                "label_btc_eth_sol": lab,
                                "trader_own_r_annual_mean": float(np.mean([own[a] for a in fam_traders[fam]])),
                                "trader_own_r_annual_median": float(np.median([own[a] for a in fam_traders[fam]]))}
    fams_run = list(out["families"])
    p = [stats.norm.sf(out["families"][f]["evaluation"]["nw_t_1x"])
         if not math.isnan(out["families"][f]["evaluation"]["nw_t_1x"]) else 1.0 for f in fams_run]
    adj = rc.holm_adjust(p) if p else []
    alpha = stats.norm.sf(rc.T_PASS)
    for f, pa in zip(fams_run, adj):
        e = out["families"][f]["evaluation"]
        e["p_one_sided"] = float(p[fams_run.index(f)])
        e["p_holm"] = float(pa)
        out["families"][f]["verdict"] = rc.t3_verdict(e["annual_1x"], e["annual_2x"], pa <= alpha)
        e["vs_cash_bp_day"] = e["bp_day_1x"] - rc.CASH_BP_DAY
        e["vs_stake_bp_day"] = e["bp_day_1x"] - rc.STAKE_BP_DAY
    out["holm_alpha_one_sided"] = float(alpha)
    return out


def save(out_dir, name, obj):
    if out_dir is None:
        return
    (out_dir / name).write_text(json.dumps(obj, indent=1, default=_js) + "\n")


def _js(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    return str(o)


def cmd_dryrun(_args):
    verify_inputs()
    out = Path("/projects/sandbox/tmp_revread/dry")
    out.mkdir(parents=True, exist_ok=True)
    analysis("dry", FORM, rt.FORMATION_WINDOWS, rt.EVAL_SCORED, dry=True, out_dir=out)


def cmd_read(_args):
    inputs = verify_inputs()
    if MARK.exists():
        raise SystemExit(f"REFUSE: {MARK} exists; the read runs once")
    RES.mkdir(parents=True, exist_ok=True)
    MARK.write_text(json.dumps({"started_utc": utc(time.time()), "prereg_sha256": inputs["prereg_sha256"]}) + "\n")
    px_man = [json.loads(x) for x in (PX / "manifest.jsonl").read_text().splitlines()]
    inputs["rev_px_requests"] = len(px_man)
    inputs["gmx_config"] = [r for r in px_man if r["key"].startswith("config_")]
    save(RES, "inputs.json", inputs)
    analysis("read", EVAL, rt.EVAL_WINDOWS, rt.EVAL_SCORED, dry=False, out_dir=RES)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "dryrun", "read"])
    a = ap.parse_args()
    {"fetch": cmd_fetch, "dryrun": cmd_dryrun, "read": cmd_read}[a.cmd](a)


if __name__ == "__main__":
    main()
