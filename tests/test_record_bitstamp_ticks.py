"""Bitstamp ticker recorder (axis F): parsing, merge discipline, pacing, budget, manifest, and the workflow file.
Offline fake HTTP only; no network, no real clock."""
import csv
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from urllib.parse import urlparse

from scripts import record_bitstamp_ticks as rec

ROOT = Path(__file__).resolve().parents[1]
# Draft until the owner approves an always-on recorder: it lives with the report, not under .github/workflows.
WORKFLOW = ROOT / 'docs' / 'reviews' / 'room_20261206' / 'drafts' / 'claude-bitstamp-recorder.yml.draft'
OKX_WORKFLOW = ROOT / '.github' / 'workflows' / 'claude-okx-recorder.yml'
T0 = 1_796_576_800


def ticker_body(symbol, ts, mark='46733.9', index='46721.4', **over):
    body = {'timestamp': str(ts), 'open': '1', 'high': '2', 'low': '1', 'last': '46750', 'volume': '6463.6',
            'vwap': '44710', 'bid': '46749', 'ask': '46750', 'side': '0', 'open_24': '1', 'percent_change_24': '8.4',
            'market_type': 'PERPETUAL', 'index_price': index, 'mark_price': mark,
            'open_interest': '513.39062', 'open_interest_value': '23992792.5'}
    body.update(over)
    return body


class FakeApi:
    """Answers /ticker/<sym>/ and /funding_rate/<sym>/ like the live API on 2026-12-06. The ticker timestamp is the
    fake wall clock at the call, so every call is a new second unless `fixed_ts` is set."""

    def __init__(self, clock, fixed_ts=None):
        self.clock, self.fixed_ts = clock, fixed_ts
        self.calls = []          # (fake time, url)
        self.fail = {}           # path substring -> (status, body bytes)
        self.fail_times = {}     # path substring -> how many more failures to serve first
        self.ticker_over = {}    # symbol -> overrides
        self.funding_rate = '0'

    def __call__(self, url):
        self.calls.append((self.clock[0], url))
        path = urlparse(url).path
        for fragment, answer in self.fail.items():
            if fragment in path:
                if fragment in self.fail_times:
                    if self.fail_times[fragment] <= 0:
                        continue
                    self.fail_times[fragment] -= 1
                return answer
        ts = self.fixed_ts if self.fixed_ts is not None else T0 + int(self.clock[0])
        symbol = path.rstrip('/').split('/')[-1]
        if path.startswith('/api/v2/ticker/'):
            return 200, json.dumps(ticker_body(symbol, ts, **self.ticker_over.get(symbol, {}))).encode()
        if path.startswith('/api/v2/funding_rate/'):
            return 200, json.dumps({'funding_rate': self.funding_rate, 'timestamp': str(ts + 2),
                                    'market': symbol.upper(), 'next_funding_time': str(T0 + 25_000)}).encode()
        return 404, b'{}'

    def count(self, fragment):
        return sum(1 for _, u in self.calls if fragment in urlparse(u).path)


def make_client(api, clock, **kw):
    sleeps = []

    def sleep(seconds):
        sleeps.append(seconds)
        clock[0] += seconds

    client = rec.Client(api, sleep=sleep, clock=lambda: clock[0], min_interval=kw.pop('min_interval', 1.0),
                        max_requests=kw.pop('max_requests', 500))
    client.sleeps = sleeps
    return client


def read_csv(path):
    with Path(path).open(newline='') as handle:
        return list(csv.DictReader(handle))


class TicksTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / 'bitstamp_ticks'
        self.clock = [0.0]
        rec.STOP['requested'] = False

    def go(self, api=None, coins=('BTC', 'ETH'), samples=1, interval=300, **kw):
        api = api or FakeApi(self.clock)
        client = make_client(api, self.clock, **kw)
        manifest, errors = rec.run(self.out, client, list(coins), samples, interval,
                                   wall=lambda: T0 + self.clock[0])
        return api, client, manifest, errors

    # ---- parsing ---------------------------------------------------------------------------------------------
    def test_ticker_parse_keeps_api_text_and_requires_a_perpetual(self):
        row, why = rec.parse_ticker(ticker_body('btcusd-perp', T0, mark='46733.89997982'))
        self.assertIsNone(why)
        self.assertEqual((row['ts'], row['mark'], row['index'], row['bid'], row['ask'], row['last'], row['open_interest']),
                         (str(T0), '46733.89997982', '46721.4', '46749', '46750', '46750', '513.39062'))
        self.assertIsNone(rec.parse_ticker(ticker_body('btcusd', T0, market_type='SPOT'))[0])

    def test_ticker_parse_rejects_bad_numbers_and_missing_fields(self):
        for bad in ({'mark_price': 'nan'}, {'index_price': '0'}, {'bid': ''}, {'ask': None}, {'timestamp': 'x'},
                    {'mark_price': 'inf'}):
            with self.subTest(bad=bad):
                self.assertIsNone(rec.parse_ticker(ticker_body('btcusd-perp', T0, **bad))[0])
        self.assertIsNone(rec.parse_ticker([1, 2])[0])

    def test_missing_open_interest_is_blank_not_fatal(self):
        body = ticker_body('btcusd-perp', T0)
        del body['open_interest']
        row, why = rec.parse_ticker(body)
        self.assertIsNone(why)
        self.assertEqual(row['open_interest'], '')

    def test_funding_parse(self):
        good, why = rec.parse_funding({'funding_rate': '-0.000123', 'timestamp': '5', 'next_funding_time': '9'})
        self.assertEqual(good, {'funding_rate': '-0.000123', 'funding_ts': '5', 'next_funding_time': '9'})
        for bad in ({'funding_rate': 'x', 'timestamp': '5', 'next_funding_time': '9'},
                    {'funding_rate': '0', 'timestamp': '5'}, 'nope'):
            self.assertIsNone(rec.parse_funding(bad)[0])

    # ---- one-shot --------------------------------------------------------------------------------------------
    def test_one_shot_writes_one_row_per_coin_with_the_documented_columns(self):
        api, client, manifest, errors = self.go()
        self.assertEqual(errors, [])
        self.assertEqual(client.requests, 4)           # 2 coins x (ticker + funding_rate)
        rows = read_csv(self.out / 'BTC.csv')
        self.assertEqual(list(rows[0]), rec.CSV_HEADER)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r['mark'], r['index'], r['bid'], r['ask'], r['last'], r['open_interest'], r['funding_rate']),
                         ('46733.9', '46721.4', '46749', '46750', '46750', '513.39062', '0'))
        self.assertEqual(r['next_funding_time'], str(T0 + 25_000))
        self.assertTrue(r['ts'].isdigit() and r['fetch_unix'].isdigit() and r['funding_ts'].isdigit())
        self.assertEqual(sorted(p.name for p in self.out.glob('*.csv')), ['BTC.csv', 'ETH.csv'])

    def test_every_request_is_a_get_on_the_one_host_with_no_query_and_a_safe_path(self):
        api, _, _, _ = self.go()
        for _, url in api.calls:
            parsed = urlparse(url)
            self.assertEqual((parsed.scheme, parsed.netloc, parsed.query), ('https', 'www.bitstamp.net', ''))
            self.assertRegex(parsed.path, r'^/api/v2/(ticker|funding_rate)/[a-z]+usd-perp/$')

    def test_thirteen_coin_default_is_the_r549_list(self):
        self.assertEqual(rec.COINS, ('BTC', 'ETH', 'SOL', 'XRP', 'DOGE', 'SUI', 'ADA', 'AVAX', 'LINK', 'ENA', 'HYPE',
                                     'TAO', 'ASTER'))
        self.assertEqual(rec.parse_coins(None), list(rec.COINS))
        self.assertEqual(rec.parse_coins('hype, btc'), ['BTC', 'HYPE'])
        with self.assertRaises(ValueError):
            rec.parse_coins('BTC,WTI')

    # ---- idempotence and merge discipline ---------------------------------------------------------------------
    def test_refetching_the_same_second_changes_nothing(self):
        api = FakeApi(self.clock, fixed_ts=T0)
        self.go(api)
        before = {p.name: p.read_bytes() for p in self.out.glob('*.csv')}
        _, _, manifest, errors = self.go(api)
        self.assertEqual(errors, [])
        self.assertEqual({p.name: p.read_bytes() for p in self.out.glob('*.csv')}, before)
        self.assertEqual(manifest['runs'][-1]['rows_added'], {'BTC': 0, 'ETH': 0})
        self.assertEqual(len(manifest['runs']), 2)

    def test_a_differing_refetch_of_a_stored_second_keeps_the_stored_row_and_reports(self):
        api = FakeApi(self.clock, fixed_ts=T0)
        self.go(api)
        api.ticker_over['btcusd-perp'] = {'mark_price': '50000'}
        _, _, manifest, errors = self.go(api)
        self.assertEqual(read_csv(self.out / 'BTC.csv')[0]['mark'], '46733.9')
        self.assertEqual(manifest['runs'][-1]['conflicts'], 1)
        self.assertTrue(any('differs from the stored row' in e for e in errors))

    def test_rows_accumulate_sorted_and_a_run_never_shrinks_a_file(self):
        self.go()
        self.clock[0] += 400
        self.go()
        rows = read_csv(self.out / 'BTC.csv')
        self.assertEqual(len(rows), 2)
        self.assertLess(int(rows[0]['ts']), int(rows[1]['ts']))
        before = (self.out / 'BTC.csv').read_bytes()
        self.assertEqual(rec.merge_ticks(self.out, 'BTC', []), {'rows': 2, 'added': 0, 'conflicts': 0})
        self.assertEqual((self.out / 'BTC.csv').read_bytes(), before)       # merging nothing never rewrites or trims
        self.assertEqual(len(read_csv(self.out / 'BTC.csv')), 2)

    def test_malformed_csv_stops_that_coin_and_is_never_touched(self):
        self.out.mkdir(parents=True)
        bad = self.out / 'BTC.csv'
        bad.write_text('ts,wrong\n1,2\n')
        _, _, manifest, errors = self.go()
        self.assertEqual(bad.read_text(), 'ts,wrong\n1,2\n')
        self.assertTrue(any(e.startswith('write BTC') for e in errors))
        self.assertEqual(len(read_csv(self.out / 'ETH.csv')), 1)       # the other coin is unaffected
        self.assertEqual(manifest['runs'][-1]['coin_rows_failed'], 1)

    def test_bad_row_inside_an_existing_file_is_refused_not_repaired(self):
        self.go()
        path = self.out / 'BTC.csv'
        text = path.read_text().replace('46733.9', 'oops')
        path.write_text(text)
        self.clock[0] += 400
        _, _, _, errors = self.go()
        self.assertEqual(path.read_text(), text)
        self.assertTrue(any('bad number' in e for e in errors))

    def test_new_file_is_created_exclusively(self):
        self.out.mkdir(parents=True)
        row = {c: '1' for c in rec.CSV_HEADER}
        row['open_interest'] = row['funding_rate'] = ''
        orig = Path.exists
        # simulate a file that appears between the existence check and the create: exclusive create must refuse
        (self.out / 'SOL.csv').write_text('')
        Path.exists = lambda self_: False if self_.name == 'SOL.csv' else orig(self_)
        try:
            with self.assertRaises(FileExistsError):
                rec.merge_ticks(self.out, 'SOL', [row])
        finally:
            Path.exists = orig
        self.assertEqual((self.out / 'SOL.csv').read_text(), '')

    # ---- partial failures -------------------------------------------------------------------------------------
    def test_funding_failure_keeps_the_ticker_row_with_blank_funding(self):
        api = FakeApi(self.clock)
        api.fail['/funding_rate/ethusd-perp/'] = (404, b'{}')
        _, _, _, errors = self.go(api)
        row = read_csv(self.out / 'ETH.csv')[0]
        self.assertEqual((row['funding_rate'], row['funding_ts'], row['next_funding_time']), ('', '', ''))
        self.assertNotEqual(row['mark'], '')
        self.assertTrue(any(e.startswith('funding_rate ETH') for e in errors))
        self.assertEqual(read_csv(self.out / 'BTC.csv')[0]['funding_rate'], '0')

    def test_ticker_failure_writes_no_row_and_no_funding_call_for_that_coin(self):
        api = FakeApi(self.clock)
        api.fail['/ticker/ethusd-perp/'] = (404, b'{}')
        _, _, _, errors = self.go(api)
        self.assertFalse((self.out / 'ETH.csv').exists())
        self.assertEqual(api.count('/funding_rate/ethusd-perp/'), 0)
        self.assertTrue(any(e.startswith('ticker ETH') for e in errors))

    def test_non_json_403_is_an_error_not_retried_and_not_worked_around(self):
        api = FakeApi(self.clock)
        api.fail['/ticker/'] = (403, b'<html>challenge</html>')
        _, client, _, errors = self.go(api)
        self.assertEqual(api.count('/ticker/'), 2)                       # one attempt per coin, no retry
        self.assertEqual(api.count('/funding_rate/'), 0)
        self.assertTrue(all('HTTP 403' in e and 'bot challenge' in e for e in errors))
        self.assertEqual(list(self.out.glob('*.csv')), [])

    def test_5xx_is_retried_with_backoff_and_counted_against_the_budget(self):
        api = FakeApi(self.clock)
        api.fail['/ticker/btcusd-perp/'] = (503, b'')
        api.fail_times['/ticker/btcusd-perp/'] = 2
        _, client, _, errors = self.go(api, coins=('BTC',))
        self.assertEqual(errors, [])
        self.assertEqual(client.requests, 4)                              # 3 ticker attempts + 1 funding_rate
        self.assertEqual(len(read_csv(self.out / 'BTC.csv')), 1)

    # ---- loop, pacing, budget ---------------------------------------------------------------------------------
    def test_burst_takes_n_samples_on_slots_and_paces_requests_at_most_one_per_second(self):
        api, client, manifest, errors = self.go(coins=('BTC', 'ETH', 'HYPE'), samples=12, interval=30)
        self.assertEqual(errors, [])
        self.assertEqual(client.requests, 12 * 3 * 2)
        times = [t for t, _ in api.calls]
        self.assertTrue(all(b - a >= 1.0 - 1e-9 for a, b in zip(times, times[1:])))
        starts = [times[i] for i in range(0, len(times), 6)]
        self.assertEqual(starts, [30.0 * k for k in range(12)])           # one sample per 30 s slot
        self.assertEqual(len(read_csv(self.out / 'HYPE.csv')), 12)
        self.assertEqual(manifest['runs'][-1]['samples_taken'], 12)

    def test_a_sample_that_overruns_a_whole_slot_is_skipped_not_burst(self):
        api = FakeApi(self.clock)
        client = make_client(api, self.clock)
        real_sleep = client.sleep

        def slow(seconds):                      # the first sample costs 3 slots of extra time
            real_sleep(seconds + (100 if len(api.calls) == 1 else 0))
        client.sleep = slow
        manifest, _ = rec.run(self.out, client, ['BTC'], 6, 30, wall=lambda: T0 + self.clock[0])
        run = manifest['runs'][-1]
        self.assertGreaterEqual(run['slots_skipped'], 1)
        self.assertEqual(run['samples_taken'] + run['slots_skipped'], 6)

    def test_request_budget_is_a_hard_cap_and_partial_rows_survive(self):
        api, client, manifest, errors = self.go(coins=('BTC', 'ETH'), samples=10, interval=30, max_requests=9)
        self.assertEqual(client.requests, 9)
        self.assertEqual(api.count(''), 9)
        run = manifest['runs'][-1]
        self.assertEqual(run['stopped_early'], 'request budget exhausted')
        self.assertTrue(len(read_csv(self.out / 'BTC.csv')) >= 2)

    def test_default_budget_formula_and_cap_hold_for_the_workflow_run(self):
        self.assertEqual(rec.planned_budget(1, 13), 43)
        self.assertEqual(rec.planned_budget(12, 3), 100)                  # the burst: 72 needed, 100 allowed
        self.assertEqual(rec.planned_budget(68, 13), 2220)

    def test_run_aborts_after_three_samples_in_which_every_coin_failed(self):
        api = FakeApi(self.clock)
        api.fail['/ticker/'] = (403, b'<html>x</html>')
        _, client, manifest, _ = self.go(api, coins=('BTC', 'ETH'), samples=20, interval=30)
        self.assertEqual(manifest['runs'][-1]['samples_taken'], 3)
        self.assertEqual(client.requests, 6)
        self.assertIn('consecutive samples', manifest['runs'][-1]['stopped_early'])

    def test_interrupt_writes_the_manifest_with_the_rows_taken_so_far(self):
        api = FakeApi(self.clock)
        client = make_client(api, self.clock)
        real_sleep = client.sleep

        def interrupting(seconds):
            if len(api.calls) >= 8:
                raise KeyboardInterrupt
            real_sleep(seconds)
        client.sleep = interrupting
        manifest, _ = rec.run(self.out, client, ['BTC'], 10, 30, wall=lambda: T0 + self.clock[0])
        self.assertEqual(manifest['runs'][-1]['stopped_early'], 'interrupted')
        self.assertEqual(len(read_csv(self.out / 'BTC.csv')), manifest['runs'][-1]['samples_taken'])
        self.assertGreaterEqual(manifest['runs'][-1]['samples_taken'], 1)

    def test_second_recorder_cannot_run_while_the_lock_is_held(self):
        import fcntl
        self.out.mkdir(parents=True)
        with (self.out / '.lock').open('w') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(rec.RecorderError):
                self.go()
        self.assertEqual(list(self.out.glob('*.csv')), [])

    # ---- manifest --------------------------------------------------------------------------------------------
    def test_manifest_hashes_match_the_files_and_the_run_log_only_grows(self):
        self.go()
        self.clock[0] += 400
        _, _, manifest, _ = self.go()
        self.assertEqual(sorted(manifest['files']), ['BTC.csv', 'ETH.csv'])
        for name, info in manifest['files'].items():
            data = (self.out / name).read_bytes()
            self.assertEqual(info['sha256'], hashlib.sha256(data).hexdigest())
            self.assertEqual((info['bytes'], info['rows']), (len(data), 2))
            self.assertEqual(info['first_utc'][:4], '2026')
        self.assertEqual(len(manifest['runs']), 2)
        on_disk = json.loads((self.out / 'manifest.json').read_text())
        self.assertEqual(on_disk, manifest)

    def test_unreadable_manifest_is_renamed_aside_not_deleted(self):
        self.out.mkdir(parents=True)
        (self.out / 'manifest.json').write_text('{not json')
        self.go()
        self.assertEqual(len(list(self.out.glob('manifest.unreadable_*.json'))), 1)
        self.assertEqual(len(json.loads((self.out / 'manifest.json').read_text())['runs']), 1)

    # ---- command line ----------------------------------------------------------------------------------------
    def cli(self, *argv):
        api = FakeApi(self.clock)
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            self.clock[0] += seconds
        code = rec.main(['--out', str(self.out), *argv], fetch=api, sleep=sleep, clock=lambda: self.clock[0])
        return code, api

    def test_cli_default_is_a_single_sample_of_all_thirteen_coins(self):
        code, api = self.cli()
        self.assertEqual(code, 0)
        self.assertEqual(api.count('/ticker/'), 13)
        self.assertEqual(api.count('/funding_rate/'), 13)
        self.assertEqual(len(list(self.out.glob('*.csv'))), 13)
        code, api = self.cli('--once', '--only', 'BTC')
        self.assertEqual((code, len(api.calls)), (0, 2))

    def test_cli_duration_mode_takes_floor_samples(self):
        code, api = self.cli('--only', 'BTC,ETH', '--duration-min', '12', '--interval-s', '300')
        self.assertEqual(code, 0)
        self.assertEqual(api.count('/ticker/'), 2 * 2)                    # floor(720/300) = 2 samples

    def test_cli_refuses_unsafe_arguments(self):
        for argv in (['--min-interval', '0.9'], ['--only', 'WTI'], ['--samples', '0'], ['--samples', '2', '--once'],
                     ['--samples', '3', '--duration-min', '5'], ['--duration-min', '0'],
                     ['--samples', '2', '--interval-s', '20'],              # 13 coins need 26 s plus margin
                     ['--samples', '2', '--interval-s', '5', '--only', 'BTC']):
            with self.subTest(argv=argv), self.assertRaises(SystemExit):
                self.cli(*argv)
        self.assertEqual(list(self.out.glob('*.csv')) if self.out.exists() else [], [])

    def test_cli_burst_of_three_coins_fits_the_hundred_request_cap(self):
        code, api = self.cli('--only', 'BTC,ETH,HYPE', '--samples', '12', '--interval-s', '30')
        self.assertEqual(code, 0)
        self.assertEqual(len(api.calls), 72)
        self.assertLessEqual(len(api.calls), 100)

    def test_cli_exit_codes_flag_blocked_runs(self):
        api = FakeApi(self.clock)
        api.fail['/ticker/'] = (403, b'<html>x</html>')
        code = rec.main(['--out', str(self.out), '--only', 'BTC'], fetch=api, sleep=lambda s: None,
                        clock=lambda: self.clock[0])
        self.assertEqual(code, 1)

    def test_default_output_directory_is_gitignored(self):
        self.assertEqual(rec.DEFAULT_OUT, ROOT / 'data' / 'bitstamp_ticks')
        self.assertIn('/data/', (ROOT / '.gitignore').read_text().splitlines())


class WorkflowTextTests(unittest.TestCase):
    """The workflow is checked as text (no YAML library in the locked test environment) against the OKX recorder it
    copies, and, when PyYAML happens to be installed, by parsing it."""

    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text()
        cls.okx = OKX_WORKFLOW.read_text()

    def line(self, pattern):
        found = re.findall(pattern, self.text, re.M)
        self.assertEqual(len(found), 1, f'{pattern!r} matched {len(found)} times')
        return found[0]

    def test_permissions_concurrency_guard_and_runner_match_the_okx_recorder(self):
        for block in ('permissions:\n  contents: write\n', '  cancel-in-progress: false\n',
                      "    if: github.repository == 'SaikiK12/T'\n", '    runs-on: ubuntu-24.04\n'):
            self.assertIn(block, self.text)
            self.assertIn(block, self.okx)
        self.assertEqual(self.line(r'^concurrency:\n  group: (\S+)'), 'claude-bitstamp-recorder-single-writer')
        self.assertEqual(self.text.count('permissions:'), 1)             # one block, no extra scopes
        self.assertNotRegex(self.text, r'(actions|id-token|pull-requests|packages): ?(write|read)')

    def test_checkout_action_is_the_same_pinned_commit_as_the_okx_recorder(self):
        pin = re.search(r'actions/checkout@([0-9a-f]{40})', self.okx).group(1)
        self.assertEqual(set(re.findall(r'actions/checkout@(\S+)', self.text)), {pin})
        self.assertIn('ref: ${{ github.event.repository.default_branch }}', self.text)

    def test_triggers_are_a_cron_and_a_manual_dispatch_only(self):
        self.assertRegex(self.text, r'(?m)^on:\n  schedule:\n    - cron: \'[^\']+\'\n  workflow_dispatch:', )
        cron = self.line(r"cron: '([^']+)'")
        fields = cron.split()
        self.assertEqual(len(fields), 5)
        self.assertEqual(fields[2:], ['*', '*', '*'])
        self.assertIn('*/3', fields[1])                                   # every 3 h: one run always queued behind
        self.assertNotIn('pull_request', self.text)
        self.assertNotIn('push:', self.text)

    def test_single_writer_of_the_named_data_branch(self):
        self.assertEqual(set(re.findall(r'claude/[a-z0-9-]*data', self.text)), {'claude/bitstamp-ticks-data'})
        self.assertNotIn('claude/okx-xperp-data', self.text)
        self.assertIn('git push -q origin HEAD:claude/bitstamp-ticks-data', self.text)
        self.assertNotIn('--force', self.text)
        self.assertNotIn('push -f', self.text)

    def test_recorder_arguments_agree_with_the_script_and_leave_time_to_commit(self):
        timeout = int(self.line(r'^    timeout-minutes: (\d+)'))
        self.assertLess(timeout, 360)                                      # GitHub-hosted job ceiling
        run = self.line(r'run: (python3 scripts/record_bitstamp_ticks\.py .*)')
        self.assertIn('--out .bitstamp-data/ticks', run)
        match = re.search(r'--duration-min "?\$\{?DURATION_MIN\}?"?', run)
        self.assertIsNotNone(match)
        default = int(self.line(r"DURATION_MIN: \$\{\{ inputs\.duration_min \|\| '(\d+)' \}\}"))
        self.assertLessEqual(default + 10, timeout)                        # time left for checkout and the commit step
        self.assertGreaterEqual(default, 300)
        self.assertNotIn('--interval-s', run)                              # the script's 300 s default is the cadence
        self.assertEqual(rec.DEFAULT_INTERVAL_SECONDS, 300)
        self.assertIn('scripts/record_bitstamp_perps.py', self.text)       # realised prints for the same data branch
        self.assertIn('--out .bitstamp-data/perps', self.text)

    def test_the_manual_duration_input_is_checked_before_use(self):
        self.assertIn('^[0-9]+$', self.text)
        self.assertNotRegex(self.text, r'run:.*\$\{\{ *inputs\.')           # inputs only reach the shell through env

    def test_commit_step_runs_always_and_never_force_pushes(self):
        self.assertIn('if: always() && steps.rec.outcome != \'skipped\'', self.text)
        self.assertIn('git add -A', self.text)
        self.assertIn('if git diff --cached --quiet; then echo "nothing new"; exit 0; fi', self.text)

    def test_no_secrets_tokens_or_non_public_endpoints(self):
        self.assertNotIn('secrets.', self.text)
        self.assertNotIn('GH_TOKEN', self.text)
        self.assertNotRegex(self.text, r'(?i)api[_-]?key|authorization|bearer')

    def test_header_says_scheduled_runs_start_only_from_the_default_branch(self):
        self.assertRegex(self.text, r'(?i)default branch')
        self.assertRegex(self.text, r'(?i)merged')

    def test_yaml_parses_when_a_library_is_available(self):
        try:
            import yaml
        except ImportError:
            self.skipTest('PyYAML not installed (syntax was checked with Ruby Psych at authoring time)')
        data = yaml.safe_load(self.text)
        self.assertEqual(data['permissions'], {'contents': 'write'})
        self.assertEqual(data['concurrency']['cancel-in-progress'], False)
        self.assertIn('schedule', data[True] if True in data else data['on'])


if __name__ == '__main__':
    unittest.main()
