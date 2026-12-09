"""The accounting asset of every Pendle market in the census, read on chain (docs/methods/pendle_pt.md, GE2).

A frame step: it reads fixed contract fields at the latest block, never a price, rate or balance.
- market.readTokens() -> (SY, PT, YT);
- SY.assetInfo() -> (assetType, assetAddress, assetDecimals); assetType 0 is a token, 1 an LP;
- the asset's symbol() and name() (string or bytes32 return);
- SY.yieldToken() and its symbol: the token a holder actually receives when SY is redeemed. Its market price, not the
  accounting unit, values a PT at maturity: the xUSD SY still reported 1.266 USDC per xUSD on 2026-12-09, after
  xUSD fell to about 0.05.
For listed markets the API's `accountingAsset` is kept beside the on-chain one, as a check of the method.

Usage: python scripts/pendle_accounting_assets.py --census data/pendle_census/census_YYYYMMDD.csv
       --lists data/pendle_census/lists_YYYYMMDD.json --out data/pendle_census/accounting_YYYYMMDD.csv
"""
import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RPC = "https://eth.drpc.org"
SEL = {"readTokens": "0x2c8ce6bc", "assetInfo": "0xa40bee50", "yieldToken": "0x76d5de85", "symbol": "0x95d89b41",
       "name": "0x06fdde03"}
COLS = ["market", "listed", "sy", "pt", "yt", "asset_type", "asset", "asset_decimals", "asset_symbol", "asset_name",
        "yield_token", "yield_symbol", "api_accounting", "api_match", "error"]


def rpc_call(to, data, tries=4, pause=0.3):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                       "params": [{"to": to, "data": data}, "latest"]}).encode()
    delay = 3.0
    for _ in range(tries):
        try:
            req = urllib.request.Request(RPC, data=body, headers={"content-type": "application/json",
                                                                   "User-Agent": "lab-research/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                out = json.loads(r.read())
            time.sleep(pause)
            if "error" in out:
                return None, str(out["error"])[:120]
            return out.get("result"), ""
        except (urllib.error.URLError, OSError, ValueError) as e:
            err = str(e)[:120]
        time.sleep(delay)
        delay *= 2
    return None, err


def words(hexstr):
    h = (hexstr or "0x")[2:]
    return [h[i:i + 64] for i in range(0, len(h), 64)]


def word_addr(w):
    return "0x" + w[-40:].lower()


def decode_string(hexstr):
    """ABI string, or a bytes32 right-padded with zeros (older tokens)."""
    w = words(hexstr)
    if not w:
        return ""
    try:
        if len(w) >= 3 and int(w[0], 16) == 32:
            n = int(w[1], 16)
            raw = bytes.fromhex("".join(w[2:]))[:n]
        else:
            raw = bytes.fromhex(w[0]).rstrip(b"\x00")
        return raw.decode("utf-8", "replace").strip("\x00").strip()
    except ValueError:
        return ""


def one(market, call=rpc_call):
    row = {"market": market, "error": ""}
    res, err = call(market, SEL["readTokens"])
    w = words(res)
    if len(w) < 3:
        row["error"] = "readTokens: " + (err or "short")
        return row
    row["sy"], row["pt"], row["yt"] = (word_addr(x) for x in w[:3])
    res, err = call(row["sy"], SEL["assetInfo"])
    w = words(res)
    if len(w) < 3:
        row["error"] = "assetInfo: " + (err or "short")
        return row
    row["asset_type"], row["asset"], row["asset_decimals"] = int(w[0], 16), word_addr(w[1]), int(w[2], 16)
    for k in ("symbol", "name"):
        res, _ = call(row["asset"], SEL[k])
        row["asset_" + k] = decode_string(res)
    res, _ = call(row["sy"], SEL["yieldToken"])
    w = words(res)
    row["yield_token"] = word_addr(w[0]) if w else ""
    if row["yield_token"]:
        res, _ = call(row["yield_token"], SEL["symbol"])
        row["yield_symbol"] = decode_string(res)
    return row


def run(census, lists, out, pause=0.3, call=None):
    meta = {m["address"].lower(): m for k in lists for m in lists[k]}
    rows = list(csv.DictReader(open(census)))
    call = call or (lambda to, data: rpc_call(to, data, pause=pause))
    done = []
    for i, r in enumerate(rows):
        x = one(r["market"], call)
        m = meta.get(r["market"])
        x["listed"] = "yes" if m else "no"
        x["api_accounting"] = (m.get("accountingAsset") or "").split("-")[-1].lower() if m else ""
        x["api_match"] = ("yes" if x["api_accounting"] == x.get("asset", "") else "no") if m else ""
        done.append(x)
        if i % 50 == 0:
            print(f"{i}/{len(rows)} {r['market']} {x.get('asset_symbol', '')} {x['error']}", flush=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(done)
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--census", type=Path, required=True)
    ap.add_argument("--lists", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pause", type=float, default=0.3)
    a = ap.parse_args(argv)
    done = run(a.census, json.load(open(a.lists)), a.out, a.pause)
    listed = [d for d in done if d["listed"] == "yes"]
    print(f"{a.out}: {len(done)} markets; errors {sum(1 for d in done if d['error'])}; listed whose on-chain asset "
          f"matches the API's accountingAsset: {sum(1 for d in listed if d['api_match'] == 'yes')} of {len(listed)}")


if __name__ == "__main__":
    sys.exit(main())
