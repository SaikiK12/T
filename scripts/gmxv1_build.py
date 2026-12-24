"""DYN2V1 (2026-12-24): decode GMX v1 Arbitrum position events and build the weekly account panel and cohorts.

Reads only data/gmxv1_20261224 (written by scripts/gmxv1_fetch.py, every block < 2023-08-01) and Binance USD-M 1h
closes before 2023-08-01 (pool klines_1h for BTC and ETH, read with t >= 2021-08-01 and t < 2023-08-01 at read time;
data/gmxv1_20261224/klines for LINK and UNI). No 2020 row and no row at or after 2026-10-01 is read.

No outcome statistic: this script builds inputs (panel, top-1% membership, the TID cohort return series of
lab/revdyn.cohort_returns). It computes no style weight, no regression on expert returns and no policy return.

  python scripts/gmxv1_build.py decode      # decoded/position_changes.parquet (+ block timestamps)
  python scripts/gmxv1_build.py panel       # panel/weekly_accounts.parquet, panel/weeks.parquet
  python scripts/gmxv1_build.py cohorts     # cohorts/top1pct_membership.parquet, cohorts/tid_cohort_returns.parquet
  python scripts/gmxv1_build.py checks      # checks/*.json (realisedPnl match, receipts, timestamps, holding label)
"""
import gzip
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import gmxv1 as g1  # noqa: E402
from lab import rev3data as r3  # noqa: E402
from lab import revdyn as rd  # noqa: E402
import gmxv1_fetch as fx  # noqa: E402

OUT = fx.OUT
E30 = float(g1.E30)
END_S = fx.END_S
START_MS, END_MS = 1627776000 * 1000, END_S * 1000       # 2021-08-01 .. 2023-08-01 (exclusive)
TOKENS = {"0x82af49447d8a07e3bd95bd0d56f35241523fbab1": ("WETH", "ETHUSDT"),
          "0x2f2a2543b76a4166549f7aab2e75bef0aefc5b0f": ("WBTC", "BTCUSDT"),
          "0xf97f4df75117a78c1a5a0dbb814af92458539fb4": ("LINK", "LINKUSDT"),
          "0xfa7f8980b0f1e64a2062791cc3b0871572f1f7f0": ("UNI", "UNIUSDT")}
BINANCE_ZIP = "https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{m}.zip"


def _raw(path):
    return json.loads(gzip.decompress((OUT / path).read_bytes()))["result"]


def cmd_decode():
    tm = fx.topic_maps()
    pages = fx.done_pages()
    b = fx.bounds()
    cur = b["start_block"]
    for f, t, _, _ in pages:
        assert f == cur
        cur = t + 1
    assert cur == b["end_block"], ("logs not complete", cur, b["end_block"])
    rows, n_logs, by_topic = [], 0, {}
    for _, _, n, path in pages:
        for lg in _raw(path):
            n_logs += 1
            assert lg["address"].lower() == g1.VAULT and int(lg["blockNumber"], 16) < b["end_block"]
            t0 = lg["topics"][0].lower()
            by_topic[t0] = by_topic.get(t0, 0) + 1
            r = g1.decode_log(lg, tm)
            assert r is not None, t0
            rows.append(r)
    rows.sort(key=lambda r: (r["block"], r["log_index"]))
    ch, orphans = g1.pair_changes(rows)
    n_state = sum(1 for r in rows if r["event"] in ("UpdatePosition", "ClosePosition"))
    n_head = sum(1 for r in rows if r["event"] in ("IncreasePosition", "DecreasePosition"))
    df = pd.DataFrame(ch)
    u = lambda c: df[c].astype(object).map(lambda x: np.nan if x is None or (isinstance(x, float) and np.isnan(x))
                                           else int(x) / E30).astype(float)
    out = pd.DataFrame({
        "account": df["account"], "key": df["key"], "index_token": df["indexToken"],
        "collateral_token": df["collateralToken"], "is_long": df["isLong"].astype(bool), "kind": df["kind"],
        "size_delta": u("sizeDelta"), "collateral_delta": u("collateralDelta"), "fee": u("fee"), "price": u("price"),
        "after_size": u("after_size"), "after_collateral": u("after_collateral"),
        "after_avg_price": u("after_averagePrice"),
        "after_entry_rate": df["after_entryFundingRate"].astype(float),
        "realised_cum": u("after_realisedPnl"), "block": df["block"].astype(np.int64),
        "log_index": df["log_index"].astype(np.int64), "tx": df["tx"], "tx_index": df["tx_index"].astype(np.int64)})
    out["liq_size"] = np.where(out.kind == "liquidation", out.size_delta, np.nan)
    out["liq_collateral"] = np.where(out.kind == "liquidation", out.collateral_delta, np.nan)
    gb, gt = grid()
    out["timestamp"] = g1.interp_ts(out.block.values, gb, gt)
    out["ts_method"] = "interpolated"
    exact = exact_blocks()
    hit = out.block.isin(exact.keys())
    out.loc[hit, "timestamp"] = out.loc[hit, "block"].map(exact).astype(np.int64)
    out.loc[hit, "ts_method"] = "exact"
    assert (out.timestamp < END_S).all()
    # week by block number against the exact first block of every boundary (boundaries.json), not by timestamp
    gw = g1.v1_grid(GRID_FROM, END_S)
    bb = boundary_blocks(gw)
    out["week"] = g1.week_of_block(out.block.values, bb)
    assert (out.block.values >= json.loads((OUT / "boundaries.json").read_text())[str(GRID_FROM)]).all()
    week_ts = np.searchsorted(gw["from"].values, out.timestamp.values, side="right") - 1
    changed = int((week_ts != out.week.values).sum())
    lo = gw["from"].values[out.week.values]
    hi = gw["to"].values[out.week.values] - 1
    interp = (out.ts_method == "interpolated").values
    clamp = interp & ((out.timestamp.values < lo) | (out.timestamp.values > hi))
    out.loc[clamp, "timestamp"] = np.clip(out.timestamp.values[clamp], lo[clamp], hi[clamp])
    out.loc[clamp, "ts_method"] = "interpolated_clamped_to_exact_week"
    exact_ok = ~interp
    assert ((out.timestamp.values[exact_ok] >= lo[exact_ok]) & (out.timestamp.values[exact_ok] <= hi[exact_ok])).all()
    (OUT / "decoded").mkdir(exist_ok=True)
    out.to_parquet(OUT / "decoded" / "position_changes.parquet", index=False)
    names = {t: tm[t][0] for t in by_topic}
    info = {"pages": len(pages), "logs": n_logs, "by_event": {names[t]: n for t, n in by_topic.items()},
            "topics_seen": sorted(by_topic), "changes": len(out), "by_kind": out.kind.value_counts().to_dict(),
            "head_events": n_head, "state_events": n_state, "unpaired_heads": len(orphans),
            "accounts": int(out.account.nunique()), "keys": int(out.key.nunique()),
            "index_tokens": out.index_token.value_counts().to_dict(),
            "collateral_tokens": out.collateral_token.value_counts().to_dict(),
            "first_ts": int(out.timestamp.min()), "last_ts": int(out.timestamp.max()),
            "week_assignment": "by block number against the exact first block of each week boundary",
            "events_changed_week_vs_interpolated_ts": changed, "events_changed_week_share": changed / len(out),
            "timestamps_clamped_into_exact_week": int(clamp.sum()),
            "rows_exact_ts": int((out.ts_method == "exact").sum())}
    (OUT / "decoded" / "decode_summary.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


GRID_FROM = 1630368000          # 2021-08-31T00:00Z: week 0 = the R933-aligned week of the first event by block number
                                # (first event block 227,178 >= 226,911, the first block at 2021-08-31T00:00Z)


def boundary_blocks(gw):
    """Exact first block at or after the start of weeks 1..n-1 and at END_S (scripts/gmxv1_fetch.py boundaries)."""
    d = {int(k): v for k, v in json.loads((OUT / "boundaries.json").read_text()).items()}
    want = list(gw["from"].values[1:]) + [END_S]
    assert set(int(t) for t in want) <= set(d), "boundaries.json incomplete: run scripts/gmxv1_fetch.py boundaries"
    ex = exact_blocks()
    for t, b in d.items():
        assert ex[b] >= t and (b - 1 not in ex or ex[b - 1] < t), (t, b)
    return np.array([d[int(t)] for t in want], dtype=np.int64)


def _block_files():
    out = {}
    for p in (OUT / "raw" / "blocks").glob("b*.json.gz"):
        r = json.loads(gzip.decompress(p.read_bytes()))["result"]
        out[int(r["number"], 16)] = int(r["timestamp"], 16)
    return out


def grid():
    b = fx.bounds()
    allb = _block_files()
    gb = np.array(sorted(n for n in fx.grid_blocks(b)))
    missing = [n for n in gb if n not in allb]
    assert not missing, f"{len(missing)} grid blocks missing: run scripts/gmxv1_fetch.py tsgrid"
    return gb, np.array([allb[n] for n in gb])


def exact_blocks():
    """Every block with an exact timestamp fetched (bounds search, grid, samples)."""
    return _block_files()


# ---------------------------------------------------------------- prices
def load_closes():
    """{symbol: Series close indexed by bar end second}: the close of the 1h bar opening at T - 1h marks T."""
    out = {}
    for s in ("BTCUSDT", "ETHUSDT"):
        t = pq.read_table(ROOT / "data" / "klines_1h" / f"{s}.parquet", columns=["t", "close"],
                          filters=[("t", ">=", START_MS), ("t", "<", END_MS)]).to_pandas()
        out[s] = pd.Series(t.close.values, index=(t.t.values // 1000 + 3600)).sort_index()
    for s in ("LINKUSDT", "UNIUSDT"):
        parts = []
        for p in sorted((OUT / "klines" / s).glob("*.zip")):
            with zipfile.ZipFile(p) as z:
                raw = z.read(z.namelist()[0]).decode()
            lines = [x for x in raw.splitlines() if x and x[0].isdigit()]
            k = pd.read_csv(io.StringIO("\n".join(lines)), header=None, usecols=[0, 4], names=["t", "close"])
            parts.append(k[(k.t >= START_MS) & (k.t < END_MS)])
        k = pd.concat(parts)
        out[s] = pd.Series(k.close.values, index=(k.t.values // 1000 + 3600)).sort_index()
    return out


# ---------------------------------------------------------------- panel
def cum_rate_lookup(c):
    """Per collateral token: blocks and cumulative borrowing rates observed in UpdatePosition after an increase or a
    partial decrease (the Vault resets entryFundingRate to cumulativeFundingRates[token] there)."""
    m = c.kind.isin(["increase", "decrease"])
    out = {}
    for tok, g in c[m].groupby("collateral_token"):
        g = g.sort_values(["block", "log_index"])
        out[tok] = (g.block.values, np.maximum.accumulate(g.after_entry_rate.values))
    return out


def rate_at(lookup, tok, blocks, side="right"):
    """Last observed cumulative rate at blocks <= b (side right) or < b (side left: the state at a boundary block)."""
    t, r = lookup[tok]
    i = np.searchsorted(t, blocks, side=side) - 1
    return np.where(i >= 0, r[np.clip(i, 0, None)], 0.0)


def cmd_panel():
    c = pq.read_table(OUT / "decoded" / "position_changes.parquet").to_pandas()
    c = c.sort_values(["block", "log_index"]).reset_index(drop=True)
    c = g1.reconstruct(c)
    look = cum_rate_lookup(c)
    liq = c.kind == "liquidation"
    for tok in c.loc[liq, "collateral_token"].unique():
        m = liq & (c.collateral_token == tok)
        cum = rate_at(look, tok, c.loc[m, "block"].values)
        borrow = c.loc[m, "liq_size"] * np.maximum(cum - c.loc[m, "before_entry_rate"], 0) / g1.FUNDING_PRECISION
        c.loc[m, "fee_exact"] = np.minimum(c.loc[m, "liq_size"] * 0.001 + borrow, c.loc[m, "liq_collateral"])
    grid_w = g1.v1_grid(GRID_FROM, END_S)
    bounds = np.append(grid_w["from"].values, END_S)
    d0 = json.loads((OUT / "boundaries.json").read_text())[str(GRID_FROM)]
    bblk = np.concatenate([[d0], boundary_blocks(grid_w)])                       # boundary k -> its first block
    assert (c.week == g1.week_of_block(c.block.values, bblk[1:-1])).all() and (c.week >= 0).all()
    c["max_size"] = c.groupby(["key", "pos_seq"]).after_size.transform("max")
    c["volume"] = np.where(c.kind == "liquidation", 0.0, c.size_delta)
    c["win"] = c.is_close & (c.kind != "liquidation") & (c.realised_cum > 0)   # position's realised price pnl
    c["loss"] = c.is_close & ~c.win
    # capital: cumulative deposits - withdrawals per account (v2 netCapital analogue); max over the week incl. start
    c["cap_flow"] = c.deposit - c.withdrawal
    c["net_cap_after"] = c.groupby("account").cap_flow.cumsum()
    closes = load_closes()
    sym = c.index_token.map(lambda a: TOKENS[a][1])
    assert sym.notna().all(), set(c.index_token) - set(TOKENS)
    # open state of every key at each boundary: the last change at or before T
    c["next_block"] = c.groupby("key").block.shift(-1).fillna(np.inf)
    st = c[c.after_size > 0].copy()
    # the state after a change at block b marks boundary k when b < first block of k <= the key's next change block
    st["b_from"] = np.searchsorted(bblk, st.block.values, side="right")
    st["b_to"] = np.searchsorted(bblk, st.next_block.values, side="right")
    st = st[st.b_to > st.b_from]
    rep = np.repeat(st.index.values, (st.b_to - st.b_from).values)
    bi = np.concatenate([np.arange(a, z) for a, z in zip(st.b_from.values, st.b_to.values)]) if len(st) else []
    U = c.loc[rep, ["account", "key", "index_token", "collateral_token", "is_long", "after_size",
                    "after_collateral", "after_avg_price", "after_entry_rate"]].reset_index(drop=True)
    U["bi"] = bi
    U["T"] = bounds[U.bi.values]
    U["sym"] = U.index_token.map(lambda a: TOKENS[a][1])
    U["mark"] = np.nan
    for s, ser in closes.items():
        m = U.sym == s
        U.loc[m, "mark"] = ser.reindex(U.loc[m, "T"].values).values
    assert U.mark.notna().all(), U[U.mark.isna()].head()
    U["upnl"] = g1.unrealized(U.after_size, U.after_avg_price, U.mark, U.is_long)
    cum = np.zeros(len(U))
    for tok in U.collateral_token.unique():
        m = (U.collateral_token == tok).values
        cum[m] = rate_at(look, tok, bblk[U.loc[m, "bi"].values], side="left")
    U["ufee"] = U.after_size * np.maximum(cum - U.after_entry_rate, 0) / g1.FUNDING_PRECISION
    U["u"] = np.maximum(U.upnl - U.ufee, -U.after_collateral)
    Ua = U.groupby(["account", "bi"]).u.sum()
    # weekly aggregation (flows by the week of the change)
    p = c.groupby(["account", "week"]).agg(q_realized=("q", "sum"), cost=("fee_exact", "sum"),
                                           volume=("volume", "sum"), closed=("is_close", "sum"),
                                           wins=("win", "sum"), losses=("loss", "sum"),
                                           max_cap_in=("net_cap_after", "max"),
                                           net_capital=("net_cap_after", "last")).reset_index()
    cl = c[c.is_close].groupby(["account", "week"]).max_size.sum()
    p = p.set_index(["account", "week"])
    p["sum_max_size"] = cl.reindex(p.index).fillna(0.0)
    p = p.reset_index()
    # accounts with an open position at a week's start but no change in that week also get a row
    held = Ua.reset_index().rename(columns={"bi": "week"})          # boundary index bi = start of week bi
    held = held[held.week < len(grid_w)]
    extra = held.merge(p[["account", "week"]], how="left", indicator=True)
    extra = extra[extra._merge == "left_only"][["account", "week"]]
    p = pd.concat([p, extra.assign(q_realized=0.0, cost=0.0, volume=0.0, closed=0, wins=0, losses=0,
                                   max_cap_in=np.nan, net_capital=np.nan, sum_max_size=0.0)], ignore_index=True)
    p = p.sort_values(["account", "week"]).reset_index(drop=True)
    p["net_capital"] = p.groupby("account").net_capital.ffill().fillna(0.0)
    prev_net = p.groupby("account").net_capital.shift(1).fillna(0.0)
    p["max_capital"] = np.fmax(p.max_cap_in.fillna(-np.inf), prev_net)
    p["max_capital"] = np.where(np.isfinite(p.max_capital), p.max_capital, 0.0)
    p = p.drop(columns="max_cap_in")
    p["funding_received"] = 0.0
    key_s = pd.MultiIndex.from_arrays([p.account, p.week])
    p["u_start"] = Ua.reindex(key_s).fillna(0.0).values
    p["u_end"] = Ua.reindex(pd.MultiIndex.from_arrays([p.account, p.week + 1])).fillna(0.0).values
    p["closed"] = p.closed.astype(np.int64)
    p["wins"] = p.wins.astype(np.int64)
    p["losses"] = p.losses.astype(np.int64)
    p["mtm_pnl"] = p.q_realized + p.u_end - p.u_start
    p["active"] = (p.volume > 0) | (p.closed > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        p["ret_on_max_capital"] = np.where(p.max_capital >= 1.0, p.mtm_pnl / p.max_capital, np.nan)
    grid_w["segment"] = "v1"
    p = p.merge(grid_w[["week", "from", "segment", "days"]], on="week", how="left")
    cols = ["account", "week", "from", "q_realized", "cost", "funding_received", "volume", "closed", "wins", "losses",
            "max_capital", "net_capital", "sum_max_size", "u_start", "u_end", "mtm_pnl", "active",
            "ret_on_max_capital", "segment", "days"]
    (OUT / "panel").mkdir(exist_ok=True)
    p[cols].to_parquet(OUT / "panel" / "weekly_accounts.parquet", index=False)
    grid_w.to_parquet(OUT / "panel" / "weeks.parquet", index=False)
    c.to_parquet(OUT / "decoded" / "position_changes_accounting.parquet", index=False)
    info = {"rows": len(p), "accounts": int(p.account.nunique()), "weeks": len(grid_w),
            "first_week_from": int(grid_w["from"].iloc[0]), "last_week_to": int(grid_w["to"].iloc[-1]),
            "boundary_marks": len(U), "rows_without_change": len(extra),
            "symbols": {s: int((sym == s).sum()) for s in closes}}
    (OUT / "panel" / "panel_summary.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


def cmd_cohorts():
    grid_w = pd.read_parquet(OUT / "panel" / "weeks.parquet")
    p = pq.read_table(OUT / "panel" / "weekly_accounts.parquet",
                      columns=["account", "week", "mtm_pnl", "volume", "ret_on_max_capital"]).to_pandas()
    n = len(grid_w)
    tot = p.groupby("account").volume.sum()
    accounts = np.sort(tot[tot >= r3.UNIVERSE_MIN_VOLUME].index.values)      # as scripts/rev3_data._matrices
    q = p[p.account.isin(set(accounts))]
    mtm, vol = r3.dense(q, accounts, "mtm_pnl", n), r3.dense(q, accounts, "volume", n)
    top, usize = r3.top_sets(r3.trailing_sum(mtm, r3.TRAIL), r3.trailing_sum(vol, r3.TRAIL), accounts,
                             range(r3.TRAIL - 1, n))
    ti, tw = np.where(top)
    (OUT / "cohorts").mkdir(exist_ok=True)
    pd.DataFrame({"account": accounts[ti], "week": tw, "from": grid_w["from"].values[tw]}).to_parquet(
        OUT / "cohorts" / "top1pct_membership.parquet", index=False)
    pd.DataFrame({"week": np.arange(n), "universe_size": usize, "top_size": top.sum(axis=0)}).to_parquet(
        OUT / "cohorts" / "universe.parquet", index=False)
    # R933's TID input (scripts/rev3_fwd.cohort_inputs_from): ret = accounts x weeks return on max capital
    allacc = np.sort(p.account.unique())
    ret = np.full((len(allacc), n), np.nan)
    ii = pd.Index(allacc).get_indexer(p.account)
    ret[ii, p.week.values] = p.ret_on_max_capital.astype(float).values
    idx = pd.Index(allacc)
    members = {int(w): idx.get_indexer(accounts[np.where(top[:, w])[0]]) for w in range(n) if top[:, w].any()}
    coh = rd.cohort_returns(members, ret, range(1, n + 1))
    rows = []
    for t, r in sorted(coh.items()):
        for j, k in enumerate(range(t - 26, t)):
            if 0 <= k < n:
                rows.append((t, k, r[j]))
    cr = pd.DataFrame(rows, columns=["decision_week", "week", "cohort_ret"])
    cr["cohort_week"] = cr.decision_week - 1
    cr.to_parquet(OUT / "cohorts" / "tid_cohort_returns.parquet", index=False)
    info = {"ranked_accounts": len(accounts), "weeks_ranked": int((usize > 0).sum()),
            "first_ranked_week": int(r3.TRAIL - 1), "membership_rows": len(ti), "members_distinct": int(len(set(ti))),
            "decision_weeks": len(coh), "cohort_return_rows": len(cr),
            "universe_size_median": float(np.median(usize[r3.TRAIL - 1:])),
            "top_size_median": float(np.median(top.sum(axis=0)[r3.TRAIL - 1:]))}
    (OUT / "cohorts" / "cohorts_summary.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


def cmd_checks():
    """(a) realisedPnl vs reconstruction, state identities; (b) receipts; timestamps vs exact; (d) holding label.
    Counts and match shares only: no outcome statistic."""
    c = pq.read_table(OUT / "decoded" / "position_changes_accounting.parquet").to_pandas()
    res = {}
    dec = c[c.kind.isin(["decrease", "close"])]
    tol = np.maximum(0.01, 1e-6 * dec.size_delta)
    diff = (dec.realised - dec.recon).abs()
    ok = diff <= tol
    zero_minprofit = (~ok) & (dec.realised == 0) & (dec.recon > 0)
    res["a_realised_vs_recon"] = {"decreases_and_closes": len(dec), "match_share": float(ok.mean()),
                                  "mismatch": int((~ok).sum()),
                                  "mismatch_profit_zeroed_min_profit_rule": int(zero_minprofit.sum()),
                                  "mismatch_other": int(((~ok) & ~zero_minprofit).sum()),
                                  "tolerance": "max(0.01 USD, 1e-6 x sizeDelta)"}
    inc = c[c.kind == "increase"]
    e_inc = (inc.before_collateral + inc.collateral_delta - inc.fee - inc.after_collateral).abs() <= 1e-6 * np.maximum(
        inc.after_size, 1)
    e_size = ((inc.before_size + inc.size_delta - inc.after_size).abs() <= 1e-9 * np.maximum(inc.after_size, 1))
    part = c[c.kind == "decrease"]
    e_dsize = ((part.before_size - part.size_delta - part.after_size).abs() <= 1e-9 * np.maximum(part.before_size, 1))
    res["state_identities"] = {"increase_collateral_share": float(e_inc.mean()), "increase_size_share":
                               float(e_size.mean()), "decrease_size_share": float(e_dsize.mean())}
    # (b) receipts: the 20 sampled changes' logs decoded from eth_getTransactionReceipt
    tm = fx.topic_maps()
    pick = pd.read_json(OUT / "checks" / "receipt_sample.json", orient="records")
    good = 0
    for _, r in pick.iterrows():
        rc = _raw(f"receipts/{r.tx}.json.gz") if False else json.loads(
            gzip.decompress((OUT / "raw" / "receipts" / f"{r.tx}.json.gz").read_bytes()))["result"]
        logs = [g1.decode_log(lg, tm) for lg in rc["logs"] if lg["address"].lower() == g1.VAULT and lg["topics"]]
        logs = [x for x in logs if x is not None and x["log_index"] == int(r.log_index)]
        row = c[(c.tx == r.tx) & (c.log_index == r.log_index)].iloc[0]
        if logs and int(rc["blockNumber"], 16) == row.block and rc["status"] == "0x1":
            x = logs[0]
            same = (x["account"] == row.account and abs(int(x.get("sizeDelta", x.get("size", 0))) / E30 -
                                                        row.size_delta) < 1e-9 * max(row.size_delta, 1)
                    and abs(int(x.get("price", x.get("markPrice", 0))) / E30 - row.price) < 1e-9 * row.price)
            good += bool(same)
    res["b_receipts"] = {"sampled": len(pick), "equal": good}
    # timestamps: interpolation vs exact on the 120 sampled event blocks
    gb, gt = grid()
    ex = exact_blocks()
    smp = json.loads((OUT / "checks" / "ts_sample_blocks.json").read_text())
    err = g1.interp_ts(smp, gb, gt) - np.array([ex[b] for b in smp])
    a = np.abs(err)
    res["timestamps"] = {"method": "interpolated between exact grid blocks; exact where a block was fetched",
                         "grid_blocks": len(gb), "sample": len(smp), "abs_err_median_s": float(np.median(a)),
                         "abs_err_p90_s": float(np.percentile(a, 90)), "abs_err_max_s": float(a.max()),
                         "share_within_600s": float((a <= 600).mean()), "share_within_3600s": float((a <= 3600).mean()),
                         "rows_exact": int((c.ts_method == "exact").sum()), "rows": len(c)}
    # (d) holding label on the cohort: median holding time (open -> close/liquidation of a position) < 1 hour
    mem = pd.read_parquet(OUT / "cohorts" / "top1pct_membership.parquet")
    pos = c.groupby(["key", "pos_seq"]).agg(account=("account", "first"), t0=("timestamp", "first"),
                                            t1=("timestamp", "last"), closed=("is_close", "max"))
    pos = pos[pos.closed]
    pos["hold_s"] = pos.t1 - pos.t0
    med = pos.groupby("account").hold_s.median()
    coh = med.reindex(mem.account.unique())
    res["d_holding_label"] = {"cohort_accounts": int(len(coh)), "with_closed_positions": int(coh.notna().sum()),
                              "median_hold_under_1h": int((coh < 3600).sum()),
                              "share_under_1h": float((coh < 3600).mean()),
                              "all_accounts_share_under_1h": float((med < 3600).mean()), "filtered_on": False}
    (OUT / "checks").mkdir(exist_ok=True)
    (OUT / "checks" / "checks.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def cmd_provenance():
    import hashlib
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != ".throttle" and not p.name.endswith(".tmp"))
    h = hashlib.sha256()
    per_dir, total = {}, 0
    for p in files:
        rel = str(p.relative_to(OUT))
        d = hashlib.sha256(p.read_bytes()).hexdigest()
        h.update(f"{rel} {d}\n".encode())
        top = rel.split("/")[0] if "/" in rel else "."
        n, b = per_dir.get(top, (0, 0))
        per_dir[top] = (n + 1, b + p.stat().st_size)
        total += p.stat().st_size
    man = [json.loads(x) for x in (OUT / "manifest.jsonl").read_text().splitlines()]
    rec = {"folder": "data/gmxv1_20261224", "unit": "DYN2V1",
           "status": "COMPLETE for Arbitrum: weeks assigned by block number against the exact first block of every "
                     "week boundary (boundaries.json); within-week timestamps interpolated (sample median error "
                     "1,281 s), used only for within-week fields such as holding time",
           "source": "GMX v1 Vault 0x489ee077994B6658eAfA855C308275EAd8097C4A on Arbitrum One, eth_getLogs and "
                     "eth_getBlockByNumber / eth_getTransactionReceipt on the keyless public RPC "
                     "https://arb1.arbitrum.io/rpc; Vault.sol from github.com/gmx-io/gmx-contracts (commit "
                     "65e62b62aade, 2021-09-22, the deployed event set, and master); Binance USD-M 1h monthly zips "
                     "(data.binance.vision, .CHECKSUM verified) for LINKUSDT and UNIUSDT; pool klines_1h for BTC/ETH",
           "scripts": ["scripts/gmxv1_fetch.py", "scripts/gmxv1_build.py", "lab/gmxv1.py"],
           "bounds": fx.bounds(), "requests_in_manifest": len(man),
           "requests_by_method": pd.Series([m.get("method") for m in man]).value_counts().to_dict(),
           "http_429": sum(1 for m in man if m.get("status") == 429),
           "range_errors_halved": sum(1 for m in man if m.get("method") == "eth_getLogs" and m.get("error")),
           "data_cut": "every block < 116911531 (first block at 2023-08-01T00:00:00Z); Binance rows read with "
                       "t >= 2021-08-01 and t < 2023-08-01 at read time: no 2020 row (gate-1 holdout), no row at or "
                       "after 2026-10-01",
           "recorded_utc": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"), "files": len(files),
           "bytes": total, "combined_sha256": h.hexdigest(),
           "combined_rule": "sha256 over lines '<relative path> <sha256 of file>\\n' in sorted path order",
           "subfolders": {k: {"files": n, "bytes": b} for k, (n, b) in sorted(per_dir.items())},
           "decode": json.loads((OUT / "decoded" / "decode_summary.json").read_text()),
           "panel": json.loads((OUT / "panel" / "panel_summary.json").read_text()),
           "cohorts": json.loads((OUT / "cohorts" / "cohorts_summary.json").read_text()),
           "checks": json.loads((OUT / "checks" / "checks.json").read_text())}
    p = ROOT / "docs" / "provenance" / "gmxv1_20261224.json"
    p.write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({k: rec[k] for k in ("files", "bytes", "combined_sha256", "requests_in_manifest")}))


if __name__ == "__main__":
    {"decode": cmd_decode, "panel": cmd_panel, "cohorts": cmd_cohorts, "checks": cmd_checks,
     "provenance": cmd_provenance}[sys.argv[1]](*sys.argv[2:])
