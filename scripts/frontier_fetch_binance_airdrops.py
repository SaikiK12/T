"""Fetch Binance HODLer Airdrops / Launchpool / Megadrop announcements and listing prices (FRONTIER probe, wave 2).

Descriptive only: no trade, no statistic that feeds a verdict. Writes data/frontier_binance_airdrops/:
  raw/list_<catalog>_<page>.json    CMS list pages (www.binance.com/bapi/composite/v1/public/cms/article/list/query)
  raw/article_<code>.json           CMS article detail (.../cms/article/detail/query?articleCode=)
  raw/klines/<SYM>-1d-<YYYY-MM>.zip data.binance.vision spot daily klines
  events.csv                        one row per airdrop announcement, parsed fields + day-1/day-7 closes

Resumable: files already on disk are not fetched again. Throttle: 1 request/s per host.
Usage: python scripts/frontier_fetch_binance_airdrops.py [--max-pages 60]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "frontier_binance_airdrops"
CMS = "https://www.binance.com/bapi/composite/v1/public/cms/article"
VISION = "https://data.binance.vision/data/spot/monthly/klines"
UA = {"User-Agent": "Mozilla/5.0 (research; T lab FRONTIER probe)"}
TITLE_RE = re.compile(r"HODLer Airdrops|Launchpool|Megadrop", re.I)
_last: dict[str, float] = {}


def get(url: str, host: str, timeout: int = 20) -> bytes:
    wait = (0.5 if host == "vision" else 1.0) - (time.time() - _last.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                _last[host] = time.time()
                return r.read()
        except urllib.error.HTTPError as e:  # type: ignore[attr-defined]
            _last[host] = time.time()
            if e.code == 404:
                raise
            if e.code == 429:
                time.sleep(10 * (attempt + 1))
                continue
            raise
        except Exception:
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"failed {url}")


def cached(path: Path, url: str, host: str) -> bytes | None:
    if path.exists():
        return path.read_bytes()
    try:
        b = get(url, host)
    except urllib.error.HTTPError as e:  # type: ignore[attr-defined]
        if e.code == 404:
            return None
        raise
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b)
    return b


def text_of(body: str) -> str:
    out: list[str] = []

    def walk(n):
        if isinstance(n, dict):
            if n.get("node") == "text" and "text" in n:
                out.append(n["text"])
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)

    try:
        walk(json.loads(body))
    except Exception:
        return re.sub(r"<[^>]+>", " ", body or "")
    return " ".join(out).replace("&nbsp;", " ")


NUM = r"([0-9][0-9,]*(?:\.[0-9]+)?)"


def parse_article(title: str, txt: str) -> dict:
    """Pure parser for one announcement's text (tested in tests/test_frontier_probes.py)."""
    sym = None
    m = re.search(r"\(([A-Z0-9]{2,15})\)", title)
    if m:
        sym = m.group(1)
    program = "hodler" if re.search(r"HODLer", title, re.I) else ("megadrop" if re.search(r"Megadrop", title, re.I) else "launchpool")
    rewards = None
    pct = None
    for pat in (
        r"HODLer Airdrops Token Rewards:\s*" + NUM + r"\s*([A-Z0-9]+)?\s*\(?([0-9.]+)?%?",
        r"Launchpool Token Rewards:\s*" + NUM + r"\s*([A-Z0-9]+)?\s*\(?([0-9.]+)?%?",
        r"Megadrop Token Rewards:\s*" + NUM + r"\s*([A-Z0-9]+)?\s*\(?([0-9.]+)?%?",
        r"Total (?:Token )?Rewards?:\s*" + NUM + r"\s*([A-Z0-9]+)?\s*\(?([0-9.]+)?%?",
    ):
        m = re.search(pat, txt, re.I)
        if m:
            rewards = float(m.group(1).replace(",", ""))
            if m.group(3):
                try:
                    pct = float(m.group(3))
                except ValueError:
                    pct = None
            break
    win = re.findall(r"(20[0-9]{2}-[0-9]{2}-[0-9]{2}) ?([0-9]{2}:[0-9]{2})? ?\(UTC\)", txt)
    listing = None
    m = re.search(r"(?:will (?:then )?list|open trading for)[^.]{0,160}?(20[0-9]{2}-[0-9]{2}-[0-9]{2}) ?([0-9]{2}:[0-9]{2})? ?\(UTC\)", txt, re.I)
    if m:
        listing = m.group(1)
    return {
        "symbol": sym,
        "program": program,
        "rewards_tokens": rewards,
        "rewards_pct_supply": pct,
        "first_utc_date": win[0][0] if win else None,
        "listing_date": listing,
        "eligible_jurisdiction_clause": int(bool(re.search(r"eligible jurisdiction", txt, re.I))),
        "mentions_france": int(bool(re.search(r"France", txt))),
    }


def parse_klines(text: str) -> dict[str, float]:
    """UTC date -> close from a data.binance.vision kline CSV (open time in ms, or in microseconds from 2025)."""
    rows: dict[str, float] = {}
    for line in text.splitlines():
        p = line.split(",")
        if not p[0].isdigit():
            continue
        t = int(p[0])
        t = t // 1000 if t > 10**14 else t  # 2025+ files are in microseconds
        d = dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).date().isoformat()
        rows[d] = float(p[4])
    return rows


def closes(sym: str, day: str) -> tuple[float | None, float | None, float | None]:
    """Binance spot SYMUSDT daily closes on listing day, day+6, day+29 (None when not listed / file missing)."""
    d0 = dt.date.fromisoformat(day)
    want = {0: d0, 6: d0 + dt.timedelta(days=6), 29: d0 + dt.timedelta(days=29)}
    rows: dict[str, float] = {}
    months = sorted({(w.year, w.month) for w in want.values()})
    for (y, mo) in months:
        name = f"{sym}USDT-1d-{y:04d}-{mo:02d}.zip"
        b = cached(OUT / "raw" / "klines" / name, f"{VISION}/{sym}USDT/1d/{name}", "vision")
        if not b:
            continue
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            rows.update(parse_klines(z.read(z.namelist()[0]).decode()))
    return tuple(rows.get(want[k].isoformat()) for k in (0, 6, 29))  # type: ignore[return-value]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-pages", type=int, default=60)
    ap.add_argument("--catalogs", default="48,128")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    arts: dict[str, dict] = {}
    for cat in a.catalogs.split(","):
        for page in range(1, a.max_pages + 1):
            p = OUT / "raw" / f"list_{cat}_{page}.json"
            try:
                b = cached(p, f"{CMS}/list/query?type=1&catalogId={cat}&pageNo={page}&pageSize=50", "binance")
            except RuntimeError as e:
                print("list fail (treated as end of catalog)", cat, page, e)
                break
            d = json.loads(b)
            got = [x for c in d["data"]["catalogs"] for x in c["articles"]]
            if not got:
                p.unlink()
                break
            for x in got:
                if TITLE_RE.search(x["title"]):
                    arts[x["code"]] = x
            if min(x["releaseDate"] for x in got) < 1546300800000:  # stop before 2019 (Launchpool began 2020-09)
                break
    rows = []
    for code, x in sorted(arts.items(), key=lambda kv: kv[1]["releaseDate"]):
        t = x["title"]
        if not re.search(r"Introducing|Airdrop Continues|Announced", t, re.I):
            continue
        try:
            b = cached(OUT / "raw" / f"article_{code}.json", f"{CMS}/detail/query?articleCode={code}", "binance")
        except RuntimeError as e:
            print("article fail", code, e)
            continue
        d = json.loads(b)["data"]
        txt = text_of(d.get("body") or "")
        r = parse_article(t, txt)
        r.update(code=code, title=t, release_utc=dt.datetime.fromtimestamp(x["releaseDate"] / 1000, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        day = r["listing_date"] or r["release_utc"][:10]
        r["price_day"] = day
        c0 = c6 = c29 = None
        if r["symbol"]:
            try:
                c0, c6, c29 = closes(r["symbol"], day)
            except Exception as e:  # noqa: BLE001
                print("price fail", r["symbol"], e)
        bnb0 = closes("BNB", day)[0]
        r.update(close_d0=c0, close_d6=c6, close_d29=c29, bnb_close_d0=bnb0)
        rows.append(r)
        print(r["release_utc"][:10], r["program"], r["symbol"], r["rewards_tokens"], c0, bnb0)
    cols = ["release_utc", "code", "program", "symbol", "rewards_tokens", "rewards_pct_supply", "first_utc_date", "listing_date",
            "price_day", "close_d0", "close_d6", "close_d29", "bnb_close_d0", "eligible_jurisdiction_clause", "mentions_france", "title"]
    with open(OUT / "events.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print("events", len(rows))


if __name__ == "__main__":
    main()
