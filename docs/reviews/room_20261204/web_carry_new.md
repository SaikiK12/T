# Web research: new structural payers in perp / funding / basis markets, 2026 (read-only scout)

- **Scope.** One new file, no other edit. No orders, accounts, credentials, logins or purchases. Public pages and
  unauthenticated public APIs only. Fetched 2026-12-06 UTC (sandbox clock).
- **Read first, not repeated:** `mechanism_map.md`, `reflection_20261125_census.md`, `miss_audit_20261201.md`,
  `STRATEGY_BOOK.md`; also `room_20261125d/scout_rates.md`, `venue_access_fr_20261110.md`, and the lab's M480/R412/R413
  (Boros lock), M488/R419 (Coinbase EEA), R441/R443 (OKX X-Perps), L2 (pre-IPO conversion), R518 (HIP-3 deployers).
- **Status of every number I computed.** They come from ad hoc scripts run in `/tmp` on public APIs. They are
  reconnaissance, not registered trials (AGENTS.md rule 1), and must not be cited as lab results. Short windows (26-33 days),
  in sample, funding legs only (no price legs), crude costs. The scripts were not saved.
- **Data held in this checkout.** `docs/provenance/*.json` exist for boros_hist, hyperliquid, deribit_perps, kraken_hist,
  xyz_*, but `data/` holds only `oracle_echo` and `rth_night` here, so I could not confirm the files are on disk.
- **Marking.** UNVERIFIED = secondary source only (news, aggregator, vendor blog) or a snippet I could not open on the
  primary page. Quotes are under 25 words each.

## Verdict first

Nothing here is material at EUR 2-10k next to the lab's A1 stake (EUR 2,000). Best case across the five candidates is
roughly EUR 100-300 a year of extra net income, and most of it sits under the lab's cash hurdle (4.13%/yr) once costs
and price legs are counted. One finding corrects a premise in the lab's own notes:

**The census claim "no new floorless crypto venue is coming" (`reflection_20261125_census.md` §2-3,
`mechanism_map.md` funding row) is wrong for 2026.** Bitstamp by Robinhood runs MiFID perps (launched 2026) whose
published funding has no 0.01%/8 h floor term (C1). It was not in the census, and `grep -i bitstamp` over docs,
registry and research finds no perp or funding entry for it. It also has the cheapest published fees of any EEA perp
venue I found.

Cheapest no-regret action: Bitstamp's funding history endpoint returns only the last 100 prints (about 33 days) and
rolls. A snapshot job that appends it weekly costs nothing and preserves data that cannot be rebuilt later.

## Ranking (prior P(real) x EUR/yr / hours)

"Real" = the payer persists and the net result at executable costs beats cash (4.13%/yr) over a forward 60-90 day read.
EUR/yr = value if true at a EUR 5k stake, my assumption, ranges not measured.

| Rank | Candidate | P(real) | EUR/yr if true | Hours to decide | P x EUR / h |
|---|---|---|---|---|---|
| 1 | C3 Bitstamp TradFi-perp funding premium vs xyz / Deribit | 0.10 | 150-450 (mid 300) | 5 | 6.0 |
| 2 | C2 Boros spread markets (HL-Gate), short-spread premium | 0.15 | 80-250 (mid 150) | 4 | 5.6 |
| 3 | C1 Bitstamp crypto perps as a floorless EEA leg | 0.20 | 0-150 (mid 100) | 6 | 3.3 |
| 4 | C4 Deribit/Coinbase merger: 153 perps incl. equities | 0.10 | 40-120 (mid 80) | 4 | 2.0 |
| 5 | C5 Pre-IPO perps, new listing venues | 0.05 | 50-150 (mid 100) | 6 | 0.8 |

C1 ranks third on the formula but is the only one that changes a lab premise and lowers the cost of a leg the lab
already trades. Treat the recorder (above) as independent of the ranking.

---

## C1. Bitstamp by Robinhood crypto perps: a floorless MiFID MTF leg

- **Rule and URL.**
  - Venue and regime: MiFID, operated on an MTF by Bitstamp (Slovenia). Robinhood's KID says the product is "traded on
    the trading venue operated by Bitstamp" ([KID](https://cdn.robinhood.com/assets/robinhood/legal/crypto_perpetuals_futures_kid_eu.pdf)).
    Launch notice, BTC, ETH, SOL, DOGE, XRP, SUI, ADA, AVAX, LINK, HYPE first, 10x cap
    ([blog](https://blog.bitstamp.net/post/bitstamp-by-robinhood-announces-general-launch-for-crypto-perpetual-futures-for-institutional-and-retail-investors/)).
  - Funding: the KID says buyers and sellers pay every eight hours from the gap between the product price and the
    underlying. It gives no formula. The contract-specification page
    (`bitstamp.net/derivatives/perpetual-futures/trading-information/`) is JavaScript-rendered and returned nothing to
    me. **The premium and interest formula is UNVERIFIED.**
  - Observed behaviour, public API, primary: `https://www.bitstamp.net/api/v2/funding_rate_history/btcusd-perp/` and the
    same for other `-perp` symbols (100 prints each, 2026-11-03 to 2026-12-06). Prints range from -0.05% to +0.06%
    per 8 h; 25-49% of prints are exactly 0. BTC averages 6.3%/yr, ETH 1.7%, ADA -2.9%, SOL -5.1%, TAO -11%, against
    Hyperliquid's 7.0 / 5.1 / -6.4 / 2.0 / 3.0% over the same windows (my sums of HL hourly `fundingRate`). A
    floor venue would show a 10.95%/yr minimum while the premium sits in its band; Bitstamp does not.
  - Fees: "-0.5 bps maker rebate / 1.5 bps taker fee" (search snippet of
    [bitstamp.net/perpetual-futures](https://www.bitstamp.net/perpetual-futures/); I could not open the page).
    The Robinhood-side fee schedule is not read.
- **Who is forced to pay, and why.** On floor venues (Hyperliquid and the rest of the census) longs pay the 0.01%/8 h
  interest term whenever the premium sits in the band. Bitstamp does not charge it. Where Bitstamp funding is below
  Hyperliquid's, a long-Bitstamp / short-Hyperliquid pair receives the difference. This is the A1 mechanism
  (`mechanism_map.md` funding row) on a venue the lab does not hold.
- **Barrier.**
  - MiFID retail appropriateness test, and Robinhood Europe's perps need "eligible" users. Robinhood publishes a
    French-language specific-information document for the perps
    ([FR SID](https://cdn.robinhood.com/assets/robinhood/legal/historical/specific_information_document_fr_2026-06-30-143321.pdf)),
    which suggests France is served. Whether a French resident can open the perps account is **not verified**.
  - France: the AMF amended its CFD decision on 2026-11-19 to cover crypto perpetuals sold to non-professional clients
    (UNVERIFIED, secondary: [forextraders](https://forextraders.com/forex-news/frances-amf-brings-crypto-perpetual-futures-under-retail-cfd-rules/),
    [TradingView](https://www.tradingview.com/news/invezz:49ee2f466094b:0-amf-caps-leverage-on-crypto-perpetuals-sold-to-french-retail-investors/)).
    Reported conditions: leverage limits, account-level close-out at 50% of initial margin, negative balance protection,
    no monetary or non-monetary benefits (a maker rebate may fall under this; UNVERIFIED), and a 10x cap on MTF-traded
    perps. The ESMA statement of 2026-02-24 it rests on is
    [primary](https://www.esma.europa.eu/sites/default/files/2026-02/ESMA35-243228190-8024_-_Public_statement_on_derivatives_in_scope_of_the_CFD_product_intervention_measures.pdf)
    (read from the search snippet only).
  - Hyperliquid is the other leg; the lab already treats it as reachable (`venue_access_fr_20261110.md`, primary terms
    not read there either).
- **Capacity at EUR 2-10k.** Open interest in USD (ticker `open_interest_value`, 2026-12-06): BTC 19.7M, ETH 4.3M,
  SOL 2.5M, HYPE 1.8M, ADA 0.26M, TAO 0.12M, ASTER 0.12M, NEAR 0.03M. Order-book walk at USD 1k / 2.5k / 5k, in bp from
  mid, one snapshot: BTC 0.1-0.7, SOL 0.1-1.1, ADA 2-3.4, HYPE 2.7-3.0, TAO 4.2-6.2, ASTER 3.6-4.7. Compare Kraken thin
  legs at 13.5-16.5 bp a side (`STRATEGY_BOOK.md` A1). A EUR 3.75k leg (EUR 5k at 1.5x, two legs) is 1-3% of OI on the
  thin alts. Fits.
- **Held vs needed.** Held (per provenance): Hyperliquid funding history, the R525 engine and cost model.
  Not held: any Bitstamp data. Needed: the funding formula (browser render or PDF of the specification), Bitstamp
  funding history (API gives 33 days only), hourly candles and mark/index, and a book recorder.
- **What the crude check gave (not a lab result).** Equal-weight, top-5 coins by trailing 7-day gap at least 5%/yr,
  exit under 2.5%: gross about 9-10%/yr of per-leg notional over 26 days, 9 entries; net of an assumed 20 bp per round
  trip, 2.8-6.9%/yr of notional across four parameter choices. At 1.5x with two legs that is roughly 2-5% of capital,
  against 4.13% for cash. On the 13 coins with the full 100 prints, the static mean gap is about 5.5%/yr of notional;
  the large figures (ZEC, NEAR, LIT, 20-35%) come from three coins with 33 prints each. Price legs, Bitstamp's USD
  quote against Hyperliquid's USDC, and slippage on the Hyperliquid leg are not counted.
- **Cheapest falsification (about 6 h).** (1) Read the specification page in a rendered browser and write down the
  formula; (2) start the weekly funding snapshot; (3) after 60 days run the R508/R525 rule on Bitstamp x Hyperliquid
  with measured book costs, pre-registered.
- **Kill criterion.** Formula shows a floor or interest term on the coins that pay; or net at 1x under 4.13%/yr after
  measured costs over 60 days; or any month negative; or the owner cannot open the account from France.
- **P(real) = 0.20.** The structure is documented and the costs are low. Against it: 33 days of data, the net sits at
  cash on my crude run, the lab's own decay estimate for this class is about -30% of level per year (cycle 8), and the
  AMF rules may change terms. Prior from the lab's carry family base rate, 16/29 (`miss_audit_20261201.md` §5), is
  higher, but that family counted venue pairs the lab already held.

## C2. Boros spread markets (launched October 2026)

- **Rule and URL.** Spread Markets trade "the difference between two funding rates"; underlying = leg A minus leg B,
  settled on the slower leg's cadence ([Pendle docs](https://docs.pendle.finance/boros-docs/about-boros/spread-markets),
  [overview](https://docs.pendle.finance/boros-docs/Introduction)). Shorting the spread locks the gap as a fixed
  rate when paired with the two perp legs. Fees: taker fee scaled by time to maturity, 0.2%/yr class settlement
  fee, "Maker orders ... are never charged a fee" ([fees](https://docs.pendle.finance/boros-docs/boros-systems/fees)).
  The Pendle team's launch posts say spread markets reached "$105m OI" two weeks after launch and that the HL-Gate
  spread pays 25-30% APR on capital ([Boros Broadcast #14](https://pendlefi.substack.com/p/boros-broadcast-14)).
  Vendor promotion: UNVERIFIED, and the 25-30% is on capital at about 12x notional by their own wording.
- **Who is forced to pay.** Nobody is forced. Arbitrageurs who hold both perp legs short the spread; speculators go
  long ("long it for ~1.4x returns", same post). The payer is the long-spread buyer if the spread is priced above what
  is later realised.
- **Evidence I pulled (public API, `api-boros.pendle.finance/apis/v1`, no key).** The two matured HL-Gate spread markets
  (ids 232 ETH, 233 BTC, maturity 2026-11-27). Daily closes of their implied APR:
  ETH 3.3-3.7% through Oct-Nov, BTC 2.9-3.4%. The public underlying series `hyperliquid-gate`
  (`/markets/historical-underlying-apr`, starts 2026-10-26) averages 1.57% (ETH) and 1.01% (BTC) from 10-26 to 11-26.
  So the short side received about 3.4% and paid about 1.0-1.6%: roughly +2 points on notional for one maturity each.
  The last candle after maturity (-8.0% ETH, -1.9% BTC) I cannot explain. Live now (maturity 2026-12-25): ETH spread
  implied 3.39%, BTC 3.46%; last-5-day realised 3.4% and 3.0%. The 23% "floatingApr" shown for ETH is the latest single
  print (HL 10.95% minus Gate -12.2%).
- **Barrier.**
  - Gate is a "Restricted Location" for France (`venue_access_fr_20261110.md`, from Gate's agreement), so the
    arbitrage legs are not available to the owner. A naked short spread is a pure rate bet with a fat tail (23% print
    today).
  - Boros terms for France are **not read** (the docs I fetched do not state jurisdictions).
  - Boros also lists Deribit and Bitget funding oracles
    (`/funding-rate/all-funding-rate-symbols`) but I saw no live market for them.
- **Capacity.** Not measured. Live OI numbers from the API use units I could not pin down; do not rely on them.
- **Held vs needed.** Held: `boros_hist` manifest (fetched 2026-11-06, mostly funding markets, no `SPREAD` names).
  Needed: spread markets' ohlcv and underlying series (public, retrievable now), settlement events.
- **Why it matters beyond C2.** Boros lists a market price for the cross-venue gap, and a vendor claim of $100m+ in
  the product is evidence of arbitrage capital arriving, which the theory in `mechanism_map.md` says shrinks the gap.
  Hyperliquid and Gate are both floor venues, so this does not test the Kraken/Deribit/Bitstamp rent directly.
- **Cheapest falsification (about 4 h, no trade).** Paper-log the best bid/ask of the 25-Dec and 29-Jan HL-Gate
  markets now, read them at maturity against the realised series, plus the two matured markets already available.
- **Kill criterion.** Realised spread at or above implied entry in two of the first three maturities, or Boros excludes
  France, or the odd post-maturity prints turn out to be a settlement value.
- **P(real) = 0.15.** One maturity per asset, overlapping markets, and a naked short is not a book the lab would size.
  M480/R412 already found a lock premium that vanished after costs.

## C3. Bitstamp TradFi perps (FX, ETF, oil, metals) pay a funding premium to shorts

- **Rule and URL.** Multi-asset perps launched July 2026 on the same MTF: QQQ, EWY, gold, silver, WTI, Brent, EUR/USD,
  all USD-settled, 5-10x ([Bitstamp blog](https://blog.bitstamp.net/post/introducing-multi-asset-perpetual-futures/);
  contract list from `https://www.bitstamp.net/api/v2/markets/`, 24 perps). Robinhood Europe's FAQ: "Funding is
  skipped when the underlying market is closed" ([FAQ](https://robinhood.com/eu/en/support/articles/perpetual-futures-frequently-asked-questions/)).
  Positive rate: longs pay shorts ([Bitstamp FAQ snippet](https://www.bitstamp.net/faq/what-is-the-funding-rate-and-how-does-it-affect-my-position/)).
- **Observed (public API, 33 days).** Mean funding, APR, excluding the three largest prints:
  QQQ 17%, EUR/USD 19.5%, WTI 38%, EWY 21%, Brent and silver in the teens, gold 4.8%. All five non-gold markets have
  a clear majority of positive prints; EUR/USD 48 of 48 non-zero, WTI 21 of 21. Hyperliquid xyz over the same window:
  XYZ100 4.5%, EUR 5.6%, EWY 7.1%, silver 7.6%, gold 7.5%, WTI -10%, Brent -23% (xyz coin names as I guessed them; the
  oil contracts are not the same index, so those two comparisons are weak). Deribit's EUR perp shows the same pattern
  (20.4% against xyz 5.6%).
- **It is fading.** Weekly means: QQQ 43% (week of 11-19) to 10% to -3%; EWY 41% to 10% to -4%; Deribit EURC 27-31%
  through 11-19, then 1.3% and 5.9%. WTI and Brent have no non-zero prints before 11-09 or after 11-28 (cause unknown).
  This looks like early-listing long demand, not a standing rule.
- **Who pays.** Retail longs on a new venue, probably EEA clients buying the EUR/oil/index exposure with leverage.
  Mechanism is my guess (not stated by Bitstamp).
- **Barrier.** Same account and AMF terms as C1. Hedge leg on xyz is 24/7 while the Bitstamp underlying closes on
  weekends, so the pair carries gap risk at the reopen.
- **Capacity.** Thin: OI USD 47k (EWY), 75k (silver), 126k (Brent), 200k (EUR), 226k (WTI and gold), 293k (QQQ). A
  EUR 3.75k leg is 1-8% of OI. Books at USD 1-5k: 0.1-5.7 bp from mid.
- **Held vs needed.** Held: `xyz_wknd`, `xyz_premium` manifests (38 stocks to 2026-11-10). Not held: Bitstamp funding and
  prices, xyz FX/commodity funding. Needed: Bitstamp history before it rolls, index definitions for WTI/Brent, the
  weekend closure schedule.
- **Cheapest falsification (about 5 h).** Take the roll-off window of the Bitstamp history, pair it with xyz funding and
  both mark series, and check whether the funding difference survives the price legs on weekdays only.
- **Kill criterion.** Last-week and next-two-week premium both under 5%/yr on EUR, QQQ and EWY; or price-leg losses
  over the sample exceed the funding gap.
- **P(real) = 0.10.** A positive sign on five markets is not independent evidence (the same retail-demand story), and
  the last week already shows it fading.

## C4. Coinbase International moved to Deribit (2026-10-01); Deribit now lists 153 perps

- **Rule and URL.** "Effective October 1, 2026, all perpetuals trading previously powered by Coinbase International
  Exchange has been migrated to Deribit" ([Coinbase help](https://help.coinbase.com/en/international-exchange/deribit/coinbase-faqs));
  125+ perps incl. equity and commodity, up to 50x
  ([CDP docs](https://docs.cdp.coinbase.com/coinbase-app/advanced-trade-apis/guides/derivatives/overview)). Deribit's
  premium dead zone: "If the premium rate is within -0.025% and 0.025% ... reduced to 0.00%"
  ([Deribit funding spec](https://support.deribit.com/hc/en-us/articles/31424939178397-Funding-Specifications)).
  Deribit's RWA Perpetual page returned 403, so its funding terms are not read.
- **Observed.** Public API `get_instruments` lists 153 perpetuals on 2026-12-06 (the lab's A2 used 89 coins), including
  AAPL, TSLA, NVDA, QQQ, SPY, GOLD, EURC, OPENAI, SPCX, SKHY, CBRS, QNT. Their 33-day mean funding is not floorless:
  TSLA 7.8%, NVDA 8.6%, QQQ 7.0%, SPY 12.0%, MSTR 8.3%, HOOD 10.3%, against xyz 5.7, 10.3, 4.5, 4.1, 1.2, 3.9%.
  Differences of 2-8 points on most names, 0 or negative on gold, NVDA and Brent.
- **Who pays.** Longs on Deribit's new equity perps, where funding runs above xyz's half-floor.
- **Barrier.** Deribit access from France is already assumed by A2. The Coinbase "Global Derivatives" route is not for
  EEA clients (not verified; the CDP page does not say).
- **Capacity.** Deribit `open_interest` and 24 h volume on those names ranged from USD 0.02M to 7M of volume.
- **Held vs needed.** Held: `deribit_perps` manifest, `xyz_*`. Needed: the 64 new symbols' funding history and the lab's
  R518 deployer comparison extended to Deribit.
- **Cheapest falsification (about 4 h).** Rerun R518's design on Deribit versus xyz for the 30 equity names on hourly
  funding with real fees.
- **Kill criterion.** Mean difference under 3 points after costs, or sign flips across months.
- **P(real) = 0.10.** R518 found the HIP-3 deployer gap thin against costs, and these gaps are the same size.

## C5. Pre-IPO perps on more venues

- **Rule and URL.** Crypto.com's research page lists "0% funding rates before the IPO"
  ([page](https://crypto.com/us/research/pre-ipo-perps-may-2026), vendor research). Crypto.com restricts France for
  TradFi perps ([help](https://help.crypto.com/en/articles/14751094-perpetual-futures-on-traditional-assets-geo-restrictions)),
  but it is unclear that pre-IPO perps fall under that list. Deribit now lists OPENAI_USDC-PERPETUAL (API); 33-day mean
  funding about 0.0%. SpaceX: IPO priced USD 135, first print USD 150, most active pre-IPO perp about USD 157 two
  days before ([substack](https://leveruplabs.substack.com/p/pre-ipo-perps-data-perps-pricing-without-spot-market),
  UNVERIFIED).
- **Who pays.** Pre-listing buyers who cannot hedge, as in `mechanism_map.md`'s pre-listing row.
- **Barrier / capacity.** No hedge exists before listing (the lab's own note). Capacity about USD 0.5k a year at the
  owner's size (`mechanism_map.md`).
- **Held vs needed.** L2 already scopes this; nothing new is held for Deribit.
- **Cheapest falsification.** L2 as written, plus Deribit's four conversion names.
- **Kill criterion.** Fewer than about 20 events a year across venues (the census's own threshold).
- **P(real) = 0.05.** A new venue adds listings, not a new payer.

---

## Checked and not a candidate

- **HIP-3 fee changes.** The reported 3x fee rise on selected assets ending part of the 90% growth-mode discount is a
  cost change, not a payer ([KuCoin flash](https://www.kucoin.com/news/flash/hyperliquid-announces-3x-fee-hike-for-hip-3-market),
  [coinperps](https://www.coinperps.com/learn/hyperliquid-hip-3-statistics); both UNVERIFIED). It raises the lab's HIP-3
  legs' costs; no action beyond updating the fee map. The 500k HYPE stake requirement is secondary
  ([Oak Research](https://oakresearch.io/en/analyses/innovations/what-is-hyperliquid-hip-3-how-it-works-and-use-cases)).
- **Coinbase EEA perpetual-style futures** (2026-03-09, 5-year expiry, hourly funding, settled daily, France listed):
  [Coinbase blog](https://www.coinbase.com/en-gb/blog/futures-contracts-europe). Already M488/R419; fees 0.02% plus
  USD 0.12 per contract are in `coinbase_eea_sources_20261106.md`. Not new.
- **OKX X-Perps** (EEA, MiFID, 10x): [OKX](https://www.okx.com/en-eu/x-perps). Already R441/R443/R515.
- **One Trading** (first MiFID perps venue, 2025; equity perps 2026): the lab's host returned 403 on 2026-11-06 and told
  agents to stop. Not retried.
- **Bybit EU, Binance EU:** no perps ([micalicense](https://micalicense.com/), UNVERIFIED; the lab's
  `venue_access_fr_20261110.md` says Binance stopped serving France on 2026-07-01, also secondary).
- **Perpetuals.com compute futures** (MiFID MTF, 2026-12-03; [release](https://stockhouse.com/news/press-releases/2026/12/03/perpetuals-technology-powers-first-compute-futures-market-on-an-eu-regulated)):
  a dated hedging market on GPU compute, not a perp funding payer. No data, not pursued.
- **Ethena / sUSDe:** not offered to EEA residents (lab verified by re-fetch, M481). R488 NULL on mint flow.
- **Hyperliquid HIP-4 outcome markets, Kraken US equity perps (launched 2026), Pendle PT markets:** outside what I
  could read in the time; Kraken US perps are for US clients. PT markets stay BLOCKED (M508).

## What I did not verify

- Bitstamp's funding formula, its French-resident eligibility, and whether the maker rebate survives the AMF's
  no-benefits rule.
- Boros jurisdiction terms and live spread-market open interest.
- Deribit's RWA perp terms (403), Deribit access from France beyond what the lab assumed.
- Index definitions behind Bitstamp WTI/Brent versus xyz, which decide whether the oil comparisons mean anything.
- The coin mapping to xyz tickers (`xyz:XYZ100` for QQQ, `xyz:SP500`, `xyz:CL`, `xyz:EUR`, `xyz:EWY`) was guessed from
  names; a wrong mapping would change the xyz numbers, not the Bitstamp ones.
- Every AMF statement above is from secondary reports, not the AMF text.
