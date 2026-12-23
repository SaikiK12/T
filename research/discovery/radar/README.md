# Radar: venues, listings, funding designs and live gaps

A weekly monitor written on 2026-12-22 (RADAR unit, branch `kiro/w3-radar`). It is not a test: it registers no
round id and no lane, and it decides nothing. Its job is to spot the next funding design gap early, before it
compresses. The Kraken + Hyperliquid gap compressed within nine months (cross-coin sd 29.6 -> 9.0 bp/day,
[kraken_who_pays](../../../docs/reviews/kraken_who_pays_20261222.md)). A carry result keeps about 18% of its in-sample
level ([truth_math](../../../docs/reviews/truth_math_20261222.md)).

Code: [scripts/radar.py](../../../scripts/radar.py). Known-answer tests: [tests/test_radar.py](../../../tests/test_radar.py).
Workflow: [.github/workflows/kiro-radar.yml](../../../.github/workflows/kiro-radar.yml), Mondays 06:23 UTC and by
hand. It is on the default branch since PR #108 (2026-12-22); since 2026-12-23 it also runs `scripts/lane_health.py`
and adds a `lane_health` key to `alarms.json` ([lane health](../../../docs/reviews/lane_health_20261223.md)). By hand:

```sh
python scripts/radar.py scan      # about 6 min cold, 30 s from the same day's cache (.cache/radar/<day>/)
python scripts/radar.py report    # writes <YYYY-MM-DD>.md from scan.json (--name for another stem)
python scripts/radar.py history --long orderly --short extended   # served history of one venue pair, basket + power
python scripts/radar.py announce  # about 2 min: announcements, docs hashes, alarms.json; appends to <YYYY-MM-DD>.md
python scripts/edge_table.py      # offline: the edge-table view the machinery step reads (research/discovery/)
python scripts/radar.py machinery # about 2 min: machinery diff, M1218 alarm, dYdX wind-downs; appends to <YYYY-MM-DD>.md
python scripts/radar.py machinery --out /tmp/radar_dry   # dry run: every output goes to that folder
```

## What it scans
1. **Venue discovery.** It ranks perp venues by DefiLlama derivatives volume. That endpoint became Pro-only
   (HTTP 402 on 2026-12-22), so the radar records the refusal and ranks by DefiLlama's free open-interest overview
   (perp categories only) and CoinGecko's derivatives exchanges. It flags venues new to the top 100, or up at least
   10 places and at least by half, since the last state. On the first run it flags the top-40 venues the lab does not
   know. For each flagged venue it probes a public funding endpoint (`PROBES` in the script) and records the HTTP status,
   whether a funding field appears, the design if `lab/funding_math.py` documents it, and the access note.
2. **Live funding scan, allowed series only.** OKX (global), Bitget, Aster, dYdX and Deribit, and since the NEWVENUES
   unit (2026-12-22) Extended, Pacifica, ApeX Omni, Orderly, Aevo and Paradex, for every coin listed on at least two
   of them. Paradex funding accrues through an index, so the radar reads the index at each UTC midnight (one request
   per day and market, at most 100 markets a run) and differences it. Pacifica is throttled to one request per 3 s. For each venue pair and coin it computes:
   - the 7- and 14-day mean of (short venue's funding - long venue's funding), in bp/day per unit notional of one leg;
   - the share of positive days over the 14 days;
   - the net after a round trip of both legs (taker fee twice per leg plus the $1,000 buy and sell book walks)
     amortised over a 14-day hold, at 1x, 2x and 3x cost.

   Fees come from `lab/allvenue.py` (Aster 0/4 bp, `experiments/xfund_kaster_v1/PREREG.md:105`; the six new venues'
   entry-tier fees from their fee pages, in `FEE`). Walks come from
   `data/allvenue_books` (2026-12-21) when present, or a fresh book snapshot for the 25 best candidates. A leg-side
   with no book costs 21 bp. The candidates' fresh books are also walked at $10,000. A pair passes ("gem") when its net is above 3 bp/day and at least 70% of its days are
   positive, and the two contracts' prices agree within 5% (after a 1000x multiplier).
3. **New listings** on the allowed venues in the last 30 days: the first week's funding (mean bp/day and to which
   side it is paid).
4. **Design and terms.** Interest term, cap, interval and fees by contract, compared with `lab/funding_math.py`
   and with the last state. The listing and spec facts of the denylisted venues (Kraken, Hyperliquid main and HIP-3
   dexes, Gate, KuCoin, MEXC, Lighter, OKX EEA X-Perps) are recorded too. It also writes the census
   [venues.csv](venues.csv): products, France/EEA access, AMF leverage cap applicability, fees, funding design,
   collateral yield ([terms.csv](../../../docs/reviews/eea_yield_20261222/terms.csv), read only), date and source.
5. **State.** [state.json](state.json) holds the ranks, listings and design of the last run, so 'new' means new
   since then. [scan.json](scan.json) holds the latest scan's inputs to the report.

## The denylist rule
Frozen forward lanes reserve venue funding and price data after their freeze dates. [denylist.csv](denylist.csv)
lists them, one row per (venue, coin set, data kind, start, end, lane). Each row cites the PREREG line of the
lane's venue set and the source of its end date ([pending_power table](../../../docs/reviews/pending_power_20261222/table.csv)).
A coin set is `all`, a `|` list, or `file:<symbols.csv>` (its `key` column and the venue's own column). A missing file
reserves every coin.

`radar.guard(venue, coin, start, end, kind)` raises `Reserved` before any funding, gap, P&L, premium, price or book
statistic on a reserved series. `guard_contract()` also guards a contract that copies another venue's rate: Extended's
RFQ markets pay Binance's or Hyperliquid's current rate as it is, so they count as those reserved series. It runs before each fetch of funding history and before each pair statistic and book
walk. On a reserved venue the radar reads only process facts: listings, delistings, contract specs, funding design,
fees and terms. Whitelisted fields are kept and no funding value is stored. HIP-3 dexes count as Hyperliquid.
Measurement lanes with no decision (R224, R404, R406, R413, R420-R429, R498) reserve nothing.

On 2026-12-22 almost every venue the lab knows is reserved: Binance, Gate, KuCoin, MEXC, Kraken, Hyperliquid
(all dexes), Lighter, OKX EEA X-Perps and spot, GMX and Jupiter. Deribit is reserved until 2026-12-23 (R523), then
only on R520's 89 coins. Aster is reserved on R512's 132 coins and Bitfinex on R524's 69. **So the live gap scan
covers only non-reserved venues and new venues and listings. That is its purpose.** When a reservation ends, its
venue enters the scan by itself. When a new lane freezes, add its rows to denylist.csv before the next run.

## How to read a report
- The French summary comes first. Then gems are ranked France-open first, then by mechanism, then by net:
  - **design gap:** the long contract has no interest term and the short contract has one (Kraken's mechanism), or
    one at least 1.5 bp/day lower (Extended RWA, Paradex TradFi);
  - **clamp gap:** both carry the 0.01%/8h interest, but the long contract pulls toward it only within a narrower band
    (Orderly cap_ir +-0.01% against +-0.05%), so a negative premium passes through on the long side;
  - **inverse design:** the floorless contract is the short leg;
  - **level gap:** both legs share a design, so the gap is about who trades where.
- All figures are bp/day **per unit notional of one leg**. A 1x book posts both legs, so the return on capital is
  half. `fwd` multiplies the net by 0.18, the measured carry shrinkage, as a rough forward guide.
- **next:**
  - *propose a frozen forward lane*: a design gap open to French residents on both legs;
  - *check terms*: a pass on a venue the owner cannot use, or with unverified access;
  - *watch*: everything else.

  None of these moves money: AGENTS.md rules 5 and 6 still apply.
- A trailing 14-day gap is not an expected return. Squeezed small caps dominate the passes, and their gaps end
  abruptly, with price risk on two venues. The first run is a baseline, so the 'new since last state' flags start
  with the second run.

## Announcements and alarms (`announce`, ANNOUNCE unit, 2026-12-23)
Why: a funding-design change does what the venue's formula says, at the first settlement, and the gap then persists
until the next rule change; venues announced their changes 5 to 11 days ahead
([design_causal](../../../docs/reviews/design_causal_20261222.md)). So the announcement is the signal: an opportunity
(a gap known before it exists) or a kill signal (a change that ends an edge we hold). Code:
[scripts/radar_announce.py](../../../scripts/radar_announce.py), tests
[tests/test_radar_announce.py](../../../tests/test_radar_announce.py). The weekly job runs it after `report`.

**Sources** (`SOURCES` in the script; at most 1 request a second per host, 20 s timeouts, each venue fails soft):
- feeds: Kraken blog RSS and status page (scheduled maintenances, incidents); Binance CMS article lists (catalogs 48,
  49, 161, 157, 51); OKX `/api/v5/support/announcements`; Bybit `/v5/announcements/index` (HTTP 403 from the lab's
  host; GitHub runners may pass); Bitget `/api/v2/public/annoucements` (latest and product updates); KuCoin
  `/api/v3/announcements` (futures); Lighter `/api/v1/announcement`; dYdX governance proposals
  (`/cosmos/gov/v1/proposals` on publicnode; effective date = end of voting);
- docs pages, text-hashed: Kraken support derivatives pages (contract specs incl. EEA, fees, margin schedule,
  collateral, margining; the hash covers each page's ld+json headline, update date and summary), Hyperliquid gitbook
  `.md` (funding, fees, margin tiers, portfolio margin, margining), OKX and Bitget funding pages, MEXC announcements
  and funding pages, Gate announcements and funding pages (HTTP 403 here), Lighter, Extended, Pacifica, Orderly,
  Paradex, Aevo and dYdX docs (funding, fees, margin, changelogs);
- contract specs (process facts): Orderly `/v1/public/info` (cap_ir, floor_ir, interest, interval: R620's kill rule)
  and Kraken's PF_ instruments (the funding field names: an interest field would show).

**Classifier.** Four categories: funding formula (interest rate, premium index, clamp, cap_ir, cap/floor, interval,
impact notional, dYdX `MsgUpdatePerpetualParams`), fees and rebates, margin tiers and collateral, listings and
delistings of contracts. The title decides; the body only when the title names none (a listing notice's spec table
mentions funding and margin). Spot-only titles (spot, P2P, Earn...) get no category. It extracts the effective date (a
cued date in the body, else the title's date), the notice period (publication to effect, same day = 0) and the
contracts. A funding item names its `lab/funding_math.py` function and parameter (`FM_LINK`) and the values it states
(interval from/to, interest, clamp, cap).

**Predictions** come from the formulas, never from reserved data: `venue_daily()` runs the venue's
`lab/funding_math.py` function with the announced parameters, and `predict()` returns, for each pair with a leg on the
venue (CARRY_KHL, ORDERLY_CLAMP and one pair per mechanism class), the gap before, after and the change, at a zero
premium (structural part, the design-gap measure) and at -0.02%/8h (the clamp-gap measure, R620 PREREG.md:44), with
the realised range 0.74-1.04 x the change (design_causal's coin-level slopes). Two known answers: Kraken adding
0.01%/8h takes CARRY_KHL's structural part from 3.0 to 0 bp/day; Orderly's cap_ir at 0.05% takes R620's gap at
-0.02%/8h from 6.0 to 0.

**State and report.** [announce_state.json](announce_state.json) keeps the seen ids per feed and the page and spec
hashes, so a run reports only what is new; the first run is the baseline (the last 60 days). [announce.json](announce.json)
holds the run's classified items. The section (at most 80 lines, French summary first) is appended to the day's
`<YYYY-MM-DD>.md`, or starts that file.

### How to read alarms.json
[alarms.json](alarms.json) (`schema: radar-alarms/1`) has one entry per population strategy
([population.csv](../../allocator/population.csv)): `legs` (venue, side), `mechanism`, `gap_now_bp_day` (the formula
gap at `premium_8h`, per unit notional of one leg), `level`, `reasons`, `touching` (each new item or changed page on a
leg, with its `funding_math` link and `predicted` row) and `kill_rule` (R620: listed basket coins, cap_ir counts,
widened coins, `met`). Levels:
- **KILL**: a frozen kill rule is met (R620: cap_ir >= 0.025% on most listed basket coins). Stop the book; the lane's
  own read records KILLED.
- **ALARM**: an announcement's stated parameters make the formula gap fall by half or more (`predicted.closes`), a
  leg's docs page no longer states its design (`ASSERTS`: Hyperliquid 0.01%/8h interest, +-0.05% clamp, 0.5%/h cap;
  Extended 0.01%/8h; Orderly's clamp(I - P, cap_ir, floor_ir)), or Kraken's instruments gain an interest field. Read
  the item; the effective date says how many days are left to exit.
- **REVIEW**: a new funding, fee or margin item, a listing of a universe coin or a changed docs page touches a leg,
  without a stated value the formula can use. The owner reads it.
- **OK**: nothing new on the legs.

**Proposed allocator hook (not applied).** `lab/allocator.py` could read the file before `allocate()`:

```python
def radar_caps(path="research/discovery/radar/alarms.json", max_age_days=10, now=None):
    """{book id: weight cap} from the radar: KILL and ALARM -> 0 until the owner re-reads; REVIEW and OK -> no cap.
    A missing, unparsable or stale file (older than max_age_days) returns {} and changes nothing."""
    ...  # json.load; check schema == "radar-alarms/1" and generated_utc; {e["id"]: 0.0 for e in strategies if level in (KILL, ALARM)}
```

`scripts/allocate.py run` would then pass `venue_caps={**venue_caps, **radar_caps()}` and apply the same cap to the
rows attached to a capped book (`attach_to` in population.csv: the margin yields of CARRY_KHL). For an ALARM with a
`predicted` row, the posterior mean could also move by the formula change times the slope range before the gap closes
on the effective date. Not applied: a change in how the allocator weighs books is the owner's call.

## Machinery changes, redeemable discounts and dYdX wind-downs (`machinery`, RADAR2, 2026-12-23)
Why: each edge wears out (the carry book's net halves in about 6 months), and a new instance starts when a rule of the
market changes ([market_changelog](../../../docs/reviews/market_changelog_20261223.md)). This step turns that day's
method into a weekly one. Code: [scripts/radar_machinery.py](../../../scripts/radar_machinery.py), mounted as
`scripts/radar.py machinery`; known-answer tests [tests/test_radar_machinery.py](../../../tests/test_radar_machinery.py);
review [radar_machinery](../../../docs/reviews/radar_machinery_20261223.md). The weekly job runs
`scripts/edge_table.py` first, then this step, then the allocator. Each source fails soft; errors are listed at the end
of the section. At most 2 requests a second per host (CHANGELOG's own fetcher keeps 1 a second), 20 s timeouts.

| Step | Reads | Writes |
|---|---|---|
| edge view (`scripts/edge_table.py`) | `registry/methods.csv`, `rounds.csv`, `edge_map_links.csv`, `lane_families.csv`, `research/discovery/edge_candidates.csv` (offline) | `research/discovery/edge_table.csv`, `edge_rounds.csv`, `edge_table.md` |
| `machinery` | CHANGELOG's 43 distinct source URLs (`research/discovery/changelog_20261223.csv`, via `market_changelog.get_source`; Binance pages through its CMS API); Discourse `latest.json` of governance.aave.com, research.lido.fi, dydx.forum; DefiLlama `api.llama.fi/protocols` (watched categories, TVL >= 1 M USD) and `yields.llama.fi/pools` (TVL >= 10 M USD; identity and TVL only, no APY); CoinGecko `derivatives/exchanges/list`; Kraken Futures `instruments` (perps only); `research/discovery/edge_rounds.csv`; `registry/methods.csv`; [venues.csv](venues.csv) | `machinery_state.json` (page hashes, list ids), `machinery.json` (the run), `alarms.json` key `machinery` |
| `redeemable` (M1218) | eth_call at one block on ethereum-rpc.publicnode.com (else cloudflare-eth.com): Curve `get_dy` (ETH/stETH, stETH-ng, weETH/WETH-ng), Balancer V2 `getPoolTokens` + `queryBatchSwap` (ezETH/WETH, rsETH/WETH), rates (weETH `getRate`, Renzo `getRate`, Kelp `rsETHPrice`), Chainlink ETH/USD; Lido `wq-api.lido.fi/v2/request-time/calculate`; validatorqueue `historical_data.json` (fallback, if its last row is at most 3 days old); growthepie Ethereum median tx cost | `alarms.json` key `redeemable` |
| `winddown` | dYdX gov REST, proposals in `PROPOSAL_STATUS_VOTING_PERIOD` (messages only; no book, no price) | `alarms.json` key `machinery.dydx_winddown` |
| section | the three records above | "Nouvelles pistes de la semaine" at the end of `<YYYY-MM-DD>.md` (replaced on a rerun the same day) |

**Diff.** A page is `baseline` (never hashed), `same`, `changed` (sha256 of its normalised text: JSON re-dumped with
sorted keys, HTML reduced to visible text by `radar_announce.page_text`) or `error`. A failed week keeps last week's
hash, so it never turns into a false `changed`. A list item is new when its id was not in last week's list and, when
dated, it is dated after the previous run less one day; on the first run (no state) only items dated within 7 days
count, so undated lists (yield pools, CoinGecko) start as a baseline.

**Cell.** A changed CHANGELOG page keeps its row's own mechanism (first term, mapped one to one onto MENDELEEV's rows)
and gets `edge_table.locate()` on the row's text; a new list item gets `edge_table.classify()` and `locate()` on its
text. Both are MENDELEEV's rules, imported, not copied.

**New instance** (`new_instance: true`) needs all three: the payer row passes at least 20% of its decided rounds in
`edge_rounds.csv` (PARTIAL counts as a non-pass; 2026-12-23: financing 27%, design 22%, segmentation 32%, protocol cash
flow 40%, liquidity-for-time 33%); no method in `registry/methods.csv` names the item (whole word, keys of 3+
characters: protocol name and slug, pool project and tokens, venue name, coin; a forum topic's tickers, else its
protocol); the owner reaches both sides (CHANGELOG's `owner_reach`; DeFi assumed reachable unless the text says KYC or
permissioned; a venue needs `yes` in venues.csv; Kraken stock perps need the EEA check). Every other item is listed
with the reasons it was not flagged.

**Redeemable alarm.** d = 1e4 x (q x rate - 1) bp of notional, q the tokens bought with 1 ETH at the block, rate the
redemption value in ETH (stETH 1). W: Lido's API for stETH (finalisation of a new request), 7 days for the LRTs (the
frozen PREREG definition; d/W at 14 days, EigenLayer's minimum delay, is shown too). The level is `ALARM` when
`lab.waitprice.entry_signal(d, W, 0.679, cost, f, 0.593, 1.5)` holds, with cost = 12 bp + 10 x the median L1 tx over a
10,000 USD ticket and **f = 0**: the frozen rule's Hyperliquid funding is reserved, so the alarm fires only when the
discount alone pays the Livret A hurdle. `NO_MARKET`: a Balancer pool holds under 10 of either token; `NO_QUOTE`: the
call failed; `RESERVED`: a denylist row covers the series. Each quote passes `radar.guard()` first; the comment row at
the end of [denylist.csv](denylist.csv) records that these series are monitored.

**alarms.json keys.** `machinery` (level REVIEW when there is a new instance, else OK; pages, new instances, changed
pages, errors, `dydx_winddown`) and `redeemable` (level ALARM or OK; inputs with block, URLs and sha256; one row per
market). `strategies`, `schema` and `generated_utc` are left as `announce` wrote them, so `lab/allocator.py`
`radar_caps()` reads exactly what it read before.

## Runs
- [2026-12-22.md](2026-12-22.md): first run (RADAR unit).
- [2026-12-22b.md](2026-12-22b.md): the six new perp DEXs, their due diligence, and the Orderly clamp-gap proposal
  ([history_orderly_extended.json](history_orderly_extended.json)).
- [2026-12-23.md](2026-12-23.md): first `announce` run, the baseline (ANNOUNCE unit).

## Limits (not checked)
- Venue access from France is the lab's note (`lab/allvenue.py`, venues.csv), not legal advice.
- Bitget publishes no interest term in its API. The `lab/funding_math.py` default (0.01%/8h) is assumed when the
  scan labels a mechanism.
- Probe URLs for new venues are best guesses at public endpoints. A failed probe does not prove that no API exists.
- Venues that refuse GitHub's US runners show under `errors` in the report.
- `announce`: venues without an announcement feed (Hyperliquid, Extended, Pacifica, Orderly, Paradex, Aevo, Gate,
  MEXC) are watched by page hashes only, so the baseline cannot list their past changes. Kraken's support pages are
  hashed on their ld+json summary and update date, not the full text. Bodies are fetched for at most 10 classified
  items per venue and run. The parameter reader knows interval, interest, clamp/cap_ir and cap phrases only; other
  changes are linked to their function and left for the owner to read. Bybit and Gate answer HTTP 403 from the lab's
  host.
- `machinery`: a weekly snapshot, not M1218's three hourly checks. News pages of CHANGELOG may change for reasons
  that are not a rule change (sidebars); the flag ignores them unless the row is uncovered, and all its rows are
  covered or registered. The cell rules are keywords (MENDELEEV measured about 10% debatable rows). Coverage by name
  misses a known mechanism under a new name and can over-match a short ticker. The Balancer V2 ezETH and rsETH pools
  were empty on 2026-12-23 and Balancer's API did not answer this host, so those two assets have no executable exit
  quote until a deeper pool is added to `MARKETS`.
