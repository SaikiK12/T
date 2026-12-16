"""R561 input: OKX copy-trading public data for every lead trader in the lab's held OKX snapshots (10-19..10-26,
experiments/copylead_data/snapshots/okx/). Public GET endpoints, no key (rate limit 5 requests per 2 s per IP,
okx.com/docs-v5 "GET / Lead trader ranks", read 2026-12-16). OKX keeps only rolling windows (90 days of daily pnl,
3 months of closed lead positions), so the pull is saved under experiments/copylead_data/okx_leads/{day}/ and
committed. Prints counts only. Nicknames and portrait links of leads and copiers are not stored.

  leads.csv     uniqueCode, in_1026 (listed on 10-26), status (alive | gone: code 59269 or 59243), error code
  pnl.csv       public-pnl lastDays=3: beginTs, pnl (accumulated), pnlRatio (accumulated), realizedPnl, unrealizedPnlChange
  weekly.csv    public-weekly-pnl: beginTs, pnl, pnlRatio (per week)
  stats.csv     public-stats lastDays=3: winRatio, profitDays, lossDays, curCopyTraderPnl, avgSubPosNotional, investAmt
  subpos.csv    public-subpositions-history (all pages up to MAX_PAGES): instId, posSide, mgnMode, lever, openAvgPx,
                openTime, closeAvgPx, closeTime, subPos, margin, pnl, pnlRatio, subPosId; truncated flag in leads.csv
  current.csv   public-current-subpositions: instId, posSide, lever, openAvgPx, openTime, subPos, margin, subPosId
  copiers.csv   public-copy-traders limit 100: copyTotalPnl, copyTraderNumChg, beginCopyTime, pnl (per listed copier)

usage: python experiments/okx_leads_v1/fetch.py
"""
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SNAP = ROOT / "experiments" / "copylead_data" / "snapshots" / "okx"
DAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")
OUT = ROOT / "experiments" / "copylead_data" / "okx_leads" / DAY
API = "https://www.okx.com/api/v5/copytrading/"
MAX_PAGES = 60
GAP = 0.45                                   # seconds between calls: about 2.2 a second, under 5 per 2 s


def get(path, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(API + path, headers={"User-Agent": "Mozilla/5.0 lab-paper/1"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read())
            time.sleep(GAP)
            if d.get("code") == "50011":         # rate limited: back off and retry
                time.sleep(2 ** (i + 1))
                continue
            return d
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(2 ** (i + 1))
    raise RuntimeError(f"rate limited: {path}")


def main():
    OUT.mkdir(parents=True, exist_ok=False)
    codes = {}
    for f in sorted(SNAP.glob("*.csv.gz")):
        for c in pd.read_csv(f, dtype={"uniqueCode": str}).uniqueCode:
            codes.setdefault(c, set()).add(f.name[:10])
    leads, pnl, weekly, stats, subpos, current, copiers = [], [], [], [], [], [], []
    for i, (c, days) in enumerate(sorted(codes.items())):
        if i % 20 == 0:
            print(f"progress {i}/{len(codes)}", flush=True)
        q = f"instType=SWAP&uniqueCode={c}"
        d = get(f"public-pnl?{q}&lastDays=3")
        row = {"uniqueCode": c, "in_1026": "2026-10-26" in days, "n_snapshots": len(days), "code": d.get("code")}
        if d.get("code") != "0":
            leads.append(row | {"status": "gone", "truncated": None, "pages": 0})
            continue
        pnl += [{"uniqueCode": c, **x} for x in d["data"]]
        weekly += [{"uniqueCode": c, **x} for x in get(f"public-weekly-pnl?{q}").get("data") or []]
        stats += [{"uniqueCode": c, **x} for x in get(f"public-stats?{q}&lastDays=3").get("data") or []]
        cur = get(f"public-current-subpositions?{q}&limit=100").get("data") or []
        current += [{"uniqueCode": c, **{k: x.get(k) for k in ("instId", "posSide", "mgnMode", "lever", "openAvgPx",
                                                              "openTime", "subPos", "margin", "subPosId")}} for x in cur]
        cp = (get(f"public-copy-traders?{q}&limit=100").get("data") or [{}])[0]
        base = {"uniqueCode": c, "copyTotalPnl": cp.get("copyTotalPnl"), "copyTraderNumChg": cp.get("copyTraderNumChg")}
        lst = cp.get("copyTraders") or []
        copiers += [base | {"beginCopyTime": x.get("beginCopyTime"), "pnl": x.get("pnl")} for x in lst] or [base]
        after, pages, truncated = "", 0, False
        while True:
            h = get(f"public-subpositions-history?{q}&limit=100" + (f"&after={after}" if after else "")).get("data") or []
            pages += 1
            subpos += [{"uniqueCode": c, **{k: x.get(k) for k in ("instId", "posSide", "mgnMode", "lever", "openAvgPx",
                                                                 "openTime", "closeAvgPx", "closeTime", "subPos", "margin",
                                                                 "pnl", "pnlRatio", "subPosId")}} for x in h]
            if len(h) < 100:
                break
            if pages >= MAX_PAGES:
                truncated = True
                break
            after = h[-1]["subPosId"]
        leads.append(row | {"status": "alive", "truncated": truncated, "pages": pages})
    for name, rows in (("leads", leads), ("pnl", pnl), ("weekly", weekly), ("stats", stats), ("subpos", subpos),
                       ("current", current), ("copiers", copiers)):
        pd.DataFrame(rows).to_csv(OUT / f"{name}.csv.gz", index=False, lineterminator="\n",
                                  compression={"method": "gzip", "mtime": 0})
    lf = pd.DataFrame(leads)
    print(f"leads {len(lf)}: alive {(lf.status == 'alive').sum()}, gone {(lf.status == 'gone').sum()}, "
          f"listed 10-26 {lf.in_1026.sum()}, truncated {lf.truncated.fillna(False).astype(bool).sum()}; rows pnl {len(pnl)}, "
          f"subpos {len(subpos)}, current {len(current)}, copiers {len(copiers)} -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
