"""Public NAV and return history of house vaults and LP tokens, cut at the last unreserved date (VAULTS unit, 2026-12-22).

Sources (public, no key, no order, no deposit):
- Hyperliquid HLP: POST https://api.hyperliquid.xyz/info {"type": "vaultDetails", "vaultAddress": HLP}; the
  `allTime` and `perpAllTime` portfolio windows (account value and pnl), the only windows that reach before the cut.
- Lighter LLP: GET https://mainnet.zklighter.elliot.ai/api/v1/account?by=index&value=281474976710654, pool_info's
  daily share prices and daily returns.
- LP tokens priced by DefiLlama's coins API (https://coins.llama.fi/chart/<chain:address>, daily, 365-point windows):
  Jupiter JLP, GMX v2 GM ETH-USDC and BTC-USDC, GMX v1 GLP, gTrade gDAI and gUSDC, MUX MLP.
- Second source for JLP: GeckoTerminal's daily OHLCV of the JLP/USDC pool (about six months served).

The cut: nothing at or after 2026-11-11 00:00 UTC is written or printed. R446 (HLP, LLP) and R447 (LLP) score days
from 2026-11-11 and R449 (JLP, GM ETH-USDC) from 2026-11-12, so 2026-11-10 is the last unreserved date for every
series here. Each raw answer is parsed in memory and cut; only the kept points are saved. The raw body's sha256 and
the number of dropped points are recorded, never their values. Fields that describe the vault today (APR, followers,
TVL, shares) are not saved either.

Writes data/vaults_20261222/ (gitignored; provenance in docs/provenance/vaults_20261222.json):
  hlp_alltime.csv, hlp_perp_alltime.csv      ts_ms, account_value, pnl
  hlp_meta.json                              static fields (name, leader, commission, children, flags)
  llp_share_prices.csv, llp_daily_returns.csv ts_ms, value
  llp_meta.json                              operator fee, status
  llama_<name>.csv                           ts_s, price
  gt_jlp_usdc.csv                            ts_s, open, high, low, close, volume_usd
  llama_hacks.json                           DefiLlama's hack list (https://api.llama.fi/hacks), dated before the cut
  fetch_log.json                             per source: url, fetched_utc, raw sha256, kept and dropped counts

usage: python scripts/fetch_vault_nav.py [--out data/vaults_20261222] [--only hlp llp llama gecko hacks]
"""
import argparse
import csv
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "vaults_20261222"

CUT_S = int(datetime(2026, 11, 11, tzinfo=timezone.utc).timestamp())   # first reserved instant (R446/R447 day 1)
CUT_MS = CUT_S * 1000

HL_INFO = "https://api.hyperliquid.xyz/info"
HLP = "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"
LIGHTER = "https://mainnet.zklighter.elliot.ai/api/v1"
LLP_INDEX = 281474976710654
LLAMA = "https://coins.llama.fi/chart/{key}?start={start}&span={span}&period=1d"
LLAMA_START = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp())
LLAMA_KEYS = {
    "jlp": "solana:27G8MtK7VtTcCHkpASjSDdkWWYfoqT6ggEuKidVJidD4",          # Jupiter JLP (R449's key)
    "gm_eth_usdc": "arbitrum:0x70d95587d40A2caf56bd97485aB3Eec10Bee6336",  # GMX v2 GM ETH/USD [WETH-USDC] (R449's)
    "gm_btc_usdc": "arbitrum:0x47c031236e19d024b42f8AE6780E44A573170703",  # GMX v2 GM BTC/USD [WBTC-USDC]
    "glp_arb": "arbitrum:0x4277f8F2c384827B5273592FF7CeBd9f2C1ac258",      # GMX v1 GLP (exploited 2025-07-09)
    "gdai_arb": "arbitrum:0xd85E038593d7A098614721EaE955EC2022B9B91B",     # gTrade gDAI vault share
    "gusdc_arb": "arbitrum:0xd3443ee1e91aF28e5FB858Fbd0D72A63bA8046E0",    # gTrade gUSDC vault share (2 decimals)
    "mlp_arb": "arbitrum:0x7CbaF5a14D953fF896E5B3312031515c858737C8",      # MUX MLP
}
GT_POOL = "6NUiVmsNjsi4AfsMsEiaezsaV9N4N1ZrD4jEnuWNRvyb"                     # GeckoTerminal JLP / USDC (Solana)
JLP_MINT = "27G8MtK7VtTcCHkpASjSDdkWWYfoqT6ggEuKidVJidD4"
UA = {"User-Agent": "paper-research-vaults/1.0", "Accept": "application/json"}
HLP_STATIC = ("name", "vaultAddress", "leader", "leaderCommission", "isClosed", "allowDeposits",
              "alwaysCloseOnWithdraw", "description")
_last_call = {}


def _throttle(host, gap=0.6):
    """At most about 2 requests a second per host."""
    wait = _last_call.get(host, 0) + gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _last_call[host] = time.time()


def fetch(url, body=None, tries=5, gap=0.6):
    """Raw bytes of a GET (or a JSON POST when `body` is given), with backoff on 429 and transient errors."""
    host = url.split("/")[2]
    for k in range(tries):
        _throttle(host, gap)
        data = json.dumps(body).encode() if body is not None else None
        headers = dict(UA, **({"Content-Type": "application/json"} if body is not None else {}))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or k == tries - 1:
                raise
            time.sleep(min(60, 5 * 2 ** k))
        except (urllib.error.URLError, TimeoutError):
            if k == tries - 1:
                raise
            time.sleep(min(60, 5 * 2 ** k))
    raise RuntimeError("unreachable")


def cut_pairs(pairs, cut, scale=1):
    """Keep [t, v] pairs with t * scale < cut; returns (kept, dropped count). The dropped values are never looked at."""
    kept = [p for p in pairs if int(p[0]) * scale < cut]
    return kept, len(pairs) - len(kept)


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def log_entry(url, raw, kept, dropped, **extra):
    return {"url": url, "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "raw_sha256": hashlib.sha256(raw).hexdigest(), "raw_bytes": len(raw), "kept": kept, "dropped": dropped,
            **extra}


def hlp_series(details, window):
    """Rows (ts_ms, account_value, pnl) of one portfolio window, cut at CUT_MS."""
    body = dict(details["portfolio"])[window]
    av, n_av = cut_pairs(body["accountValueHistory"], CUT_MS)
    pnl, n_pnl = cut_pairs(body["pnlHistory"], CUT_MS)
    pmap = {int(t): v for t, v in pnl}
    rows = [(int(t), v, pmap[int(t)]) for t, v in av if int(t) in pmap]
    return rows, n_av + n_pnl


def do_hlp(out, log):
    raw = fetch(HL_INFO, {"type": "vaultDetails", "vaultAddress": HLP})
    d = json.loads(raw)
    meta = {k: d.get(k) for k in HLP_STATIC}
    rel = d.get("relationship") or {}
    meta["relationship"] = rel.get("type")
    meta["children"] = (rel.get("data") or {}).get("childAddresses", [])
    (out / "hlp_meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    for window, name in (("allTime", "hlp_alltime.csv"), ("perpAllTime", "hlp_perp_alltime.csv")):
        rows, dropped = hlp_series(d, window)
        write_csv(out / name, ["ts_ms", "account_value", "pnl"], rows)
        log[f"hlp_{window}"] = log_entry(HL_INFO + " vaultDetails " + HLP, raw, len(rows), dropped, window=window)
    print(f"hlp: allTime {log['hlp_allTime']['kept']} kept / {log['hlp_allTime']['dropped']} dropped values; "
          f"perpAllTime {log['hlp_perpAllTime']['kept']} kept")


def do_llp(out, log):
    url = f"{LIGHTER}/account?by=index&value={LLP_INDEX}"
    raw = fetch(url)
    acc = json.loads(raw)["accounts"][0]
    pi = acc["pool_info"]

    def ms(t):
        t = int(t)
        return t if t > 10 ** 11 else t * 1000

    for field, name, col in (("share_prices", "llp_share_prices.csv", "share_price"),
                             ("daily_returns", "llp_daily_returns.csv", "daily_return")):
        pairs = [(ms(x["timestamp"]), x[col]) for x in pi.get(field) or []]
        kept, dropped = cut_pairs(sorted(pairs), CUT_MS)
        write_csv(out / name, ["ts_ms", col], kept)
        log[f"llp_{field}"] = log_entry(url, raw, len(kept), dropped)
    (out / "llp_meta.json").write_text(json.dumps(
        {"name": acc.get("name"), "account_index": LLP_INDEX,
         **{k: pi.get(k) for k in ("operator_fee", "status", "min_operator_share_rate")}}, indent=1) + "\n")
    print(f"llp: share prices {log['llp_share_prices']['kept']} kept / {log['llp_share_prices']['dropped']} dropped")


def do_llama(out, log):
    for name, key in LLAMA_KEYS.items():
        pts, raws, start = {}, [], LLAMA_START
        while start < CUT_S:
            url = LLAMA.format(key=key, start=start, span=365)
            raw = fetch(url)
            raws.append(raw)
            c = (json.loads(raw).get("coins") or {}).get(key) or {}
            for p in c.get("prices") or []:
                pts[int(p["timestamp"])] = p["price"]
            start += 365 * 86400
        kept, dropped = cut_pairs(sorted(pts.items()), CUT_S)
        write_csv(out / f"llama_{name}.csv", ["ts_s", "price"], kept)
        h = hashlib.sha256(b"".join(raws))
        log[f"llama_{name}"] = {**log_entry(LLAMA.format(key=key, start="<window>", span=365), b"".join(raws),
                                            len(kept), dropped), "raw_sha256": h.hexdigest(), "windows": len(raws),
                                "symbol": c.get("symbol"), "decimals": c.get("decimals")}
        print(f"llama {name}: {len(kept)} kept / {dropped} dropped, symbol {c.get('symbol')}")


def do_gecko(out, log):
    url = (f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{GT_POOL}/ohlcv/day?aggregate=1&limit=1000"
           f"&before_timestamp={CUT_S}&currency=usd&token={JLP_MINT}")
    raw = fetch(url, gap=2.5)
    rows = json.loads(raw)["data"]["attributes"]["ohlcv_list"]
    kept = sorted([r for r in rows if int(r[0]) < CUT_S])
    write_csv(out / "gt_jlp_usdc.csv", ["ts_s", "open", "high", "low", "close", "volume_usd"], kept)
    log["gecko_jlp_usdc"] = log_entry(url, raw, len(kept), len(rows) - len(kept))
    print(f"gecko jlp/usdc: {len(kept)} kept / {len(rows) - len(kept)} dropped")


def do_hacks(out, log):
    """DefiLlama's dated hack list (https://api.llama.fi/hacks), entries dated before the cut, for the blowup table."""
    url = "https://api.llama.fi/hacks"
    raw = fetch(url)
    rows = json.loads(raw)
    kept = sorted([x for x in rows if (x.get("date") or 0) < CUT_S], key=lambda x: x["date"])
    (out / "llama_hacks.json").write_text(json.dumps(kept, indent=0) + "\n")
    log["llama_hacks"] = log_entry(url, raw, len(kept), len(rows) - len(kept))
    print(f"hacks: {len(kept)} kept / {len(rows) - len(kept)} dropped")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--only", nargs="*", default=["hlp", "llp", "llama", "gecko", "hacks"])
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    logp = out / "fetch_log.json"
    log = json.loads(logp.read_text()) if logp.exists() else {}
    log["cut_utc"] = datetime.fromtimestamp(CUT_S, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for name, fn in (("hlp", do_hlp), ("llp", do_llp), ("llama", do_llama), ("gecko", do_gecko), ("hacks", do_hacks)):
        if name in a.only:
            try:
                fn(out, log)
            except Exception as e:      # noqa: BLE001 - one source must not stop the others
                log[f"{name}_error"] = f"{type(e).__name__}: {e}"
                print(f"{name}: FAILED {type(e).__name__}: {e}")
    logp.write_text(json.dumps(log, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
