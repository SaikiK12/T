"""Fetch Wikipedia pageviews for lane x_attention_v1 (R863) into data/attention_wiki_20261223.

Predictor data only (no prices). Two public sources, both read live with a descriptive User-Agent, at most 2 requests
per second, backing off on HTTP 429/5xx:
  - MediaWiki action API (en.wikipedia.org/w/api.php): canonical title of each seed, its namespace-0 redirects (they
    carry the article's former titles after page moves), and the BTC/ETH langlinks;
  - Wikimedia REST pageviews API, per-article, all-access, agent 'user', daily, 2015-07-01..2026-09-30. No request
    reaches 2026-10-01.

Usage:
  python scripts/attention_fetch.py titles   # writes titles.json (resolved list, frozen into the PREREG by sha256)
  python scripts/attention_fetch.py views    # writes views_daily.csv.gz + raw/*.json.gz, resumable
  python scripts/attention_fetch.py manifest # writes docs/provenance/attention_wiki_20261223.json
"""
import gzip
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "attention_wiki_20261223"
RAW = OUT / "raw"
PROV = ROOT / "docs" / "provenance" / "attention_wiki_20261223.json"
UA = "KiroQuantLabResearch/1.0 (SaikiK12/T lane x_attention_v1; https://github.com/SaikiK12/T) python-requests"
START, END = "20150701", "20260930"  # END < 2026-10-01 (research/discovery/radar/denylist.csv rule, applied to all)
PV = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{project}/all-access/user/{article}/daily/"
      "{start}/{end}")
MW = "https://en.wikipedia.org/w/api.php"
# Coin -> English seed title. The coins are R800's e_longhist universe (BTC, ETH + 18 Binance spot alts).
SEEDS = {
    "BTC": "Bitcoin", "ETH": "Ethereum", "BNB": "Binance", "XRP": "XRP Ledger",
    "ADA": "Cardano (blockchain platform)", "DOGE": "Dogecoin", "TRX": "Tron (blockchain)",
    "LINK": "Chainlink (blockchain oracle)", "BCH": "Bitcoin Cash", "XLM": "Stellar (payment network)",
    "LTC": "Litecoin", "HBAR": "Hedera (distributed ledger)", "ETC": "Ethereum Classic", "ATOM": "Cosmos (network)",
    "ALGO": "Algorand", "VET": "VeChain", "XTZ": "Tezos", "NEO": "NEO (blockchain)", "ZEC": "Zcash",
    "DASH": "Dash (cryptocurrency)",
}
LANGS = ("de", "fr", "es", "ja", "ru", "zh")  # main other-language articles, BTC and ETH only (secondary measure)
MIN_GAP = 0.55  # seconds between requests to one host (< 2 per second)
_last = {}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url, params=None, host="x"):
    for attempt in range(6):
        wait = MIN_GAP - (time.time() - _last.get(host, 0.0))
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()
        try:
            r = requests.get(url, params=params, headers={"User-Agent": UA}, timeout=60)
        except requests.RequestException:
            time.sleep(2 ** attempt)
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(min(60, 2 ** (attempt + 1)))
            continue
        return r
    raise RuntimeError(f"giving up on {url}")


def titles():
    seeds = list(SEEDS.values())
    r = get(MW, {"action": "query", "format": "json", "redirects": 1, "titles": "|".join(seeds)}, "mw").json()
    norm = {x["from"]: x["to"] for x in r["query"].get("normalized", [])}
    redir = {x["from"]: x["to"] for x in r["query"].get("redirects", [])}
    exists = {p["title"] for p in r["query"]["pages"].values() if "missing" not in p}
    out = {"fetched_utc": now(), "user_agent": UA, "coins": {}}
    for coin, seed in SEEDS.items():
        t = redir.get(norm.get(seed, seed), norm.get(seed, seed))
        if t not in exists:
            out["coins"][coin] = {"seed": seed, "missing": True, "titles": {}}
            continue
        reds, cont = [], {}
        while True:
            q = {"action": "query", "format": "json", "titles": t, "prop": "redirects", "rdnamespace": 0,
                 "rdlimit": "max", "rdprop": "title", **cont}
            j = get(MW, q, "mw").json()
            for p in j["query"]["pages"].values():
                reds += [x["title"] for x in p.get("redirects", [])]
            if "continue" not in j:
                break
            cont = j["continue"]
        entry = {"seed": seed, "canonical": t, "titles": {"en.wikipedia": [t] + sorted(set(reds))}}
        if coin in ("BTC", "ETH"):
            j = get(MW, {"action": "query", "format": "json", "titles": t, "prop": "langlinks", "lllimit": "max"},
                    "mw").json()
            ll = {x["lang"]: x["*"] for p in j["query"]["pages"].values() for x in p.get("langlinks", [])}
            for lang in LANGS:
                if lang in ll:
                    entry["titles"][f"{lang}.wikipedia"] = [ll[lang]]
        out["coins"][coin] = entry
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "titles.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    n = sum(len(v) for c in out["coins"].values() for v in c["titles"].values())
    print(f"titles.json: {len(out['coins'])} coins, {n} (project, title) pairs")


def raw_name(project, title):
    h = hashlib.sha256(f"{project}|{title}".encode()).hexdigest()[:16]
    return RAW / f"{project.split('.')[0]}_{h}.json.gz"


def views():
    spec = json.loads((OUT / "titles.json").read_text())
    RAW.mkdir(parents=True, exist_ok=True)
    pairs = [(coin, proj, t) for coin, c in spec["coins"].items() for proj, ts in c["titles"].items() for t in ts]
    done = 0
    for coin, proj, t in pairs:
        f = raw_name(proj, t)
        if f.exists():
            continue
        url = PV.format(project=proj, article=quote(t.replace(" ", "_"), safe=""), start=START, end=END)
        r = get(url, host="pv")
        rec = {"coin": coin, "project": proj, "title": t, "url": url, "status": r.status_code, "fetched_utc": now(),
               "items": r.json().get("items", []) if r.status_code == 200 else []}
        assert all(x["timestamp"] < "2026100100" for x in rec["items"])
        with gzip.open(f, "wt") as fh:
            json.dump(rec, fh)
        done += 1
        if done % 50 == 0:
            print(f"{done} fetched ({now()})", flush=True)
    rows = []
    for coin, proj, t in pairs:
        rec = json.load(gzip.open(raw_name(proj, t), "rt"))
        for x in rec["items"]:
            rows.append(f"{coin},{proj},\"{t.replace(chr(34), chr(39))}\",{x['timestamp'][:8]},{x['views']}")
    with gzip.open(OUT / "views_daily.csv.gz", "wt") as fh:
        fh.write("coin,project,title,day,views\n" + "\n".join(rows) + "\n")
    print(f"views_daily.csv.gz: {len(rows)} rows from {len(pairs)} titles ({done} new requests)")


def second_source():
    f = OUT / "check" / "second_source_20240304.csv"
    if not f.exists():
        return None
    rows = [ln.split(",") for ln in f.read_text().splitlines()[1:] if ln]
    return {"source": "dumps.wikimedia.org/other/pageview_complete/2024/2024-03/pageviews-20240304-user.bz2",
            "day": "2024-03-04", "titles": len(rows), "exact_matches": sum(r[-1] == "0" for r in rows),
            "detail": "check/second_source_20240304.csv, check/README.txt"}


def manifest():
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    recs = [{"path": str(p.relative_to(OUT)), "bytes": p.stat().st_size,
             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
    comb = hashlib.sha256("".join(r["sha256"] for r in recs).encode()).hexdigest()
    spec = json.loads((OUT / "titles.json").read_text())
    statuses = {}
    for p in (OUT / "raw").glob("*.json.gz"):
        s = json.load(gzip.open(p, "rt"))["status"]
        statuses[str(s)] = statuses.get(str(s), 0) + 1
    PROV.write_text(json.dumps({
        "folder": "data/attention_wiki_20261223", "script": "scripts/attention_fetch.py", "recorded_utc": now(),
        "source": "Wikimedia REST pageviews API (per-article, all-access, agent user, daily) and the en.wikipedia "
                  "MediaWiki action API (canonical titles, namespace-0 redirects, langlinks)",
        "url_pattern": PV, "mediawiki_api": MW, "user_agent": UA, "days": f"{START}..{END}",
        "data_rule": "pageviews are not a venue series; every request ends 2026-09-30 (< 2026-10-01)",
        "titles_fetched_utc": spec["fetched_utc"], "http_status_counts": statuses,
        "coins_missing_article": [c for c, v in spec["coins"].items() if v.get("missing")],
        "revisions": "stated as not revised (campaign brief; not verified beyond one day): the 2024-03-04 counts served "
                     "by the API in 2026-12 equal the daily dump on 13/13 articles. Google Trends re-scales every "
                     "download (M092), these counts are absolute",
        "second_source": second_source(),
        "files": len(recs), "bytes": sum(r["bytes"] for r in recs), "combined_sha256": comb, "file_hashes": recs,
    }, indent=1) + "\n")
    print(f"provenance: {len(recs)} files, combined {comb[:12]}")


if __name__ == "__main__":
    {"titles": titles, "views": views, "manifest": manifest}[sys.argv[1]]()
