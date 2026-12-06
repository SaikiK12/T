#!/usr/bin/env python3
"""Record the public Bitstamp perp ticker (mark, index, bid, ask, last, open interest) and the current funding rate
for the 13 R549 crypto coins into data/bitstamp_ticks/<COIN>.csv (axis F, `docs/reviews/room_20261206/print_forecast.md`).

Why: Bitstamp's 8-hourly funding print is probably a function of the premium path over the settlement window, and the
premium is observable only in real time (the API has no ticker or mark history). This file is the one thing that cannot
be rebuilt later. It records data only: no estimator, no return, no cross-venue spread, no statistic.

Public, unauthenticated GET endpoints only (no credentials, no cookies, no orders), one fixed API host:
  /api/v2/ticker/{symbol}/          bid, ask, last, mark_price, index_price, open_interest, market_type, timestamp
  /api/v2/funding_rate/{symbol}/    funding_rate, timestamp, next_funding_time
Whether `funding_rate` here is the last settled print or a running estimate of the next one is UNKNOWN; both fields are
stored raw each sample so the first full window answers it.

Layout under the output directory (default data/bitstamp_ticks/, gitignored through /data/):
  <COIN>.csv     columns ts,fetch_unix,mark,index,bid,ask,last,open_interest,funding_rate,funding_ts,next_funding_time
                 one row per sample, key = ts (the ticker's own Unix second), values stored as the API's own text
  manifest.json  bytes, rows, sha256, first/last ts per file, plus a log of every run (requests, rows added, errors)
  .lock          flock so two recorders cannot write at once

Discipline (as scripts/record_bitstamp_perps.py): a new CSV is created exclusively; an existing CSV is read strictly,
merged by key (stored values win, a differing refetch is a reported conflict) and replaced through a temp file only
when rows were added; a merge that would shrink a file refuses to write; a malformed CSV stops that coin and is never
touched; an unreadable manifest is renamed aside. Nothing is deleted.

Politeness: GET only, at most 1 request per second in total across all coins (the flag refuses less than 1.0 s),
a hard request budget per run (default: planned samples x coins x 2 x 1.25 + 10), 3 attempts with backoff on 429/5xx/
network errors, 4xx (a bot challenge, for instance) is an error and is never retried or worked around, and a run aborts
after 3 consecutive samples in which every coin failed.

Modes: `--once` (default, one sample); `--samples N --interval-s S` (N samples S seconds apart); `--duration-min M
--interval-s S` (floor(M*60/S) samples, 300 s apart by default). `--only BTC,ETH` narrows the coin list.
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import io
import json
import math
import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
import signal
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.record_bitstamp_perps import (  # noqa: E402  (the lab's HTTP client, atomic writes and manifest helpers)
    BASE, Client, RecorderError, atomic_write, check_symbol, load_manifest, sha256_file, utc_iso, write_new)

DEFAULT_OUT = ROOT / 'data' / 'bitstamp_ticks'
SCHEMA_VERSION = 1
USER_AGENT = 'record_bitstamp_ticks/1 (public-data research recorder; no credentials)'
COINS = ('BTC', 'ETH', 'SOL', 'XRP', 'DOGE', 'SUI', 'ADA', 'AVAX', 'LINK', 'ENA', 'HYPE', 'TAO', 'ASTER')  # R549's 13
MIN_INTERVAL_SECONDS = 1.0       # at most 1 request per second in total
DEFAULT_INTERVAL_SECONDS = 300   # one sample every 5 minutes
MIN_SAMPLE_INTERVAL_SECONDS = 10
BUDGET_MARGIN = 1.25
ABORT_AFTER_DEAD_SAMPLES = 3
MAX_BODY_BYTES = 200_000         # a ticker answer is about 400 bytes
TIMEOUT_SECONDS = 20
MAX_LOGGED_ERRORS = 50
CSV_HEADER = ['ts', 'fetch_unix', 'mark', 'index', 'bid', 'ask', 'last', 'open_interest', 'funding_rate',
              'funding_ts', 'next_funding_time']
PRICE_FIELDS = (('mark', 'mark_price'), ('index', 'index_price'), ('bid', 'bid'), ('ask', 'ask'), ('last', 'last'))
STOP = {'requested': False}


def symbol_of(coin):
    return check_symbol(f'{coin.lower()}usd-perp')


# ---------------------------------------------------------------- HTTP ------------------------------------------

def http_fetch(url):
    """Return (status, body bytes). Network failures raise OSError."""
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            return resp.status, resp.read(MAX_BODY_BYTES + 1)
    except urllib.error.HTTPError as err:
        return err.code, err.read(MAX_BODY_BYTES + 1)


# ---------------------------------------------------------------- parsing ---------------------------------------

def _num_text(value):
    """The API's own text for a finite decimal, else None."""
    try:
        text = str(value).strip()
        return text if Decimal(text).is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def _digits(value):
    text = str(value).strip() if value is not None else ''
    return text if text.isdigit() else None


def parse_ticker(data):
    """Return (row dict without funding fields, None) or (None, reason). Strict on the fields the premium needs."""
    if not isinstance(data, dict):
        return None, 'ticker is not a JSON object'
    if data.get('market_type') != 'PERPETUAL':
        return None, f"market_type {data.get('market_type')!r} is not PERPETUAL"
    ts = _digits(data.get('timestamp'))
    if ts is None:
        return None, f"bad timestamp {data.get('timestamp')!r}"
    row = {'ts': ts}
    for column, field in PRICE_FIELDS:
        text = _num_text(data.get(field))
        if text is None:
            return None, f'bad {field} {data.get(field)!r}'
        row[column] = text
    if Decimal(row['index']) <= 0 or Decimal(row['mark']) <= 0:
        return None, 'non-positive mark or index'
    oi = data.get('open_interest')
    row['open_interest'] = (_num_text(oi) or '') if oi is not None else ''
    return row, None


def parse_funding(data):
    """Return ({funding_rate, funding_ts, next_funding_time}, None) or (None, reason)."""
    if not isinstance(data, dict):
        return None, 'funding_rate is not a JSON object'
    rate, ts, nxt = _num_text(data.get('funding_rate')), _digits(data.get('timestamp')), _digits(data.get('next_funding_time'))
    if rate is None or ts is None or nxt is None:
        return None, f'bad funding fields {data!r}'[:200]
    return {'funding_rate': rate, 'funding_ts': ts, 'next_funding_time': nxt}, None


# ---------------------------------------------------------------- sampling --------------------------------------

def sample_coin_rows(client, coins, now_unix):
    """One sample: every ticker first (a tight cross-section), then every funding_rate. Returns (rows, errors).
    A row needs a valid ticker; a failed funding call leaves the funding fields blank (the premium is the point)."""
    rows, errors, dead = {}, [], True
    for coin in coins:
        try:
            status, data = client.get(f'/ticker/{symbol_of(coin)}/')
            if status != 200:
                raise RecorderError(f'HTTP {status}' + (' (not JSON, possible bot challenge; not retried)' if data is None else ''))
            row, why = parse_ticker(data)
            if row is None:
                raise RecorderError(why)
            row.update(fetch_unix=str(int(now_unix())), funding_rate='', funding_ts='', next_funding_time='')
            rows[coin] = row
        except RecorderError as err:
            errors.append(f'ticker {coin}: {err}')
            if 'budget' in str(err):
                return rows, errors, 'budget'
    for coin in list(rows):
        row = rows[coin]
        try:
            status, data = client.get(f'/funding_rate/{symbol_of(coin)}/')
            if status != 200:
                raise RecorderError(f'HTTP {status}')
            fields, why = parse_funding(data)
            if fields is None:
                raise RecorderError(why)
            row.update(fields)
        except RecorderError as err:
            errors.append(f'funding_rate {coin}: {err}')
            if 'budget' in str(err):
                return rows, errors, 'budget'
    return rows, errors, None


# ---------------------------------------------------------------- CSV merge -------------------------------------

def read_ticks_csv(path, coin):
    """Return {ts: row list}. Any malformed content raises, so a bad file is never overwritten."""
    rows = {}
    if not path.exists():
        return rows
    with path.open(newline='') as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header != CSV_HEADER:
            raise RecorderError(f'{path}: unexpected header {header!r}')
        for n, row in enumerate(reader, start=2):
            if len(row) != len(CSV_HEADER) or not row[0].isdigit() or not row[1].isdigit():
                raise RecorderError(f'{path}:{n}: malformed row {row!r}')
            for index in (2, 3, 4, 5, 6):
                if _num_text(row[index]) is None:
                    raise RecorderError(f'{path}:{n}: bad number {row[index]!r}')
            if row[7] != '' and _num_text(row[7]) is None:
                raise RecorderError(f'{path}:{n}: bad open_interest {row[7]!r}')
            if row[8] != '' and _num_text(row[8]) is None:
                raise RecorderError(f'{path}:{n}: bad funding_rate {row[8]!r}')
            key = int(row[0])
            if key in rows:
                raise RecorderError(f'{path}:{n}: duplicate ts {key}')
            rows[key] = row
    return rows


def merge_ticks(out, coin, new_rows):
    """Union new rows into <COIN>.csv. Stored rows win. Returns {'rows', 'added', 'conflicts'}."""
    out.mkdir(parents=True, exist_ok=True)
    path = out / f'{coin}.csv'
    existing = read_ticks_csv(path, coin)
    merged = dict(existing)
    added = conflicts = 0
    for row in new_rows:
        key = int(row['ts'])
        values = [row[column] for column in CSV_HEADER]
        if key in merged:
            if merged[key][2:7] != values[2:7]:
                conflicts += 1
        else:
            merged[key] = values
            added += 1
    if len(merged) < len(existing):
        raise RecorderError(f'{coin}: merge would shrink history; refusing to write')
    if added or not path.exists():
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator='\n')
        writer.writerow(CSV_HEADER)
        for key in sorted(merged):
            writer.writerow(merged[key])
        payload = buf.getvalue().encode()
        if path.exists():
            atomic_write(path, payload)
        else:
            write_new(path, payload)  # exclusive create: never overwrites a file that appeared meanwhile
    return {'rows': len(merged), 'added': added, 'conflicts': conflicts}


# ---------------------------------------------------------------- manifest --------------------------------------

def describe_csv(path):
    with path.open(newline='') as handle:
        body = list(csv.reader(handle))[1:]
    info = {'bytes': path.stat().st_size, 'sha256': sha256_file(path), 'rows': len(body)}
    if body:
        info.update(first_ts=int(body[0][0]), last_ts=int(body[-1][0]),
                    first_utc=utc_iso(body[0][0]), last_utc=utc_iso(body[-1][0]))
    return info


def write_manifest(out, previous, run_entry, fetch_utc):
    files = {}
    for path in sorted(out.glob('*.csv')):
        files[path.name] = describe_csv(path)
        old = previous.get('files', {}).get(path.name)
        files[path.name]['fetch_time_utc'] = (old['fetch_time_utc'] if old and old.get('sha256') == files[path.name]['sha256']
                                              else fetch_utc)
    manifest = {'schema': SCHEMA_VERSION, 'source': BASE, 'fetch_time_utc': fetch_utc, 'files': files,
                'runs': list(previous.get('runs', [])) + [run_entry]}
    atomic_write(out / 'manifest.json', (json.dumps(manifest, indent=1, sort_keys=True) + '\n').encode())
    return manifest


# ---------------------------------------------------------------- run -------------------------------------------

def planned_budget(samples, n_coins):
    return int(math.ceil(samples * n_coins * 2 * BUDGET_MARGIN)) + 10


def run(out, client, coins, samples=1, interval_s=DEFAULT_INTERVAL_SECONDS, now=None, wall=time.time):
    """Take `samples` samples `interval_s` apart (slots counted on client.clock). Returns (manifest, errors)."""
    now = now or datetime.now(timezone.utc)
    fetch_utc = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    stamp = now.strftime('%Y%m%dT%H%M%SZ')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lock = (out / '.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock.close()
        raise RecorderError(f'{out} is locked by another recorder run')
    try:
        previous = load_manifest(out, stamp)
        errors, added, conflicts = [], {c: 0 for c in coins}, 0
        done = skipped = attempted = failed = dead_streak = 0
        stop_reason = None
        origin = client.clock()
        try:
            for k in range(samples):
                if STOP['requested']:
                    stop_reason = 'signal'
                    break
                slot = origin + k * interval_s
                wait = slot - client.clock()
                if wait > 0:
                    client.sleep(wait)
                elif -wait >= interval_s and k:       # overran past the next slot: skip, never burst to catch up
                    skipped += 1
                    continue
                rows, errs, flag = sample_coin_rows(client, coins, wall)
                attempted += len(coins)
                failed += len(coins) - len(rows)
                errors += errs
                for coin, row in rows.items():
                    try:
                        stats = merge_ticks(out, coin, [row])
                        added[coin] += stats['added']
                        conflicts += stats['conflicts']
                        if stats['conflicts']:
                            errors.append(f'{coin}: ts {row["ts"]} differs from the stored row; stored kept')
                    except RecorderError as err:
                        failed += 1
                        errors.append(f'write {coin}: {err}')
                done += 1
                dead_streak = dead_streak + 1 if not rows else 0
                print(f"sample {k + 1}/{samples} {datetime.now(timezone.utc):%H:%M:%SZ}: {len(rows)}/{len(coins)} coins, "
                      f"{client.requests} requests", flush=True)
                if flag == 'budget':
                    stop_reason = 'request budget exhausted'
                    break
                if dead_streak >= ABORT_AFTER_DEAD_SAMPLES:
                    stop_reason = f'{dead_streak} consecutive samples with no coin recorded (blocked or API down)'
                    break
        except KeyboardInterrupt:
            stop_reason = 'interrupted'
        if stop_reason:
            errors.append(f'stopped early: {stop_reason}')
        run_entry = {'fetch_time_utc': fetch_utc, 'finished_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                     'requests': client.requests, 'samples_planned': samples, 'samples_taken': done,
                     'slots_skipped': skipped, 'interval_s': interval_s, 'coins': list(coins),
                     'coin_rows_attempted': attempted, 'coin_rows_failed': failed, 'rows_added': added,
                     'conflicts': conflicts, 'stopped_early': stop_reason,
                     'errors': errors[:MAX_LOGGED_ERRORS], 'errors_total': len(errors)}
        manifest = write_manifest(out, previous, run_entry, fetch_utc)
        return manifest, errors
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


def _on_signal(signum, _frame):
    STOP['requested'] = True
    raise KeyboardInterrupt


def parse_coins(text):
    coins = [c.strip().upper() for c in (text or '').split(',') if c.strip()]
    unknown = sorted(set(coins) - set(COINS))
    if unknown:
        raise ValueError(f'not among the 13 R549 coins: {unknown}')
    return [c for c in COINS if c in coins] if coins else list(COINS)


def main(argv=None, fetch=http_fetch, sleep=time.sleep, clock=time.monotonic):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--out', default=str(DEFAULT_OUT), help='output directory (default data/bitstamp_ticks)')
    parser.add_argument('--only', help='comma-separated coins among the 13, e.g. BTC,ETH,HYPE (default all 13)')
    parser.add_argument('--once', action='store_true', help='one sample, then exit (the default)')
    parser.add_argument('--samples', type=int, help='number of samples')
    parser.add_argument('--duration-min', type=float, help='record for this many minutes: floor(minutes*60/interval) samples')
    parser.add_argument('--interval-s', type=float, default=DEFAULT_INTERVAL_SECONDS,
                        help=f'seconds between samples (default {DEFAULT_INTERVAL_SECONDS})')
    parser.add_argument('--min-interval', type=float, default=MIN_INTERVAL_SECONDS,
                        help=f'seconds between requests (default {MIN_INTERVAL_SECONDS}; must be >= 1.0)')
    parser.add_argument('--max-requests', type=int, help='hard request budget (default: planned samples x coins x 2 x 1.25 + 10)')
    args = parser.parse_args(argv)
    try:
        coins = parse_coins(args.only)
    except ValueError as err:
        parser.error(str(err))
    if sum([args.once, args.samples is not None, args.duration_min is not None]) > 1:
        parser.error('use only one of --once, --samples, --duration-min')
    if args.min_interval < MIN_INTERVAL_SECONDS:
        parser.error('--min-interval below 1.0 s would exceed the 1 request per second ceiling')
    if args.samples is not None and args.samples < 1:
        parser.error('--samples must be at least 1')
    if args.duration_min is not None and args.duration_min <= 0:
        parser.error('--duration-min must be positive')
    samples = 1
    if args.samples is not None:
        samples = args.samples
    elif args.duration_min is not None:
        samples = max(1, int(args.duration_min * 60 // args.interval_s))
    if samples > 1:
        need = len(coins) * 2 * args.min_interval + 2
        if args.interval_s < max(MIN_SAMPLE_INTERVAL_SECONDS, need):
            parser.error(f'--interval-s {args.interval_s:g} is shorter than one sample takes ({need:g} s for {len(coins)} coins)')
    budget = args.max_requests if args.max_requests is not None else planned_budget(samples, len(coins))
    client = Client(fetch, sleep, clock, args.min_interval, budget)
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, _on_signal)
    try:
        manifest, errors = run(args.out, client, coins, samples, args.interval_s)
    except RecorderError as err:
        print(f'record_bitstamp_ticks: {err}', file=sys.stderr)
        return 2
    last = manifest['runs'][-1]
    print(f"{last['fetch_time_utc']}: {last['samples_taken']}/{last['samples_planned']} samples, {len(coins)} coins, "
          f"{client.requests} of {budget} requests, rows added {sum(last['rows_added'].values())}")
    for err in errors[:20]:
        print(f'  WARNING {err}', file=sys.stderr)
    if len(errors) > 20:
        print(f'  ... and {len(errors) - 20} more in manifest.json', file=sys.stderr)
    bad_share = last['coin_rows_failed'] / last['coin_rows_attempted'] if last['coin_rows_attempted'] else 1.0
    return 1 if bad_share > 0.10 or last['stopped_early'] not in (None, 'interrupted', 'signal') else 0


if __name__ == '__main__':
    sys.exit(main())
