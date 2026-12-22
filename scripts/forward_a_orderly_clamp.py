"""Forward paper lane a_orderly_clamp_fwd (R620, ORDERLYFWD 2026-12-22): long Orderly / short Extended, clamp gap.

Orderly pulls a contract's funding toward its 0.01%/8h interest term only within cap_ir (0.01% on most coins), where
Extended and Pacifica pull within the usual 0.05%. A negative premium therefore passes through to an Orderly long while
the Extended short stays pinned at the floor (research/discovery/radar/2026-12-22b.md). This runner holds the frozen
rule of experiments/a_orderly_clamp_fwd/PREREG.md: a fixed basket (basket.csv), equal notional, paper long Orderly and
short Extended from the day after the freeze to the read, a coin exits only when a leg delists. Pacifica is a
secondary short leg: reported, never deciding.

P&L per coin-day = settled funding the short receives minus what the long pays (fraction of one leg's notional, re-based
daily), summed over the UTC day (a 00:00 settlement belongs to the day before). Costs = taker on both legs at entry and
exit plus the $1,000 book walks measured at the freeze (entry/, by `snapshot-entry`) and at the read (exit); a
leg-side without a usable $1,000 book costs NO_BOOK_BP. Test: one-sided, alpha 0.05, on the basket's daily net (the
daily gap minus the round trip spread over the look's days), standard error inflated by the AR(1) design effect.

Self-contained on purpose: a frozen runner imports no module that may evolve (only lab.prereg, frozen by many lanes).
Public endpoints only: no key, no order, no money.

usage:
  python scripts/forward_a_orderly_clamp.py power              # pre-freeze power and forecast arithmetic
  python scripts/forward_a_orderly_clamp.py snapshot-entry     # once, right after the freeze: specs, books, walks
  python scripts/forward_a_orderly_clamp.py read --look 90     # on or after the look's read date, once (also 180)
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

LANE = ROOT / "experiments" / "a_orderly_clamp_fwd"
PREREG = LANE / "PREREG.md"
BASKET = LANE / "basket.csv"
ENTRY = LANE / "entry"
RESULTS = LANE / "results"
HISTORY = LANE / "in_sample" / "history_orderly_extended.json"   # copy of the radar file (sha256 in the PREREG)

FREEZE_DAY = "2026-12-22"
ENTRY_DAY = "2026-12-23"          # the first scored coin-day (the day after the freeze)
LOOKS = (90, 180)                 # scored coin-days per look; the 90-day look decides
LONG = "orderly"
SHORTS = ("extended", "pacifica")  # extended decides; pacifica is reported, not deciding
TAKER_BP = {"orderly": 5.0, "extended": 3.5, "pacifica": 4.0}   # scripts/radar.py FEE (venue fee pages, 2026-12-22)
NO_BOOK_BP = 21.0                 # a leg-side without a usable $1k book: taker + walk (R524's read, radar NO_BOOK_COST_BP)
WALK_USD = 1000.0
BOOK_LEVELS = 50                  # levels kept per side in entry/books.json
KILL_CAP_IR = 0.00025             # Orderly cap_ir at or above 0.025%: the narrow clamp is gone on that coin
MIN_COINS = 3                     # a basket day needs at least 3 coins with both legs settled (radar basket_gaps)
CRIT = 1.6448536269514715         # one-sided alpha 0.05, normal (lab.power.critical(0.05, 1))
CASH_BP = 1.13                    # 3-month T-bill, bp/day (campaign UNIT_RULES section 4)
BAR_BP = 1.52                     # the stake's bar, bp/day (docs/reviews/yields_20261203.md)
LEVERAGES = (1, 3)                # return on the stake = net x L / 2 (both legs are funded)
DAY_MS = 86_400_000

ORDERLY = "https://api-evm.orderly.org/v1/"
EXTENDED = "https://api.starknet.extended.exchange/api/v1/"
PACIFICA = "https://api.pacifica.fi/api/v1/"
HOST_GAP = {"api.pacifica.fi": 3.0}  # Pacifica answered HTTP 429 at 2 and 0.67 requests a second (radar, 2026-12-22)


class Refused(Exception):
    """A snapshot or read asked for out of turn: before its date, a second time, or out of order."""


# ---------------------------------------------------------------- dates
def look_dates(look):
    """(last scored day, read date) of a look: `look` coin-days from ENTRY_DAY. The last day's 00:00 settlement is
    stamped the next day, so the read opens on the following UTC day."""
    if look not in LOOKS:
        raise Refused(f"look must be one of {LOOKS}, not {look!r}")
    end = date.fromisoformat(ENTRY_DAY) + timedelta(days=look - 1)
    return end.isoformat(), (end + timedelta(days=1)).isoformat()


def check_read_allowed(look, today, results=RESULTS):
    """The look's last scored day, or Refused: before the read date, already read, look 180 before look 90, or after a
    look that ended the lane (kill rule)."""
    end, read_day = look_dates(look)
    if today < read_day:
        raise Refused(f"look {look} reads on or after {read_day} (window {ENTRY_DAY}..{end}); today is {today}")
    if (results / f"look_{look}.json").exists():
        raise Refused(f"look {look} already read: {results / f'look_{look}.json'}")
    if look == 180:
        first = results / "look_90.json"
        if not first.exists():
            raise Refused("look 180 needs look 90 first")
        if json.loads(first.read_text()).get("verdict") == "KILLED":
            raise Refused("the lane ended at look 90 (kill rule): no look 180")
    return end


def utc_today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def ms_of(day):
    return int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)


def day_of(t_ms):
    """The UTC day a settlement at t_ms covers (a 00:00 settlement belongs to the day before)."""
    return datetime.fromtimestamp((int(t_ms) - 1) / 1000, timezone.utc).strftime("%Y-%m-%d")


def _minute(t_ms):
    """Settlement stamps to the minute (Extended and Pacifica stamp a settlement 0.6-2 s after the hour)."""
    return int(round(int(t_ms) / 60_000.0) * 60_000)


# ---------------------------------------------------------------- HTTP (throttled per host, retried, no cache)
class Http:
    def __init__(self, min_gap=0.5, timeout=20):
        self.min_gap, self.timeout, self.last, self.calls = min_gap, timeout, {}, {}

    def get(self, url, body=None, tries=4):
        host = urllib.parse.urlsplit(url).netloc
        err = None
        for i in range(tries):
            wait = self.last.get(host, 0.0) + HOST_GAP.get(host, self.min_gap) - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self.last[host] = time.monotonic()
            self.calls[host] = self.calls.get(host, 0) + 1
            hdr = {"User-Agent": "lab-orderlyfwd/1.0", "Accept": "application/json"}
            if body is not None:
                hdr["Content-Type"] = "application/json"
            data = json.dumps(body).encode() if body is not None else None
            try:
                with urllib.request.urlopen(urllib.request.Request(url, data, hdr), timeout=self.timeout) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                err = RuntimeError(f"HTTP {e.code} on {url[:140]}")
                if e.code in (400, 401, 403, 404, 451):
                    raise err
                time.sleep(10 * (i + 1) if e.code == 429 else 2 ** i)
            except (OSError, ValueError) as e:
                err = RuntimeError(f"{type(e).__name__} on {url[:140]}: {str(e)[:120]}")
                time.sleep(2 ** i)
        raise err


# ---------------------------------------------------------------- venue parsers (pure; fixtures in the tests)
def orderly_parse_info(d):
    return {x["symbol"]: x for x in d["data"]["rows"]}


def orderly_parse_funding(d):
    return sorted({(int(x["funding_rate_timestamp"]), float(x["funding_rate"])) for x in d["data"]["rows"]})


def orderly_parse_book(d):
    b = d["data"]
    return ([(float(x["price"]), float(x["quantity"])) for x in b["asks"]],
            [(float(x["price"]), float(x["quantity"])) for x in b["bids"]])


def extended_parse_markets(d):
    return {m["name"]: m for m in d["data"]}


def extended_parse_funding(d):
    return sorted({(_minute(x["T"]), float(x["f"])) for x in d.get("data") or []})


def extended_parse_book(d):
    b = d["data"]
    return ([(float(x["price"]), float(x["qty"])) for x in b["ask"]],
            [(float(x["price"]), float(x["qty"])) for x in b["bid"]])


def pacifica_parse_info(d):
    return {x["symbol"]: x for x in d["data"] if x.get("instrument_type") == "perpetual"}


def pacifica_parse_funding(d):
    """The row stamped at the hour carries the rate settled then ('funding_rate'; 'next_funding_rate' is the estimate)."""
    return sorted({(_minute(x["created_at"]), float(x["funding_rate"])) for x in d.get("data") or []})


def pacifica_parse_book(d):
    bids, asks = d["data"]["l"]
    return [(float(x["p"]), float(x["a"])) for x in asks], [(float(x["p"]), float(x["a"])) for x in bids]


def listed(venue, spec):
    """A leg is listed while its market is in the venue's list and trading."""
    if not spec:
        return False
    if venue == "orderly":
        return spec.get("status") == "ACTIVE"
    if venue == "extended":
        return spec.get("status") == "ACTIVE"
    return True                                       # Pacifica lists only live markets


# ---------------------------------------------------------------- fetchers (network)
def fetch_specs(http):
    return {"orderly": orderly_parse_info(http.get(ORDERLY + "public/info")),
            "extended": extended_parse_markets(http.get(EXTENDED + "info/markets")),
            "pacifica": pacifica_parse_info(http.get(PACIFICA + "info"))}


def orderly_funding(http, sym, start_ms, end_ms):
    rows = []
    for page in range(1, 41):
        got = orderly_parse_funding(http.get(ORDERLY + f"public/funding_rate_history?symbol={sym}&start_t={start_ms}"
                                             f"&end_t={end_ms}&page={page}&size=500"))
        rows += got
        if len(got) < 500:
            break
    return sorted({(t, r) for t, r in rows if start_ms <= t <= end_ms})


def extended_funding(http, sym, start_ms, end_ms, chunk_days=30):
    rows, a = [], start_ms
    while a <= end_ms:
        b = min(end_ms, a + chunk_days * DAY_MS)
        rows += extended_parse_funding(http.get(EXTENDED + f"info/{sym}/funding?startTime={a}&endTime={b}"))
        a = b + 1
    return sorted({(t, r) for t, r in rows if start_ms <= t <= end_ms})


def pacifica_funding(http, sym, start_ms, end_ms):
    """Newest first, 1,000 rows a page, 'next_cursor' pages back until start_ms."""
    rows, cursor = [], ""
    for _ in range(60):
        d = http.get(PACIFICA + f"funding_rate/history?symbol={sym}&limit=1000" + (f"&cursor={cursor}" if cursor else ""))
        got = pacifica_parse_funding(d)
        rows += got
        cursor = d.get("next_cursor") or ""
        if not got or not d.get("has_more") or not cursor or min(t for t, _ in got) <= start_ms:
            break
    return sorted({(t, r) for t, r in rows if start_ms <= t <= end_ms})


FUNDING = {"orderly": orderly_funding, "extended": extended_funding, "pacifica": pacifica_funding}


def fetch_book(http, venue, sym):
    if venue == "orderly":
        return orderly_parse_book(http.get(ORDERLY + "public/query", {"type": "orderbook", "symbol": sym}))
    if venue == "extended":
        return extended_parse_book(http.get(EXTENDED + f"info/markets/{sym}/orderbook"))
    return pacifica_parse_book(http.get(PACIFICA + f"book?symbol={sym}"))


# ---------------------------------------------------------------- money arithmetic (known-answer tests)
def walk_book(levels, mid, side, usd=WALK_USD):
    """Cost in bp against the mid of a market order of `usd` walking [(price, base size), ...]. NaN when thinner."""
    levels = sorted(levels, key=lambda x: x[0], reverse=(side == "sell"))
    left, cost_q, qty = usd, 0.0, 0.0
    for px, sz in levels:
        take = min(left, px * sz)
        qty += take / px
        cost_q += take
        left -= take
        if left <= 1e-9:
            break
    if left > 1e-9 or qty <= 0 or not mid:
        return math.nan
    avg = cost_q / qty
    return (avg / mid - 1.0) * 1e4 if side == "buy" else (1.0 - avg / mid) * 1e4


def leg_walk(asks, bids, side, usd=WALK_USD):
    """$1k walk of one leg-side in bp against the book's mid ('buy' walks the asks), None without a usable book."""
    if not asks or not bids:
        return None
    mid = (min(p for p, _ in asks) + max(p for p, _ in bids)) / 2.0
    w = walk_book(asks if side == "buy" else bids, mid, side, usd)
    return None if math.isnan(w) else w


def leg_side_bp(venue, walk):
    """Taker plus the $1k walk of one leg-side, or NO_BOOK_BP when there was no usable book."""
    return NO_BOOK_BP if walk is None else TAKER_BP[venue] + walk


def daily_funding(settlements, first_day, last_day):
    """{day: summed rate (fraction of notional, + = longs pay)} for days in [first_day, last_day]."""
    out = {}
    for t, r in settlements:
        d = day_of(t)
        if first_day <= d <= last_day:
            out[d] = out.get(d, 0.0) + float(r)
    return out


def prev_day(day):
    return (date.fromisoformat(day) - timedelta(days=1)).isoformat()


def coin_exit(days_long, days_short, last_day, listed_long, listed_short):
    """(last scored day, reason). A coin is held to last_day unless a leg delisted: its market is gone from the venue's
    list (or not trading) at the read, or the leg has no settlement on the window's last two days. A delisted coin's
    last scored day is the last day both legs settled (None if never)."""
    tail = {last_day, prev_day(last_day)}
    gone = [v for v, ok, days in (("long", listed_long, days_long), ("short", listed_short, days_short))
            if not ok or not (set(days) & tail)]
    if not gone:
        return last_day, "held"
    common = sorted(set(days_long) & set(days_short))
    return (common[-1] if common else None), "delisted: " + "+".join(gone)


def coin_gaps(daily_long, daily_short, last):
    """{day: (short - long) funding in bp of one leg's notional} on days both legs settled, up to `last`."""
    if last is None:
        return {}
    return {d: (daily_short[d] - x) * 1e4 for d, x in sorted(daily_long.items()) if d in daily_short and d <= last}


def basket_daily(gaps_by_coin, min_coins=MIN_COINS):
    """{day: (equal-weight mean gap over coins with both legs that day, coins)}; days with fewer coins are left out."""
    by_day = {}
    for g in gaps_by_coin.values():
        for d, x in g.items():
            by_day.setdefault(d, []).append(x)
    return {d: (sum(v) / len(v), len(v)) for d, v in sorted(by_day.items()) if len(v) >= min_coins}


def lag1(xs):
    m = sum(xs) / len(xs)
    den = sum((x - m) ** 2 for x in xs)
    return sum((a - m) * (b - m) for a, b in zip(xs, xs[1:])) / den if den else 0.0


def ar1_deff(phi, n):
    """Variance inflation of a mean of n AR(1) values (exact finite n), as lab.power.ar1_design_effect."""
    return 1.0 + 2.0 * sum((1.0 - k / n) * phi ** k for k in range(1, int(n)))


def look_stats(daily, cost_bp, look, mult=1.0):
    """One-sided test on the basket's daily net: mean daily gap minus mult x the round trip spread over the look's
    days; se = sd / sqrt(n) x sqrt(AR(1) design effect), phi = lag-1 autocorrelation floored at 0."""
    n = len(daily)
    if n < 2:
        return {"n_days": n, "t": None, "pass": False}
    mean = sum(daily) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in daily) / (n - 1))
    phi = lag1(daily)
    deff = ar1_deff(max(phi, 0.0), n)
    se = sd / math.sqrt(n) * math.sqrt(deff)
    cost_day = mult * cost_bp / look
    net = mean - cost_day
    t = net / se if se > 0 else (math.inf if net > 0 else -math.inf)
    out = {"n_days": n, "gross_bp_day": mean, "sd_bp_day": sd, "lag1": phi, "design_effect": deff, "se_bp_day": se,
           "cost_bp_day": cost_day, "net_bp_day": net, "t": t, "pass": t >= CRIT,
           "share_pos_days": sum(x > 0 for x in daily) / n}
    for lev in LEVERAGES:
        k = lev / 2.0
        stake, se_s = net * k, se * k
        out[f"stake_L{lev}_bp_day"] = stake
        for name, hurdle in (("cash", CASH_BP), ("bar", BAR_BP)):
            ts = (stake - hurdle) / se_s if se_s > 0 else (math.inf if stake > hurdle else -math.inf)
            out[f"excess_{name}_L{lev}_bp_day"] = stake - hurdle
            out[f"t_{name}_L{lev}"] = ts
            out[f"above_{name}_L{lev}"] = ts >= CRIT
    return out


def kill_check(orderly_specs, basket):
    """Kill rule: Orderly's cap_ir at or above 0.025% on most of the basket coins still listed on Orderly. A coin
    without a cap_ir field counts as unknown and never as widened."""
    wide, unknown, checked = [], [], 0
    for r in basket:
        s = orderly_specs.get(r["orderly"])
        if not listed("orderly", s):
            continue
        checked += 1
        try:
            cap = float(s["cap_ir"])
        except (KeyError, TypeError, ValueError):
            unknown.append(r["key"])
            continue
        if cap >= KILL_CAP_IR - 1e-12:
            wide.append(r["key"])
    return {"killed": checked > 0 and len(wide) > checked / 2.0, "wide": wide, "unknown": unknown, "checked": checked}


# ---------------------------------------------------------------- inputs
def load_basket(path=BASKET):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def load_entry_walks(path=ENTRY / "walks.csv"):
    """{(coin, venue): walk bp or None} of the entry leg-sides (long buys, shorts sell) measured at the freeze."""
    if not path.exists():
        raise Refused(f"{path} missing: run snapshot-entry first")
    with open(path, newline="") as f:
        return {(r["coin"], r["venue"]): (float(r["walk_bp"]) if r["walk_bp"] != "" else None) for r in csv.DictReader(f)}


def legs(basket, short):
    """[(coin, long symbol, short symbol)] of the basket coins listed on the short venue at the freeze."""
    return [(r["key"], r["orderly"], r[short]) for r in basket if r.get(short)]


# ---------------------------------------------------------------- evaluation (pure)
def evaluate(look, basket, entry_walks, inputs, look_90=None):
    """The look's verdict from fetched inputs: {'specs': {venue: {sym: spec}}, 'funding': {(venue, sym): [(t, r)]},
    'exit_walks': {(coin, venue): bp or None}}."""
    end, read_day = look_dates(look)
    kill = kill_check(inputs["specs"]["orderly"], basket)
    out = {"lane": "a_orderly_clamp_fwd", "rid": "R620", "look": look, "window": [ENTRY_DAY, end], "read_date": read_day,
           "kill": kill, "taker_bp": TAKER_BP, "no_book_bp": NO_BOOK_BP, "crit": CRIT}
    for short in SHORTS:
        gaps, coins, costs = {}, [], []
        for coin, s_long, s_short in legs(basket, short):
            fl = daily_funding(inputs["funding"].get((LONG, s_long), []), ENTRY_DAY, end)
            fs = daily_funding(inputs["funding"].get((short, s_short), []), ENTRY_DAY, end)
            ok_l = listed(LONG, inputs["specs"][LONG].get(s_long))
            ok_s = listed(short, inputs["specs"][short].get(s_short))
            last, why = coin_exit(fl, fs, end, ok_l, ok_s)
            g = coin_gaps(fl, fs, last)
            gaps[coin] = g
            w_exit_l = inputs["exit_walks"].get((coin, LONG)) if ok_l else None
            w_exit_s = inputs["exit_walks"].get((coin, short)) if ok_s else None
            entry_bp = leg_side_bp(LONG, entry_walks.get((coin, LONG))) + leg_side_bp(short, entry_walks.get((coin, short)))
            exit_bp = leg_side_bp(LONG, w_exit_l) + leg_side_bp(short, w_exit_s)
            costs.append(entry_bp + exit_bp)
            coins.append({"coin": coin, "long": s_long, "short": s_short, "days": len(g), "last_day": last, "exit": why,
                          "mean_gap_bp_day": (sum(g.values()) / len(g)) if g else None,
                          "settlements_long": len(inputs["funding"].get((LONG, s_long), [])),
                          "settlements_short": len(inputs["funding"].get((short, s_short), [])),
                          "entry_bp": entry_bp, "exit_bp": exit_bp,
                          "short_is_rfq_at_read": bool((inputs["specs"][short].get(s_short) or {}).get("isRfq"))})
        cost = sum(costs) / len(costs) if costs else 0.0
        b = basket_daily(gaps)
        xs = [x for x, _ in b.values()]
        res = {"coins": len(coins), "round_trip_bp": cost, "basket_days": len(b),
               "first_day": min(b) if b else None, "last_day": max(b) if b else None,
               "by_cost": {f"{m}x": look_stats(xs, cost, look, m) for m in (1, 2, 3)}}
        ranked = sorted((c for c in coins if c["mean_gap_bp_day"] is not None), key=lambda c: -c["mean_gap_bp_day"])
        drop = {c["coin"] for c in ranked[:2]}
        b2 = basket_daily({k: v for k, v in gaps.items() if k not in drop})
        cost2 = [c["entry_bp"] + c["exit_bp"] for c in coins if c["coin"] not in drop]
        res["leave_two_out"] = {"dropped": sorted(drop), **look_stats([x for x, _ in b2.values()],
                                                                       sum(cost2) / max(1, len(cost2)), look, 1)}
        months = {}
        for d, (x, _) in b.items():
            months.setdefault(d[:7], []).append(x)
        res["monthly_gross_bp_day"] = {m: sum(v) / len(v) for m, v in sorted(months.items())}
        res["per_coin"] = coins
        res["daily"] = [{"day": d, "gap_bp": x, "coins": n} for d, (x, n) in b.items()]
        out[short] = res
    t1 = out["extended"]["by_cost"]["1x"]
    if look == 90:
        out["verdict"] = "KILLED" if kill["killed"] else ("PASS" if t1["pass"] else "NULL")
    else:
        first = (look_90 or {}).get("verdict")
        if kill["killed"]:
            out["verdict"] = "KILLED"
        elif first == "PASS":
            out["verdict"] = "HOLDS" if t1["pass"] else "FADES"
        else:
            out["verdict"] = f"{first or 'NULL'} STANDS (descriptive look: a 90-day NULL is not reopened)"
    out["half_in_sample_gross"] = None
    if HISTORY.exists():
        h = json.loads(HISTORY.read_text())
        out["half_in_sample_gross"] = {"threshold_bp_day": h["basket_mean_bp_day"] / 2.0,
                                       "met": (t1.get("gross_bp_day") or -math.inf) >= h["basket_mean_bp_day"] / 2.0}
    return out


def fetch_read_inputs(http, basket, end):
    specs = fetch_specs(http)
    start_ms, end_ms = ms_of(ENTRY_DAY), ms_of(end) + DAY_MS + 5 * 60_000
    funding, exit_walks = {}, {}
    for r in basket:
        for venue in (LONG,) + SHORTS:
            sym = r.get(venue)
            if not sym:
                continue
            try:
                funding[(venue, sym)] = FUNDING[venue](http, sym, start_ms, end_ms)
            except RuntimeError:
                if listed(venue, specs[venue].get(sym)):
                    raise                                   # a listed leg must be read: fail, the next run retries
                funding[(venue, sym)] = []                  # a delisted market's history may be gone: it exits
            if listed(venue, specs[venue].get(sym)):
                try:
                    asks, bids = fetch_book(http, venue, sym)
                    exit_walks[(r["key"], venue)] = leg_walk(asks, bids, "sell" if venue == LONG else "buy")
                except RuntimeError:
                    exit_walks[(r["key"], venue)] = None
    return {"specs": specs, "funding": funding, "exit_walks": exit_walks}


# ---------------------------------------------------------------- commands
def cmd_snapshot_entry(http=None, now=None, entry=ENTRY):
    """Once, right after the freeze: the basket's specs (cap_ir), books and $1k entry walks (long buys on Orderly,
    shorts sell on Extended and Pacifica). No funding value is read."""
    prereg.verify(PREREG)
    if (entry / "walks.csv").exists():
        raise Refused(f"{entry / 'walks.csv'} exists: the entry snapshot is taken once")
    now = now or datetime.now(timezone.utc)
    if now.strftime("%Y-%m-%d") != FREEZE_DAY:
        raise Refused(f"the entry snapshot is taken on the freeze day {FREEZE_DAY}, not {now:%Y-%m-%d}")
    http = http or Http()
    basket = load_basket()
    specs = fetch_specs(http)
    keep, books, walks = {}, {}, []
    for r in basket:
        for venue in (LONG,) + SHORTS:
            sym = r.get(venue)
            if not sym:
                continue
            spec = specs[venue].get(sym)
            keep.setdefault(venue, {})[sym] = spec
            side = "buy" if venue == LONG else "sell"
            asks = bids = []
            if listed(venue, spec):
                try:
                    asks, bids = fetch_book(http, venue, sym)
                except RuntimeError as e:
                    print("book failed", venue, sym, e)
            w = leg_walk(asks, bids, side)
            books[f"{venue}:{sym}"] = {"asks": sorted(asks)[:BOOK_LEVELS], "bids": sorted(bids, reverse=True)[:BOOK_LEVELS]}
            walks.append({"coin": r["key"], "venue": venue, "symbol": sym, "side": side,
                          "best_ask": min((p for p, _ in asks), default=""), "best_bid": max((p for p, _ in bids), default=""),
                          "walk_bp": "" if w is None else round(w, 4), "leg_side_bp": round(leg_side_bp(venue, w), 4)})
    kill = kill_check(specs["orderly"], basket)
    summary = {"taken_utc": now.isoformat(timespec="seconds"), "freeze_day": FREEZE_DAY, "entry_day": ENTRY_DAY,
               "coins": len(basket), "kill_at_entry": kill, "calls": http.calls if isinstance(http, Http) else None,
               "cap_ir": {r["key"]: (specs["orderly"].get(r["orderly"]) or {}).get("cap_ir") for r in basket}}
    wmap = {(w["coin"], w["venue"]): (float(w["walk_bp"]) if w["walk_bp"] != "" else None) for w in walks}
    for short in SHORTS:
        e = [leg_side_bp(LONG, wmap.get((c, LONG))) + leg_side_bp(short, wmap.get((c, short)))
             for c, _, _ in legs(basket, short)]
        summary[f"entry_cost_{short}"] = {
            "coins": len(e), "mean_entry_bp": sum(e) / len(e) if e else None, "max_entry_bp": max(e) if e else None,
            "round_trip_if_exit_equals_entry_bp": 2 * sum(e) / len(e) if e else None,
            "no_book_leg_sides": sum(1 for (c, v), x in wmap.items() if x is None and v in (LONG, short)
                                     and any(c == k for k, _, _ in legs(basket, short)))}
    entry.mkdir(parents=True, exist_ok=True)
    (entry / "specs.json").write_text(json.dumps(keep, indent=1, sort_keys=True))
    (entry / "books.json").write_text(json.dumps(books, sort_keys=True))
    with open(entry / "walks.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(walks[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(walks)
    (entry / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True))
    return summary


def write_results(res, results=RESULTS):
    results.mkdir(parents=True, exist_ok=True)
    look = res["look"]
    for short in SHORTS:
        with open(results / f"look_{look}_{short}_daily.csv", "w", newline="") as f:
            w = csv.DictWriter(f, ["day", "gap_bp", "coins"], lineterminator="\n")
            w.writeheader()
            w.writerows(res[short].pop("daily"))
        with open(results / f"look_{look}_{short}_coins.csv", "w", newline="") as f:
            rows = res[short].pop("per_coin")
            w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    (results / f"look_{look}.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=str))


def cmd_read(look, today=None, http=None, results=RESULTS):
    prereg.verify(PREREG)
    end = check_read_allowed(look, today or utc_today(), results)
    basket = load_basket()
    entry_walks = load_entry_walks()
    inputs = fetch_read_inputs(http or Http(), basket, end)
    first = json.loads((results / "look_90.json").read_text()) if look == 180 else None
    res = evaluate(look, basket, entry_walks, inputs, first)
    res["read_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    write_results(res, results)
    return res


def cmd_power():
    """Pre-freeze: power of the 90- and 180-day looks from the in-sample basket (lab/power.py), and the forecast
    arithmetic of the PREREG (outside view: carry shrinkage beta ~ N(0.18, 0.12^2); inside view: the premium regime)."""
    from lab import power as pw
    h = json.loads(HISTORY.read_text())
    mean, sd, phi = h["basket_mean_bp_day"], h["basket_sd_bp_day"], h["lag1"]
    rt = 2 * (TAKER_BP["orderly"] + TAKER_BP["extended"]) + 25.0     # in-sample assumption: 6.25 bp walk per leg-side
    out = {"in_sample": {"mean": mean, "sd": sd, "lag1": phi, "days": h["days"], "coins": h["coins"]}, "round_trip_bp": rt}
    for look in LOOKS:
        deff = pw.ar1_design_effect(phi, look)
        row = {"design_effect": deff, "mde_bp_day": pw.mde(sd, look, deff), "se_bp_day": pw.se_mean(sd, look, deff)}
        for label, k in (("in_sample", 1.0), ("half", 0.5), ("shrunk_0.18", 0.18)):
            for m in (1, 2, 3):
                net = k * mean - m * rt / look
                row[f"{label}_{m}x"] = {"net": net, "power": pw.power(net, sd, look, deff)}
        out[f"look_{look}"] = row
    se90 = out["look_90"]["se_bp_day"]
    deff90 = out["look_90"]["design_effect"]
    grid = [i / 1000.0 for i in range(-400, 1001)]
    wts = [math.exp(-0.5 * ((b - 0.18) / 0.12) ** 2) for b in grid]
    tot = sum(wts)
    p_pass_out = sum(w * pw.power(b * mean - rt / 90, sd, 90, deff90) for b, w in zip(grid, wts)) / tot
    p_half_out = sum(w * pw.cdf((b * mean - mean / 2) / se90) for b, w in zip(grid, wts)) / tot
    q = 0.40                                     # judgment: the negative-premium regime persists through the look
    p_pass_in = q * pw.power(mean - rt / 90, sd, 90, deff90) + (1 - q) * pw.power(-rt / 90, sd, 90, deff90)
    p_half_in = q * pw.cdf((mean - mean / 2) / se90) + (1 - q) * pw.cdf((0 - mean / 2) / se90)
    out["forecast"] = {"outside_p_pass": p_pass_out, "outside_p_half": p_half_out, "regime_q": q,
                       "inside_p_pass": p_pass_in, "inside_p_half": p_half_in,
                       "F420_p_pass_90": 0.5 * p_pass_out + 0.5 * p_pass_in,
                       "F421_p_gross_half_90": 0.5 * p_half_out + 0.5 * p_half_in}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("power")
    sub.add_parser("snapshot-entry")
    r = sub.add_parser("read")
    r.add_argument("--look", type=int, required=True, choices=LOOKS)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "power":
            print(json.dumps(cmd_power(), indent=1))
        elif a.cmd == "snapshot-entry":
            print(json.dumps(cmd_snapshot_entry(), indent=1))
        else:
            res = cmd_read(a.look)
            t1 = res["extended"]["by_cost"]["1x"]
            print(f"look {a.look}: {res['verdict']}; net 1x {t1.get('net_bp_day')} bp/day, t {t1.get('t')}")
    except Refused as e:
        print(f"refused: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
