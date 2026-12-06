#!/usr/bin/env python3
"""Snapshot Bitstamp-by-Robinhood perpetual-futures public data into data/bitstamp_perps/.

Public, unauthenticated GET endpoints only (no credentials, no cookies, no orders):
  /api/v2/markets/                          contract list (market_type == PERPETUAL)
  /api/v2/funding_rate_history/{symbol}/    funding prints, 100 per page, paged back with until_timestamp
  /api/v2/order_book/{symbol}/              order book

Layout under the output directory (default data/bitstamp_perps/, gitignored via /data/):
  contracts/contracts_<UTC>.json   perp contract list; a new file only when the list changed
  funding/<symbol>.csv             one file per contract, merged by (contract, time_unix), never shrinks
  books/books_<UTC>.json           one file per run: top 20 levels and walked half-cost (bp) at $1k / $5k
  manifest.json                    fetch time, row count and sha256 per file, plus a log of runs

History is never deleted: funding CSVs are a union of what is on disk and what the API returns, snapshot files
are created exclusively (never overwritten), and a malformed existing file stops the run instead of being replaced.
Records data only. It computes no returns, no cross-venue spreads and no performance statistics.
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import hashlib
import io
import json
import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / 'data' / 'bitstamp_perps'
BASE = 'https://www.bitstamp.net/api/v2'
SCHEMA_VERSION = 1
USER_AGENT = 'record_bitstamp_perps/1 (public-data research recorder; no credentials)'
SYMBOL_RE = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
PAGE_LIMIT = 100  # the endpoint answers 400 for limit > 100
MAX_PAGES_PER_CONTRACT = 100
MIN_INTERVAL_SECONDS = 0.7  # about 1.4 requests per second, under the 2 per second ceiling
DEFAULT_MAX_REQUESTS = 400
MAX_BODY_BYTES = 8_000_000
TIMEOUT_SECONDS = 20
RETRIES = 3
TOP_LEVELS = 20
WALK_NOTIONALS_USD = (1000, 5000)
CSV_HEADER = ['contract', 'time_unix', 'time_utc', 'funding_rate']


class RecorderError(RuntimeError):
    pass


# ---------------------------------------------------------------- HTTP ------------------------------------------

def http_fetch(url):
    """Return (status, body bytes). Network failures raise OSError."""
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            return resp.status, resp.read(MAX_BODY_BYTES + 1)
    except urllib.error.HTTPError as err:
        return err.code, err.read(MAX_BODY_BYTES + 1)


class Client:
    """Rate-limited GET client with a hard per-run request budget. fetch/sleep/clock are injectable."""

    def __init__(self, fetch=http_fetch, sleep=time.sleep, clock=time.monotonic,
                 min_interval=MIN_INTERVAL_SECONDS, max_requests=DEFAULT_MAX_REQUESTS):
        self.fetch, self.sleep, self.clock = fetch, sleep, clock
        self.min_interval, self.max_requests = min_interval, max_requests
        self.requests = 0
        self._last = None

    def _pace(self):
        if self._last is not None:
            wait = self.min_interval - (self.clock() - self._last)
            if wait > 0:
                self.sleep(wait)
        self._last = self.clock()

    def get(self, path, params=None):
        """Return (status, parsed JSON or None). Retries 429/5xx/network errors; 4xx other than 429 is returned."""
        url = BASE + path
        if params:
            url += '?' + '&'.join(f'{k}={v}' for k, v in params.items())
        last = 'no attempt'
        for attempt in range(1, RETRIES + 1):
            if self.requests >= self.max_requests:
                raise RecorderError(f'request budget of {self.max_requests} exhausted')
            self._pace()
            self.requests += 1
            try:
                status, body = self.fetch(url)
            except OSError as err:
                last = f'network error {err!r}'
            else:
                if len(body) > MAX_BODY_BYTES:
                    raise RecorderError(f'{path}: response larger than {MAX_BODY_BYTES} bytes')
                if status == 429 or status >= 500:
                    last = f'HTTP {status}'
                else:
                    try:
                        return status, json.loads(body)
                    except ValueError:
                        return status, None
            if attempt < RETRIES:
                self.sleep(2.0 * attempt)
        raise RecorderError(f'{path}: giving up after {RETRIES} attempts ({last})')


# ---------------------------------------------------------------- helpers ---------------------------------------

def utc_iso(epoch):
    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def atomic_write(path, payload):
    """Write bytes through a temp file in the same directory, then rename over the target."""
    path = Path(path)
    tmp = path.with_name(path.name + f'.tmp{os.getpid()}')
    with tmp.open('wb') as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def write_new(path, payload):
    """Create a file that must not exist yet; never overwrites."""
    with Path(path).open('xb') as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())


def new_snapshot_path(directory, prefix, stamp):
    for n in range(100):
        name = f'{prefix}_{stamp}.json' if n == 0 else f'{prefix}_{stamp}_{n}.json'
        if not (directory / name).exists():
            return directory / name
    raise RecorderError(f'cannot find a free snapshot name for {prefix}_{stamp}')


def check_symbol(symbol):
    if not isinstance(symbol, str) or not SYMBOL_RE.match(symbol):
        raise RecorderError(f'refusing unsafe market symbol {symbol!r}')
    return symbol


# ---------------------------------------------------------------- contract list ---------------------------------

def fetch_contracts(client):
    status, data = client.get('/markets/')
    if status != 200 or not isinstance(data, list):
        raise RecorderError(f'/markets/ returned HTTP {status} without a list')
    perps = [m for m in data if isinstance(m, dict) and m.get('market_type') == 'PERPETUAL']
    for market in perps:
        check_symbol(market.get('market_symbol'))
    perps.sort(key=lambda m: m['market_symbol'])
    return perps


def latest_contract_file(directory):
    files = sorted(directory.glob('contracts_*.json'))
    return files[-1] if files else None


def store_contracts(out, perps, fetch_utc, stamp):
    """Write a new contract file only when the perp list differs from the newest stored one."""
    directory = out / 'contracts'
    directory.mkdir(parents=True, exist_ok=True)
    latest = latest_contract_file(directory)
    if latest is not None:
        try:
            previous = json.loads(latest.read_text())['contracts']
        except (ValueError, KeyError, OSError) as err:
            raise RecorderError(f'{latest} is unreadable ({err}); fix or move it aside, nothing was changed')
        if canonical(previous) == canonical(perps):
            return None
    path = new_snapshot_path(directory, 'contracts', stamp)
    body = {'schema': SCHEMA_VERSION, 'source': BASE + '/markets/', 'fetch_time_utc': fetch_utc,
            'contracts': perps}
    write_new(path, (json.dumps(body, indent=1, sort_keys=True) + '\n').encode())
    return path


# ---------------------------------------------------------------- funding history -------------------------------

def read_funding_csv(path, symbol):
    """Return {time_unix: (time_utc, funding_rate_text)}. Any malformed content raises, so it is never overwritten."""
    rows = {}
    if not path.exists():
        return rows
    with path.open(newline='') as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header != CSV_HEADER:
            raise RecorderError(f'{path}: unexpected header {header!r}')
        for n, row in enumerate(reader, start=2):
            if len(row) != 4 or row[0] != symbol or not row[1].isdigit():
                raise RecorderError(f'{path}:{n}: malformed row {row!r}')
            try:
                Decimal(row[3])
            except InvalidOperation:
                raise RecorderError(f'{path}:{n}: bad funding_rate {row[3]!r}')
            key = int(row[1])
            if key in rows:
                raise RecorderError(f'{path}:{n}: duplicate time_unix {key}')
            rows[key] = (row[2], row[3])
    return rows


def parse_funding_page(data):
    """Return ({time_unix: rate_text}, rejected_count) from one history response."""
    rows, rejected = {}, 0
    for item in (data or {}).get('funding_rate_history') or []:
        try:
            ts, rate = str(item['timestamp']), str(item['funding_rate'])
            if not ts.isdigit() or not Decimal(rate).is_finite():
                raise ValueError
        except (KeyError, TypeError, ValueError, InvalidOperation):
            rejected += 1
            continue
        rows[int(ts)] = rate
    return rows, rejected


def fetch_funding(client, symbol, known_max, full):
    """Page backwards with until_timestamp. Stops at an empty page, a 400, no progress, or (unless full) when a
    page reaches back to data already on disk. Returns (rows, pages, rejected, note)."""
    rows, rejected, pages, until, note = {}, 0, 0, None, None
    while pages < MAX_PAGES_PER_CONTRACT:
        params = {'limit': PAGE_LIMIT}
        if until is not None:
            params['until_timestamp'] = until
        status, data = client.get(f'/funding_rate_history/{symbol}/', params)
        if status == 400:
            note = 'http_400_no_history' if pages == 0 else None
            break
        if status != 200 or not isinstance(data, dict):
            raise RecorderError(f'{symbol}: funding history HTTP {status}')
        page, bad = parse_funding_page(data)
        if not page:
            rejected += bad
            break
        pages += 1
        oldest = min(page)
        if until is not None and oldest > until:
            note = 'until_timestamp_ignored'
            break
        rejected += bad
        rows.update(page)
        if not full and known_max is not None and oldest <= known_max:
            break
        until = oldest - 1
    else:
        note = f'page_cap_{MAX_PAGES_PER_CONTRACT}_reached'
    return rows, pages, rejected, note


def merge_funding(out, symbol, fetched):
    """Union fetched rows into funding/<symbol>.csv. Existing rows win on a value conflict. Returns stats."""
    directory = out / 'funding'
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f'{symbol}.csv'
    existing = read_funding_csv(path, symbol)
    merged = dict(existing)
    added = conflicts = 0
    for ts, rate in fetched.items():
        if ts in merged:
            if Decimal(merged[ts][1]) != Decimal(rate):
                conflicts += 1
        else:
            merged[ts] = (utc_iso(ts), rate)
            added += 1
    if len(merged) < len(existing):
        raise RecorderError(f'{symbol}: merge would shrink history; refusing to write')
    if added or not path.exists():
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator='\n')
        writer.writerow(CSV_HEADER)
        for ts in sorted(merged):
            writer.writerow([symbol, ts, merged[ts][0], merged[ts][1]])
        atomic_write(path, buf.getvalue().encode())
    return {'rows': len(merged), 'added': added, 'conflicts': conflicts}


# ---------------------------------------------------------------- order book ------------------------------------

def _levels(raw, reverse):
    levels = []
    for item in raw or []:
        try:
            price, amount = Decimal(str(item[0])), Decimal(str(item[1]))
        except (IndexError, TypeError, InvalidOperation):
            continue
        if price > 0 and amount > 0:
            levels.append((price, amount))
    levels.sort(key=lambda lv: lv[0], reverse=reverse)
    return levels


def walk(levels, notional, mid, side):
    """Walk levels (best first) to fill `notional` USD. Return (bp from mid, levels used) or (None, used) when the
    whole book cannot fill it. Buy pays above mid, sell receives below mid; both are positive costs."""
    remaining, spent, qty, used = Decimal(notional), Decimal(0), Decimal(0), 0
    for price, amount in levels:
        take = min(remaining, price * amount)
        spent += take
        qty += take / price
        remaining -= take
        used += 1
        if remaining <= 0:
            break
    if remaining > 0:
        return None, used
    vwap = spent / qty
    cost = (vwap - mid) / mid if side == 'buy' else (mid - vwap) / mid
    return float(round(cost * 10000, 4)), used


def book_record(symbol, data):
    bids = _levels((data or {}).get('bids'), reverse=True)
    asks = _levels((data or {}).get('asks'), reverse=False)
    rec = {'contract': symbol, 'api_timestamp': (data or {}).get('timestamp'),
           'api_microtimestamp': (data or {}).get('microtimestamp'),
           'n_bids_full': len(bids), 'n_asks_full': len(asks),
           'bids_top20': [[str(p), str(a)] for p, a in bids[:TOP_LEVELS]],
           'asks_top20': [[str(p), str(a)] for p, a in asks[:TOP_LEVELS]]}
    if not bids or not asks or bids[0][0] >= asks[0][0]:
        rec.update(status='empty_or_crossed', best_bid=None, best_ask=None, mid=None, spread_bp=None, walk={})
        return rec
    mid = (bids[0][0] + asks[0][0]) / 2
    rec.update(status='ok', best_bid=str(bids[0][0]), best_ask=str(asks[0][0]), mid=str(mid),
               spread_bp=float(round((asks[0][0] - bids[0][0]) / mid * 10000, 4)), walk={})
    for notional in WALK_NOTIONALS_USD:
        buy, n_buy = walk(asks, notional, mid, 'buy')
        sell, n_sell = walk(bids, notional, mid, 'sell')
        both = buy is not None and sell is not None
        rec['walk'][str(notional)] = {
            'buy_bp': buy, 'sell_bp': sell,
            'half_cost_bp': float(round((buy + sell) / 2, 4)) if both else None,
            'levels_used_buy': n_buy, 'levels_used_sell': n_sell,
            'beyond_top20': n_buy > TOP_LEVELS or n_sell > TOP_LEVELS,
            'insufficient_depth': not both}
    return rec


def snapshot_books(client, out, symbols, fetch_utc, stamp):
    records, errors = [], []
    for symbol in symbols:
        try:
            status, data = client.get(f'/order_book/{symbol}/', {'group': 1})
            if status != 200 or not isinstance(data, dict):
                raise RecorderError(f'HTTP {status}')
            records.append(book_record(symbol, data))
        except RecorderError as err:
            errors.append(f'order_book {symbol}: {err}')
            if 'budget' in str(err):
                break
    directory = out / 'books'
    directory.mkdir(parents=True, exist_ok=True)
    path = new_snapshot_path(directory, 'books', stamp)
    body = {'schema': SCHEMA_VERSION, 'source': BASE + '/order_book/{symbol}/?group=1', 'fetch_time_utc': fetch_utc,
            'top_levels': TOP_LEVELS, 'walk_notionals_usd': list(WALK_NOTIONALS_USD),
            'walk_definition': ('buy_bp = (VWAP of asks needed to buy N USD - mid) / mid; sell_bp = (mid - VWAP of '
                                'bids needed to sell N USD) / mid; half_cost_bp = mean of the two. Mid is the best '
                                'bid/ask midpoint. The walk uses the full returned book, not only the stored top 20.'),
            'books': records}
    write_new(path, (json.dumps(body, indent=1, sort_keys=True) + '\n').encode())
    return path, errors


# ---------------------------------------------------------------- manifest --------------------------------------

def load_manifest(out, stamp):
    path = out / 'manifest.json'
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
        if not isinstance(data, dict):
            raise ValueError('not an object')
        return data
    except (ValueError, OSError):
        aside = out / f'manifest.unreadable_{stamp}.json'
        os.replace(path, aside)  # renamed, not deleted
        return {}


def describe(path, rel):
    info = {'bytes': path.stat().st_size, 'sha256': sha256_file(path)}
    if rel.startswith('funding/'):
        with path.open(newline='') as handle:
            rows = list(csv.reader(handle))[1:]
        info['rows'] = len(rows)
        if rows:
            info['first_time_utc'], info['last_time_utc'] = rows[0][2], rows[-1][2]
    else:
        body = json.loads(path.read_text())
        info['rows'] = len(body.get('contracts', body.get('books', [])))
    return info


def write_manifest(out, previous, run, fetch_utc):
    prev_files = previous.get('files', {})
    files = {}
    for sub in ('contracts', 'funding', 'books'):
        for path in sorted((out / sub).glob('*')) if (out / sub).is_dir() else []:
            if path.suffix not in ('.json', '.csv') or '.tmp' in path.name:
                continue
            rel = f'{sub}/{path.name}'
            info = describe(path, rel)
            old = prev_files.get(rel)
            info['fetch_time_utc'] = old['fetch_time_utc'] if old and old.get('sha256') == info['sha256'] else fetch_utc
            files[rel] = info
    manifest = {'schema': SCHEMA_VERSION, 'source': BASE, 'fetch_time_utc': fetch_utc, 'files': files,
                'runs': list(previous.get('runs', [])) + [run]}
    atomic_write(out / 'manifest.json', (json.dumps(manifest, indent=1, sort_keys=True) + '\n').encode())
    return manifest


# ---------------------------------------------------------------- run -------------------------------------------

def run(out, client, now=None, only=None, full=False):
    """One snapshot pass. Returns (manifest, error list)."""
    now = now or datetime.now(timezone.utc)
    fetch_utc = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    stamp = now.strftime('%Y%m%dT%H%M%SZ')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lock = (out / '.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise RecorderError(f'{out} is locked by another recorder run')
    try:
        previous = load_manifest(out, stamp)
        perps = fetch_contracts(client)
        contracts_path = store_contracts(out, perps, fetch_utc, stamp)
        symbols = [m['market_symbol'] for m in perps]
        if only:
            unknown = sorted(set(only) - set(symbols))
            if unknown:
                raise RecorderError(f'not in the perp contract list: {unknown}')
            symbols = [s for s in symbols if s in only]
        errors, funding = [], {}
        for symbol in symbols:
            try:
                known = read_funding_csv(out / 'funding' / f'{symbol}.csv', symbol)
                rows, pages, rejected, note = fetch_funding(client, symbol, max(known) if known else None, full)
                stats = merge_funding(out, symbol, rows)
                stats.update(pages=pages, rejected=rejected, note=note)
                funding[symbol] = stats
                if stats['conflicts']:
                    errors.append(f'{symbol}: {stats["conflicts"]} fetched prints differ from stored ones; stored kept')
            except RecorderError as err:
                errors.append(f'funding {symbol}: {err}')
                if 'budget' in str(err):
                    break
        books_path, book_errors = snapshot_books(client, out, symbols, fetch_utc, stamp)
        errors += book_errors
        run_entry = {'fetch_time_utc': fetch_utc, 'finished_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                     'requests': client.requests, 'contracts': len(symbols), 'full_refetch': bool(full),
                     'contracts_file': contracts_path.name if contracts_path else None,
                     'books_file': books_path.name, 'funding': funding, 'errors': errors}
        return write_manifest(out, previous, run_entry, fetch_utc), errors
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


def main(argv=None, fetch=http_fetch, sleep=time.sleep, clock=time.monotonic):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--out', default=str(DEFAULT_OUT), help='output directory (default data/bitstamp_perps)')
    parser.add_argument('--only', help='comma-separated market symbols, e.g. btcusd-perp,ethusd-perp')
    parser.add_argument('--full-refetch', action='store_true',
                        help='page all the way back even if the CSV already has older rows (merge stays idempotent)')
    parser.add_argument('--min-interval', type=float, default=MIN_INTERVAL_SECONDS,
                        help=f'seconds between requests (default {MIN_INTERVAL_SECONDS}; must be >= 0.5)')
    parser.add_argument('--max-requests', type=int, default=DEFAULT_MAX_REQUESTS)
    args = parser.parse_args(argv)
    if args.min_interval < 0.5:
        parser.error('--min-interval below 0.5 s would exceed the 2 requests per second ceiling')
    client = Client(fetch, sleep, clock, args.min_interval, args.max_requests)
    only = [s for s in (args.only or '').split(',') if s] or None
    try:
        manifest, errors = run(args.out, client, only=only, full=args.full_refetch)
    except RecorderError as err:
        print(f'record_bitstamp_perps: {err}', file=sys.stderr)
        return 2
    last = manifest['runs'][-1]
    print(f"fetched {manifest['fetch_time_utc']}: {last['contracts']} contracts, {client.requests} requests")
    for symbol, stats in sorted(last['funding'].items()):
        print(f"  {symbol}: {stats['rows']} rows (+{stats['added']}), pages {stats['pages']}"
              + (f", {stats['note']}" if stats['note'] else ''))
    for err in errors:
        print(f'  WARNING {err}', file=sys.stderr)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
