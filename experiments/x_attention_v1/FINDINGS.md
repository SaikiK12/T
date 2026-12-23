# FINDINGS: x_attention_v1 (R863), Wikipedia-pageview attention, 2026-12-23

**Verdict: NULL0.** All 9 regression tests and the book test (H3) are NULL; none is REVERSED. 10 trials.
PREREG sha256 `17143e24…` frozen and committed in `1803e7a96` before any return was read; one read at
2026-12-23 03:51Z (`results/.read_started`); the runner ran once, unchanged since the freeze commit. Program trials at
the freeze: 9,786,715 (`registry.program_trials()`); nothing here comes near a program-level bar.

## Data checks (before reading any verdict)
- Pageviews, second source: the Wikimedia daily dump `pageview_complete/2024/2024-03/pageviews-20240304-user.bz2`
  (549 MB, streamed, not kept; sha256 `a23f7f78…`, fetched 03:53-03:55Z) gives the same user all-access count as the
  REST API for **13 of 13** coin articles found in it on 2024-03-04 (Bitcoin 15,014, Ethereum 2,239, Binance 3,333,
  ...; `data/attention_wiki_20261223/check/second_source_20240304.csv`). One day only; other days are not checked.
- Prices: Binance perp daily closes (klines_1h, 23:00 bar) against e_longhist (Bitstamp BTC, Coinbase ETH), weekly
  log returns 2021-2026, 299 weeks: correlation 0.99994 / 0.99997, mean absolute difference 6.3 bp per week for both.
- Read filters: e_longhist `day < 2020-01-01` or `2021-01-01 <= day < 2026-10-01`; klines and funding
  `t < 2026-10-01`; pageview requests end 2026-09-30. The 2020 reserved sample was never loaded.
- Coverage: 18 coins enter the panel (ATOM's article starts 2026-04-10: no eligible week; VET has no article).
  6,237 coin-weeks with a 1-week target, 6,109 with the 4-8 week target; 499 BTC weeks, 487 ETH weeks
  (2016-02..2026-09, 2020 targets excluded).

## Tests (`results/decision.json`; slope b = log return per 1 sd of real-time z)
| Test | b | t | n | Verdict |
|---|---|---|---|---|
| H1a BTC next week (NW 4) | +0.64% | 1.03 | 499 | NULL |
| H1b ETH next week (NW 4) | +1.51% | 1.49 | 487 | NULL |
| H1c panel next week (week clusters, 499) | +0.79% | 1.51 | 6,237 | NULL |
| H2a BTC weeks 4-8 (NW 8) | +2.12% | 1.05 | 488 | NULL (sign opposite to a reversal) |
| H2b ETH weeks 4-8 (NW 8) | +3.87% | 1.17 | 479 | NULL (same) |
| H2c panel weeks 4-8 (Driscoll-Kraay 8) | +1.06% | 0.43 | 6,109 | NULL (same) |
| S1 panel next week, week fixed effects | +0.41% | 1.40 | 6,061 | NULL |
| S2a BTC next week, 7-language attention | +0.49% | 0.84 | 499 | NULL |
| S2b ETH next week, 7-language attention | +1.00% | 1.05 | 487 | NULL |

Descriptive (no trials): the positive sign lives in 2016-2019, near Liu-Tsyvinski's sample (2011-2018), and is gone
after 2021:
| Window | BTC b (t) | ETH b (t) | Panel b (t) | Panel weeks 4-8 b (t) |
|---|---|---|---|---|
| 2016-02..2019-12 | +1.55% (1.54) | +2.88% (1.75) | +1.49% (1.73), 1,001 coin-weeks | +3.00% (1.13) |
| 2021-01..2026-09 | -0.15% (-0.28) | +0.16% (0.17) | +0.67% (1.12), 5,236 | -0.06% (-0.03) |
| 2026-01..2026-09 | | | +0.32% (0.40), 644 | |
H1c with Driscoll-Kraay lag 4: t 1.56 (same answer as week clusters).

**Power, planned vs realised.** The PREREG planned MDEs of 1.25% (BTC), 1.65% (ETH) and 1.11% (panel) per sd. The
realised standard errors give MDE = 2.8 x SE = 1.73%, 2.84% and 1.46%: the panel's design effect was larger than the
assumed 4.4. A true slope equal to the panel point estimate (+0.79% per sd) would be detected with 33% power. Whole-
sample CI95: BTC -0.57..+1.85%, ETH -0.48..+3.50%, panel -0.23..+1.82%, so the tests cannot exclude an effect of
about 1.5% per sd. For 2021-2026 alone, BTC's CI95 (-1.19..+0.89%) excludes ATLAS-T's working size of 1.2% per sd;
ETH's (-1.63..+1.95%) and the panel's (-0.50..+1.84%) do not.

## Book (H3; BTC+ETH equal weight, Binance perps, 2021-05-01..2026-09-30, 1,979 days; `results/books.csv`)
| Book, 2x costs | net bp/day | Sharpe (ann.) | max DD | month skew | best 10% of months / sum of up months | sum of months without the best 10% | worst month |
|---|---|---|---|---|---|---|---|
| Attention long/flat | 0.67 | 0.07 | 56% | 1.46 | 65% | -121% | -21% |
| Always-long 1x | 4.67 | 0.28 | 77% | 0.40 | 45% | -136% | -41% |
| R800 trend (BLEND_LF) | 3.03 | 0.46 | 39% | 1.70 | 59% | -55% | -10% |
- H3 at 2x: alpha on always-long **-1.27 bp/day (NW t -0.40)**, beta 0.41; minus trend -2.36 bp/day (t -0.75); net
  0.67 bp/day is below cash (1.13). At 1x / 3x: net 0.88 / 0.45, alpha -1.05 (t -0.33) / -1.48 (t -0.47). NULL.
- Exposure: in the market 41% (BTC) and 38% (ETH) of days (z > 0 is less common than z < 0: attention spikes are
  short). Funding paid 1.0-1.1 bp/day, costs 0.40-0.46 bp/day at 2x.
- The owner's "big gains, small losses": the attention book has positive month skew (1.46) and a smaller worst month
  than holding, but less money than either comparator; R800's trend rule has a better profile on every column except
  the mean (always-long). Every book here lives on its best months: without the best 10% of months, all three lose.
- Spot 2015-07..2019-12 (descriptive, e_longhist, 24 bp per side at 2x): attention 15.4 bp/day vs always-long 27.7,
  Sharpe 1.20 vs 1.31, skew 2.44 vs 1.52.
- H3 was a futility screen (alpha MDE about 10.4 bp/day): its NULL does not prove a zero edge, but the point estimate
  is negative.

## Forecasts
F408 (H1c SUPPORTED, p 0.15) resolved 0 by F411; F409 (H2c SUPPORTED, p 0.10) resolved 0 by F412; F410 (H3
SUPPORTED, p 0.05) resolved 0 by F413.

## What this changes
- M937 is TESTED: NULL0 (R863). M092's attention input now has an unrevised source (this dataset); its other inputs
  (token supply, active addresses, holder concentration) stay BLOCKED.
- No forward lane: with a 2021-2026 slope of about zero for BTC and ETH and a book below cash, a forward test would
  need years to detect the 2016-2019 size (about 1.5% per sd at sd 10%: 2.8 x 10% / 1.5% squared = 350 weeks).
- New dataset `data/attention_wiki_20261223` (pool): daily pageviews of 19 coin articles with redirects, 2015-07 to
  2026-09, plus BTC/ETH in 6 other languages; reusable as a control or a state variable by other lanes.

## Not checked
Liu-Tsyvinski's attention tables (not read); Google Trends and Twitter counts; intraday or daily timing; a short side;
coin articles in other languages for the alts; pageview second-source days other than 2024-03-04; whether automated
traffic misclassified as `user` inflates spikes.

## Checks run (on 3a8e385cf)
Guards `frozen_inputs_check`, `append_only_check`, `precommit_guard`, `catalog --check`, `carte --check`: clean.
`tests.test_x_attention` (9 KATs) and `tests.test_doc_indexes`: OK. `python -m lab integrity`: 1 error, the baseline
SIDECAR_INVALID of `experiments/parting_v1/PREREG.sha256`. Fast suite (`lab check --suite fast`, 5,087 tests, 738 s):
3 failures (test_websearch, test_repo_audit_and_five_families, test_100_enhancements) and 7 errors (no pytest:
test_big_trend, test_big_trend_fwd, test_noise_area, test_squeeze_up, test_rulebook; no openssl: test_m090_capture,
test_record_m090_content), all baseline classes outside this diff. Frozen inputs re-hashed after the run: titles.json,
views_daily.csv.gz and lab/attention.py equal the PREREG's sha256; `prereg.verify()` passes.
