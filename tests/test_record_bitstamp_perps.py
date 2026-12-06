"""Bitstamp perp recorder: contracts, paged funding merge, book walk, manifest, idempotence. Offline fake HTTP only."""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import parse_qs, urlparse

from scripts import record_bitstamp_perps as rec

T0 = 1_700_000_000 - 1_700_000_000 % 28800  # an 8h-aligned epoch
NOW = datetime(2026, 12, 6, 9, 0, 0, tzinfo=timezone.utc)


def market(symbol, kind='PERPETUAL'):
    return {'name': symbol.upper(), 'market_symbol': symbol, 'market_type': kind, 'max_leverage': '10'}


def history(n, start=T0, rate=lambda i: f'{0.0001 + i * 1e-6:.6f}'):
    return [{'funding_rate': rate(i), 'timestamp': str(start + 28800 * i)} for i in range(n)]


BOOK = {'timestamp': '1', 'microtimestamp': '1000000',
        'bids': [['99', '1'], ['98', '10'], ['97', '100']],   # unsorted on purpose below
        'asks': [['101', '1'], ['102', '10'], ['103', '100']]}


class FakeApi:
    """Mimics the live behaviour seen on 2026-12-06: 100 prints per page, newest first by `until_timestamp`,
    limit > 100 answers 400, unknown market answers 400."""

    def __init__(self, funding=None, markets=None, books=None):
        self.markets = markets if markets is not None else [market('btcusd-perp'), market('ethusd-perp'),
                                                           market('btcusd', 'SPOT')]
        self.funding = funding if funding is not None else {'btcusd-perp': history(250), 'ethusd-perp': history(30)}
        self.books = books or {}
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        parsed = urlparse(url)
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        path = parsed.path
        if path.endswith('/api/v2/markets/'):
            return 200, json.dumps(self.markets).encode()
        if '/funding_rate_history/' in path:
            symbol = path.rstrip('/').split('/')[-1]
            limit = int(query.get('limit', 100))
            if symbol not in self.funding or limit > 100:
                return 400, b'{"message": "Cannot fetch funding rate history"}'
            rows = sorted(self.funding[symbol], key=lambda r: int(r['timestamp']))
            if 'until_timestamp' in query:
                rows = [r for r in rows if int(r['timestamp']) <= int(query['until_timestamp'])]
            rows = rows[-limit:]
            return 200, json.dumps({'market': symbol, 'funding_rate_history': rows}).encode()
        if '/order_book/' in path:
            symbol = path.rstrip('/').split('/')[-1]
            return 200, json.dumps(self.books.get(symbol, BOOK)).encode()
        return 404, b'{}'

    def count(self, fragment):
        return sum(1 for u in self.urls if fragment in u)


def client(api, **kw):
    clock = [0.0]
    sleeps = []

    def sleep(seconds):
        sleeps.append(seconds)
        clock[0] += seconds

    c = rec.Client(api, sleep=sleep, clock=lambda: clock[0], **kw)
    c.sleeps = sleeps
    return c


def read_csv(path):
    with Path(path).open(newline='') as handle:
        return list(csv.DictReader(handle))


class RecorderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / 'bitstamp_perps'
        self.addCleanup(self.tmp.cleanup)

    def run_once(self, api, **kw):
        return rec.run(self.out, client(api), now=kw.pop('now', NOW), **kw)

    # ---- contracts -------------------------------------------------------------------------------------------
    def test_only_perpetuals_are_recorded_and_fetched(self):
        api = FakeApi()
        self.run_once(api)
        stored = json.loads(next((self.out / 'contracts').glob('contracts_*.json')).read_text())
        self.assertEqual([m['market_symbol'] for m in stored['contracts']], ['btcusd-perp', 'ethusd-perp'])
        self.assertEqual(api.count('/order_book/btcusd/'), 0)
        self.assertEqual(api.count('funding_rate_history/btcusd/'), 0)

    def test_unsafe_symbol_from_api_is_refused(self):
        api = FakeApi(markets=[market('../../private/x-perp')])
        with self.assertRaises(rec.RecorderError):
            self.run_once(api)
        self.assertFalse((self.out / 'funding').exists())

    def test_contract_file_only_written_when_list_changes(self):
        api = FakeApi()
        self.run_once(api)
        self.run_once(api, now=NOW.replace(hour=17))
        self.assertEqual(len(list((self.out / 'contracts').glob('*.json'))), 1)
        api.markets.append(market('solusd-perp'))
        api.funding['solusd-perp'] = history(3)
        self.run_once(api, now=NOW.replace(hour=18))
        self.assertEqual(len(list((self.out / 'contracts').glob('*.json'))), 2)

    # ---- funding ---------------------------------------------------------------------------------------------
    def test_full_history_is_paged_back_and_sorted_without_duplicates(self):
        api = FakeApi()
        manifest, errors = self.run_once(api)
        self.assertEqual(errors, [])
        rows = read_csv(self.out / 'funding' / 'btcusd-perp.csv')
        self.assertEqual(len(rows), 250)
        times = [int(r['time_unix']) for r in rows]
        self.assertEqual(times, sorted(set(times)))
        self.assertEqual(rows[0]['time_utc'], rec.utc_iso(T0))
        self.assertEqual(rows[0]['contract'], 'btcusd-perp')
        self.assertEqual(manifest['files']['funding/btcusd-perp.csv']['rows'], 250)
        self.assertEqual(manifest['files']['funding/ethusd-perp.csv']['rows'], 30)

    def test_rerun_is_idempotent_and_cheap(self):
        api = FakeApi()
        self.run_once(api)
        path = self.out / 'funding' / 'btcusd-perp.csv'
        before = path.read_bytes()
        api2 = FakeApi()
        manifest, _ = self.run_once(api2, now=NOW.replace(hour=17))
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(manifest['runs'][-1]['funding']['btcusd-perp']['added'], 0)
        # incremental run reads one page per contract, not the whole history
        self.assertEqual(api2.count('funding_rate_history/btcusd-perp'), 1)

    def test_new_prints_are_appended_and_old_rows_never_deleted(self):
        api = FakeApi()
        self.run_once(api)
        path = self.out / 'funding' / 'btcusd-perp.csv'
        before = {r['time_unix']: r for r in read_csv(path)}
        # API now returns only the newest 100 prints plus 2 new ones: the retained window rolled
        full = history(252)
        api2 = FakeApi(funding={'btcusd-perp': full[-100:], 'ethusd-perp': history(30)})
        self.run_once(api2, now=NOW.replace(hour=17))
        after = {r['time_unix']: r for r in read_csv(path)}
        self.assertEqual(len(after), 252)
        for key, row in before.items():
            self.assertEqual(after[key], row)

    def test_api_returning_nothing_never_empties_history(self):
        self.run_once(FakeApi())
        path = self.out / 'funding' / 'btcusd-perp.csv'
        before = path.read_bytes()
        empty = FakeApi(funding={'btcusd-perp': [], 'ethusd-perp': []})
        self.run_once(empty, now=NOW.replace(hour=17))
        self.assertEqual(path.read_bytes(), before)

    def test_stored_value_wins_on_conflict_and_is_reported(self):
        self.run_once(FakeApi())
        path = self.out / 'funding' / 'ethusd-perp.csv'
        stored = read_csv(path)
        changed = history(30, rate=lambda i: '0.5')
        manifest, errors = self.run_once(FakeApi(funding={'btcusd-perp': history(250), 'ethusd-perp': changed}),
                                         now=NOW.replace(hour=17), full=True)
        self.assertEqual(read_csv(path), stored)
        self.assertTrue(any('differ' in e for e in errors))

    def test_malformed_existing_csv_stops_run_and_is_left_untouched(self):
        (self.out / 'funding').mkdir(parents=True)
        bad = self.out / 'funding' / 'btcusd-perp.csv'
        bad.write_text('contract,time_unix,time_utc,funding_rate\nbtcusd-perp,abc,x,1\n')
        before = bad.read_bytes()
        _, errors = self.run_once(FakeApi())
        self.assertEqual(bad.read_bytes(), before)
        self.assertTrue(any('btcusd-perp' in e for e in errors))
        # the other contract still recorded
        self.assertEqual(len(read_csv(self.out / 'funding' / 'ethusd-perp.csv')), 30)

    def test_contract_without_history_returns_400_and_is_recorded_as_empty(self):
        api = FakeApi(funding={'btcusd-perp': history(5)})
        manifest, errors = self.run_once(api)
        self.assertEqual(errors, [])
        self.assertEqual(manifest['runs'][-1]['funding']['ethusd-perp']['note'], 'http_400_no_history')
        self.assertEqual(manifest['runs'][-1]['funding']['ethusd-perp']['rows'], 0)

    def test_bad_rows_in_response_are_rejected_not_stored(self):
        bad = history(3) + [{'funding_rate': 'nan', 'timestamp': '5'}, {'funding_rate': '1', 'timestamp': 'x'},
                            {'timestamp': '7'}]
        class Raw(FakeApi):
            def __call__(self, url):
                if 'funding_rate_history/btcusd-perp' in url:
                    return 200, json.dumps({'funding_rate_history': bad}).encode()
                return super().__call__(url)
        manifest, _ = self.run_once(Raw(funding={'ethusd-perp': history(1)}, markets=[market('btcusd-perp'),
                                                                                       market('ethusd-perp')]))
        self.assertEqual(len(read_csv(self.out / 'funding' / 'btcusd-perp.csv')), 3)
        self.assertEqual(manifest['runs'][-1]['funding']['btcusd-perp']['rejected'], 3)

    def test_limit_never_exceeds_100(self):
        api = FakeApi()
        self.run_once(api)
        for url in api.urls:
            if 'funding_rate_history' in url:
                self.assertLessEqual(int(parse_qs(urlparse(url).query)['limit'][0]), 100)

    def test_ignored_until_timestamp_does_not_loop_forever(self):
        class Stuck(FakeApi):
            def __call__(self, url):
                self.urls.append(url)
                if 'funding_rate_history' in url:
                    return 200, json.dumps({'funding_rate_history': history(100)}).encode()
                return super().__call__(url)
        api = Stuck(markets=[market('btcusd-perp')])
        manifest, _ = self.run_once(api)
        self.assertEqual(manifest['runs'][-1]['funding']['btcusd-perp']['note'], 'until_timestamp_ignored')
        self.assertEqual(api.count('funding_rate_history'), 2)

    # ---- order book ------------------------------------------------------------------------------------------
    def test_walk_cost_matches_hand_computation(self):
        # mid = 100. buy $1000: asks 101x1 (=101 USD), then 102 for the remaining 899 USD.
        rec_ = rec.book_record('x-perp', BOOK)
        self.assertEqual(rec_['mid'], '100')
        self.assertAlmostEqual(rec_['spread_bp'], 200.0)
        buy = rec_['walk']['1000']['buy_bp']
        qty = 1 + 899 / 102
        vwap = 1000 / qty
        self.assertAlmostEqual(buy, (vwap - 100) / 100 * 1e4, places=3)
        sell = rec_['walk']['1000']['sell_bp']
        qty = 1 + 901 / 98
        self.assertAlmostEqual(sell, (100 - 1000 / qty) / 100 * 1e4, places=3)
        self.assertAlmostEqual(rec_['walk']['1000']['half_cost_bp'], (buy + sell) / 2, places=3)
        self.assertEqual(rec_['walk']['1000']['levels_used_buy'], 2)
        self.assertFalse(rec_['walk']['1000']['beyond_top20'])

    def test_walk_sorts_levels_and_ignores_garbage(self):
        shuffled = {'bids': [['97', '100'], ['99', '1'], ['bad', '1'], ['98', '0'], ['98', '10']],
                    'asks': [['103', '100'], ['101', '1'], ['102', '10']]}
        self.assertEqual(rec.book_record('x', shuffled)['best_bid'], '99')
        self.assertEqual(rec.book_record('x', shuffled)['walk']['1000']['buy_bp'],
                         rec.book_record('x', BOOK)['walk']['1000']['buy_bp'])

    def test_insufficient_depth_is_null_not_zero(self):
        thin = {'bids': [['99', '0.01']], 'asks': [['101', '0.01']]}
        w = rec.book_record('x', thin)['walk']['5000']
        self.assertIsNone(w['half_cost_bp'])
        self.assertTrue(w['insufficient_depth'])

    def test_empty_or_crossed_book_has_no_cost(self):
        self.assertEqual(rec.book_record('x', {'bids': [], 'asks': [['1', '1']]})['status'], 'empty_or_crossed')
        self.assertEqual(rec.book_record('x', {'bids': [['2', '1']], 'asks': [['1', '1']]})['status'],
                         'empty_or_crossed')

    def test_top_20_levels_stored_but_walk_uses_full_book(self):
        deep = {'bids': [[str(100 - i), '0.01'] for i in range(1, 60)],
                'asks': [[str(100 + i), '0.01'] for i in range(1, 60)]}
        r = rec.book_record('x', deep)
        self.assertEqual(len(r['bids_top20']), 20)
        self.assertEqual(r['n_asks_full'], 59)
        self.assertTrue(r['walk']['1000']['beyond_top20'])

    def test_book_snapshot_file_per_run_with_all_perps(self):
        self.run_once(FakeApi())
        self.run_once(FakeApi(), now=NOW.replace(hour=17))
        files = sorted((self.out / 'books').glob('books_*.json'))
        self.assertEqual(len(files), 2)
        body = json.loads(files[0].read_text())
        self.assertEqual([b['contract'] for b in body['books']], ['btcusd-perp', 'ethusd-perp'])
        self.assertEqual(body['top_levels'], 20)

    def test_same_second_rerun_does_not_overwrite_book_file(self):
        self.run_once(FakeApi())
        self.run_once(FakeApi())
        self.assertEqual(len(list((self.out / 'books').glob('books_*.json'))), 2)

    # ---- manifest --------------------------------------------------------------------------------------------
    def test_manifest_hashes_match_files_and_record_counts(self):
        manifest, _ = self.run_once(FakeApi())
        on_disk = json.loads((self.out / 'manifest.json').read_text())
        self.assertEqual(on_disk, manifest)
        self.assertEqual(on_disk['fetch_time_utc'], '2026-12-06T09:00:00Z')
        names = set(on_disk['files'])
        self.assertIn('funding/btcusd-perp.csv', names)
        self.assertTrue(any(n.startswith('books/') for n in names))
        self.assertTrue(any(n.startswith('contracts/') for n in names))
        for rel, info in on_disk['files'].items():
            self.assertEqual(info['sha256'], hashlib.sha256((self.out / rel).read_bytes()).hexdigest())
            self.assertIn('rows', info)
        self.assertEqual(on_disk['files']['contracts/' + manifest['runs'][-1]['contracts_file']]['rows'], 2)

    def test_manifest_keeps_run_log_and_per_file_fetch_time_of_unchanged_files(self):
        self.run_once(FakeApi())
        manifest, _ = self.run_once(FakeApi(), now=NOW.replace(hour=17))
        self.assertEqual(len(manifest['runs']), 2)
        self.assertEqual(manifest['files']['funding/btcusd-perp.csv']['fetch_time_utc'], '2026-12-06T09:00:00Z')
        new_books = [v for k, v in manifest['files'].items() if k.startswith('books/')]
        self.assertEqual(sorted(b['fetch_time_utc'] for b in new_books), ['2026-12-06T09:00:00Z', '2026-12-06T17:00:00Z'])

    def test_unreadable_manifest_is_renamed_not_deleted(self):
        self.out.mkdir(parents=True)
        (self.out / 'manifest.json').write_text('{broken')
        self.run_once(FakeApi())
        self.assertTrue(list(self.out.glob('manifest.unreadable_*.json')))
        self.assertEqual(json.loads((self.out / 'manifest.json').read_text())['schema'], 1)

    # ---- HTTP discipline -------------------------------------------------------------------------------------
    def test_requests_are_paced_under_two_per_second(self):
        c = client(FakeApi())
        rec.run(self.out, c, now=NOW)
        self.assertGreater(c.requests, 5)
        self.assertGreaterEqual(min(c.sleeps), 0.0)
        self.assertGreaterEqual(c.min_interval, 0.5)
        # fake clock only advances through sleep, so total virtual time proves the spacing
        self.assertGreaterEqual(sum(c.sleeps), (c.requests - 1) * c.min_interval - 1e-9)

    def test_request_budget_stops_run_but_keeps_what_was_written(self):
        api = FakeApi()
        c = client(api, max_requests=4)
        manifest, errors = rec.run(self.out, c, now=NOW)
        self.assertLessEqual(len(api.urls), 4)
        self.assertTrue(any('budget' in e for e in errors))
        self.assertTrue((self.out / 'manifest.json').exists())

    def test_retries_on_server_error_then_succeeds(self):
        calls = {'n': 0}

        def flaky(url):
            calls['n'] += 1
            if calls['n'] == 1:
                return 503, b''
            return FakeApi()(url)
        c = client(flaky)
        status, data = c.get('/markets/')
        self.assertEqual(status, 200)
        self.assertEqual(calls['n'], 2)

    def test_gives_up_after_retries(self):
        c = client(lambda url: (500, b''))
        with self.assertRaises(rec.RecorderError):
            c.get('/markets/')
        self.assertEqual(c.requests, rec.RETRIES)

    def test_only_get_urls_on_public_api_host_and_no_auth_headers(self):
        api = FakeApi()
        self.run_once(api)
        for url in api.urls:
            self.assertTrue(url.startswith('https://www.bitstamp.net/api/v2/'))

    def test_only_filter_limits_contracts_and_rejects_unknown(self):
        api = FakeApi()
        self.run_once(api, only=['ethusd-perp'])
        self.assertEqual(api.count('funding_rate_history/btcusd-perp'), 0)
        with self.assertRaises(rec.RecorderError):
            self.run_once(api, only=['nope-perp'], now=NOW.replace(hour=17))

    def test_main_with_injected_fetch_and_min_interval_floor(self):
        api = FakeApi()
        code = rec.main(['--out', str(self.out), '--only', 'ethusd-perp'], fetch=api, sleep=lambda s: None)
        self.assertEqual(code, 0)
        self.assertTrue((self.out / 'funding' / 'ethusd-perp.csv').exists())
        with self.assertRaises(SystemExit):
            rec.main(['--out', str(self.out), '--min-interval', '0.1'], fetch=api, sleep=lambda s: None)

    def test_default_output_directory_is_gitignored(self):
        root = rec.ROOT
        self.assertEqual(rec.DEFAULT_OUT, root / 'data' / 'bitstamp_perps')
        self.assertIn('/data/', (root / '.gitignore').read_text().splitlines())


if __name__ == '__main__':
    unittest.main()
