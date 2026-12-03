# Scout: option flows that must happen on a schedule (family: options, mandated flows)

Room 2026-12-03, scout 4 of the day. Written by a Haiku scout. Every claim is either a quote with its source, or
labelled "assumed", "unverified" or "search excerpt". The lab's verdicts were read from `registry/rounds.csv` and
the reviews named below; the base rates come from `scripts/base_rates.py`.

## What the lab already did

Searches run: `scripts/seen_rounds.py --pages` for "covered call" (1 hit), "overwrit" (0), "vault" (many, mostly
liquidation and DEX-vault files), "expiry", "buffer" and "buy-write" (1 hit). Then grep over `docs/`, `research/`
and `registry/rounds.csv`.

- **Base rate for the options family:** `scripts/base_rates.py` gives pass 0, fail or null 14, other 4, so 0% of
  decided tests (the 14 is the lab's own count).
- **Covered calls and overwriting: nothing tested.** `docs/reviews/room_20261201/miss_151_a.md:19` marks the covered
  call (2.2) as "not found (searched: covered call, buy-write, overwrite; only option-flow work R295 NULL, R292 NULL)".
  The same review lists the BXM-style overwrite as untested.
- **Volatility risk premium sold on a schedule:**
  - R408 (`vrpsell_v1`): abandoned before any statistic (a crash in the stats call). `registry/rounds.csv:194`.
  - R409 (`vrpsell_v2`): delta-hedged short weekly ATM straddle on Deribit, sold in the 08:00 UTC Friday hour.
    NULL. Net 1x -12.2 bp/wk (NW t -1.27, 295 weeks) for BTC; -18.0 bp/wk (t -1.53) for ETH. Gross +44.0/+40.8 bp/wk
    (t 4.66/3.50). "The hedge is 69% (BTC) and 67% (ETH) of the cost" (`experiments/vrpsell_v2/FINDINGS.md:71`, as
    quoted in `docs/reviews/room_20261125b/options_archive.md:164`). `registry/rounds.csv:195`.
  - R410 (`vrpexec_v1`): cost levers (maker sale, delta bands, maker-first hedge). NULL, 2 trials, post hoc.
    `registry/rounds.csv:196-197`.
  - R411 (`dvolvrp_v1`): a measurement, not a trade. DVOL minus next-30-day realized vol, BTC +8.15 vol points
    (NW t 5.50), ETH +5.54 (t 2.59); shrinking, 2024-26 halves +3.8 / +1.1, BTC 2026 +0.7. `registry/rounds.csv:196`.
  - R239 (`fxindex_v1`): VRP measurement passed discovery (t 2.55) and validation (t 5.71), failed holdout t 1.11.
    `registry/rounds.csv:62`.
  - R209 (`vrp_v1`): DVOL minus realized vol as a timing signal. NULL.
- **Fixed-clock Deribit flows:** R289 (Friday 07:30-08:00 window, NULL), R296 (`charm_expiry_v1`: Friday 08:00 UTC
  expiry on BTC/ETH perps, NULL, dealers' expiring delta 0.13-0.47% of perp ADV per the row), R292 (dealer gamma
  from taker flow, NULL), R295 (`optflow_v1`, NULL), R540 (Barbon-Buraschi autocorrelation, NULL). These are in the
  GEX dossier `docs/methods/gex.md`, section 4.
- **Vault products tested:** R446 (`dexvault_v1`: HLP and LLP, perp-DEX liquidity vaults, gate 0 CONTINUE, stops only)
  and R450 (`hlvaultsel_v1`: picking Hyperliquid user vaults, NULL, -23.2%/yr). Neither is an option vault.
- **Locked cash-and-carry on Deribit and Binance quarterlies:** R335 (DATA_PASS) and R405 (ABANDONED, forward not
  run). Not options flows.
- **Lab's own data for options:** `data/deribit_trades/BTC` (blocks and flow, `provenance.json`, fetched 2026-11-25
  from history.deribit.com); `data/option_expiry` (five dates, 2026-10-29 to 2026-11-06, not read: pyarrow missing per
  `docs/reviews/room_20261130/scout_settlement.md:83`); `data/cboe` (VIX family, SKEW, VVIX, GVZ, OVX, RVX, VXN, VXD,
  per `data/cboe/manifest.json`). No single-stock option chain, no CBOE option-level data, and no IBIT or AMLP options
  are held.

Conclusion from the lab record: the lab has tested the volatility risk premium, which is the price of the options that
a covered-call fund sells, and the Friday hedge flow, which is the dealers' side. It has not tested the seller's mandated
roll itself. R409's gross edge (+44 bp/week, t 4.66) is the sign that a payer exists; its cost is the reason it failed.

## The cards

Each card is a candidate question. "Fermi" sizes are labelled assumed; no number in them was measured.

### Card 1: Bitcoin ETP covered-call funds sell weekly calls 5% out of the money (Amplify BAGY, and its siblings)

- **Mechanism.** The fund must hold the bitcoin ETP and sell calls on it. The prospectus fixes the strike and the tenor:
  - "The Fund will target Bitcoin ETP Options contracts with a one week or less expiration. The Fund sells call option
    contracts at approximately 5% above the then-current value of a Bitcoin ETP or Bitcoin ETP Index, also known as
    'out-of-the-money.'"
  - "Call options are sold approximately 5% 'out-of-the-money' (i.e. the strike price is above the strike price of the
    corresponding sold call) to generate an annualized premium."
  - The fund's cash for collateral is in U.S. Treasuries ("used as collateral for the BTP Options").
  - Who must trade: the fund, every week, at the moment the new call is sold. The dealer who buys the call is then long
    a call, and must sell delta in the ETP to hedge. That hedge is the price impact the lab can test.
- **Barrier.** Access to CBOE-listed ETP options and the OCC clearing. The fund is an ETF, so the barrier is the
  fund's own design. Nothing stops another participant from selling the same calls, but the fund's size is what sets
  the flow.
- **Primary source.** Amplify ETF Trust, Amplify Bitcoin Max Income Covered Call ETF (Cboe BZX: BAGY), Summary
  Prospectus dated January 28, 2026: https://amplifyetfs.com/wp-content/uploads/files/Amplify_BAGY_Summary_Prospectus.pdf
  The text was extracted locally with `pdftotext` from the copy the fetch tool saved (the fetch tool itself could not
  read the PDF). Page numbers were not recovered. The fund's net assets and any AUM figure were not in the extracted text.
  The 2025 Amplify BITY prospectus, per a search excerpt, targets calls 5-10% out of the money with maturities of one year
  or less. The excerpt was not read in full.
- **Measured size.** Not measured. The prospectus has no AUM figure in the text I extracted.
- **Fermi size (assumed).** The lab's rule is: net forced trade divided by liquidity in the window where it must trade.
  - Weekly notional sold ≈ fund net assets × call coverage (assumed 100%) ÷ fund net assets reported by the 497 filing
    (not read).
  - Delta of a 5%-OTM one-week call on an ETP (assumed 0.15-0.30).
  - Liquidity: the ETP's daily dollar volume in the roll window (not held; not read).
  - Assumed range for the answer, to be replaced by the filing's numbers: the weekly delta hedge is a small share of
    the ETP's volume on most weeks, plausibly under the 0.5% threshold. The lab's rule would stop there, unless the
    fund's net assets are large. This is an assumption, not a result.
- **Capacity for a French retail account.** Unverified. The funds are US-listed ETFs and their options trade on CBOE.
  `docs/reviews/venue_access_fr_20261110.md` covers crypto venues; I did not find a row on US-listed ETFs or ETF options
  for a French investor in it. The product-level rules (the packaged-retail disclosure, UCITS status) were not checked.
  The lab cannot trade this card in any case without a US broker account.
- **Data.** Not held. The lab has no IBIT or other ETP option chain. Free sources: CBOE delayed quotes and volume (not
  fetched); the fund's own holdings and NAV history (not fetched); the 497 filings on EDGAR (not read in full).
- **Cheapest decisive observation.** Read the most recent 497K for BAGY and BITY in full, and pull the fund's net assets
  and its daily call-sale description. Then estimate the weekly delta against the ETP's dollar volume. This is a
  document read, not a test. If the weekly flow is under 0.5% of volume, the card stops here.
- **What the lab did on it.** Nothing found. The covered-call search returned only `miss_151_a.md:19`.

### Card 2: The Cboe ATM buy-write rule: sell the at-the-money call on a fixed roll day

- **Mechanism.** A benchmark index rolls a monthly at-the-money call on a fixed day, and any product that tracks it
  must follow. Primary text (Cboe, consultation on the MLPX and QDIV ATM buy-write indices, 2025):
  - "maturity, generally the Thursday prior to the third Friday of each month. On the roll date, the soon to be expiring
    option is bought back at the theoretical price at 2:00 p.m. ET."
  - "On the roll date, a new at-the-money call option expiring in the next month is then deemed written, or sold, a
    transaction commonly referred to as a roll."
  - The strike is the listed strike nearest the ETF's VWAP, and ties go to the higher strike.
  - Indices: Cboe MLPX ATM BuyWrite (BXPX, on AMLP) and Cboe QDIV ATM BuyWrite (BXQD, on SCHD).
  - Who must trade: the index's product issuers, once a month, at 2:00 p.m. ET on the Thursday before the third Friday.
- **Barrier.** The index design, and listed monthly options on the ETFs. Retail can write the same call but must do
  it on the day.
- **Primary source.** Cboe, "Consultation Regarding Options Pricing in the Cboe MLPX ATM BuyWrite Index and Cboe QDIV ATM
  BuyWrite Index" (2025): https://cdn.cboe.com/resources/release_notes/2025/Consultation-Regarding-Options-Pricing-in-the-Cboe-MLPX-ATM-BuyWrite-Index-and-Cboe-QDIV-ATM-BuyWrite-Index.pdf
  Text extracted locally from the saved copy with `pdftotext`. Page numbers not recovered.
- **Older BXM rule (search excerpt, not read in full).** A 2008 SEC order describes BXM as rolling on the third Friday
  of each month, with the strike set at 3 p.m. Chicago time. The current BXM methodology was not found, so its roll date
  is unverified. The BXN NASDAQ-100 buy-write rolls on the third Friday, moved to the prior day on a holiday (search
  excerpt, not read in full).
- **Measured size.** Not measured.
- **Fermi size (assumed).** Same formula as Card 1. The product AUM that tracks BXPX or BXQD was not found. An ETF
  with options on AMLP or SCHD trades far less than BTC ETPs, so the monthly delta could be a larger share of the
  underlying's volume. The range is unknown until the product AUM is read.
- **Capacity for a French retail account.** Unverified. AMLP and SCHD are US-listed ETFs; the same access issue as Card 1
  applies.
- **Data.** Not held. The lab has the VIX family only (`data/cboe`). Option-level data for AMLP or SCHD is not held.
  Free sources: Cboe's benchmark roll information page (`cboe.com/us/indices/benchmark_roll_information`, a search
  result, not read in full).
- **Cheapest decisive observation.** Test the roll-day window on the underlying ETF (AMLP, SCHD) against a placebo of
  other Thursdays, using only the ETF's own prices (held? no; the lab has no equity ETF price data either). Blocked
  on data: first confirm the underlying prices are in `data/` or fetchable.
- **What the lab did on it.** Nothing. The lab's VRP work (R408-R411) used Deribit options, not these indices.

### Card 3: Buffer ETFs open their outcome period on a set date, with FLEX options entered that day

- **Mechanism.** The buffer fund buys puts and sells calls, both as FLEX options on an underlying ETF, on the first day
  of its outcome period. Quotes (search excerpts from Innovator 497(k) filings, not read in full):
  - "The Outcome Period begins on the day the FLEX Options are entered into and ends on the day they expire."
  - "The Fund will invest substantially all of its assets in FLexible EXchange Options on the SPDR S&P 500 ETF Trust."
  - "The monthly U.S. Equity Buffer funds run one-year periods, such as June 2024 to May 2025." A search excerpt says
    this, so monthly starts mean a new cohort each month, each with its own expiry.
  - The buffer and cap are fixed on the first day of the period.
  - Who must trade: the fund, on each outcome-period start day, in SPY FLEX options (and similar ETFs for other funds).
- **Barrier.** FLEX options are exchange-traded but customized, and the fund is the only party that must trade them at
  the start date. The barrier is the fund's own product design. Dealers quote FLEX on request.
- **Primary source.** Innovator ETFs Trust, Form 497K filings, e.g. https://www.sec.gov/Archives/edgar/data/1415726/000121390025000113/ea0225492-09_497k.htm
  (search excerpt; this filing was not read in full, and the quotes come from the search tool's excerpt).
- **Measured size.** Not measured. No AUM read.
- **Fermi size (assumed).** The fund's FLEX notional is its net assets, on the start day only. SPY option volume is very
  large relative to any buffer fund's assets, so the share is probably small. Assumed range: well under 0.5% of SPY's
  daily options notional, unless one cohort is very large. This is an assumption until the AUM is read.
- **Capacity for a French retail account.** Unverified; same US-listed ETF issue. FLEX options are not retail
  instruments in France.
- **Data.** Not held. SPY option data is not in `data/`. Free source: OCC or CBOE daily volume (not fetched).
- **Cheapest decisive observation.** Read the 497K for one monthly buffer fund (the period-start date, buffer, cap), then
  pull its AUM. Only then size it. A structured-product flow whose size is under the threshold is closed by the lab's
  own rule.
- **What the lab did on it.** Nothing found. The `buffer` search gives mentions in `room_20261201/miss_151_b.md` and
  `room_20261125/inventions.md`, which I did not read for this card.

### Card 4: Deribit (or on-chain) weekly covered-call vaults sell the Friday 08:00 UTC expiry

- **Mechanism.** A vault that sells the weekly Friday call on Deribit would be a structural payer. The expiry timing is
  primary: Deribit's support article says weekly options "expire on each Friday of each week at 08:00 UTC", and weekly
  futures "will expire every Friday at 08:00 AM UTC" (search excerpt, https://support.deribit.com/hc/articles/25944688876957).
- **The vault itself is unverified.** The search found no Deribit-operated covered-call vault and no primary document for
  a third-party one (Ribbon, Aevo, or similar). A Medium article on DeFi option vaults says Friday expiries are the most
  liquid on Deribit; it is an opinion piece and is not used as a source.
- **Lab overlap.** The same flow is the one R296 and R409 tested: Friday 08:00 expiry, dealer hedge, sold volatility.
  R296 NULL; R409 gross positive, net NULL after the hedge cost. A vault sells the same options R409 sold. Its
  edge is the same gross, so the cost barrier R410 found applies unless the vault's fees are lower.
- **Barrier.** Deribit's own fee tier and the vault's contract. Unverified.
- **Fermi size.** Not computed. No vault's notional was read.
- **Capacity for a French retail account.** Deribit is a crypto derivatives venue, and the lab's venue access record
  already excludes some venues in France (`docs/reviews/venue_access_fr_20261110.md`). Deribit's status in France was not
  checked here.
- **Data.** Held: `data/deribit_trades/BTC` (blocks and flow, 2016-11 to 2026-09 per `docs/methods/gex.md` section 4).
  ETH is also held. Option expiry data for five dates only.
- **Cheapest decisive observation.** Read a primary vault document (Ribbon or the vault's own page) for the strike and
  roll rule. If its rule is the Friday 08:00 sale, the test is R409 again on the vault's own strike, which would be a
  re-run, not a new family. Rank low.
- **What the lab did on it.** R296, R409, R410 (see above). Not a new payer.

### Card 5 (considered, not written up): CBOE BXM and option overwriting in equities

The field's largest overwriting flow is the CBOE BXM family (the S&P 500 buy-write). The current BXM methodology was not
found, so the roll rule and the notional are unverified. It is the same mechanism as Card 2 on a larger underlying. It
belongs with Card 2 once the BXM methodology is read.

## Ranking (value × probability ÷ cost)

Probability is a judgement from the family base rate (options, 0 of 14 decided) and from R409's gross result. Value is
unknown until a fund's AUM is read. Cost is the hours to a decisive observation, given the data the lab holds.

1. **Card 1, Bitcoin covered-call ETFs (BAGY, BITY and siblings).** Strongest mandate (5% out of the money, one week or
   less, quoted). Value unknown until AUM is read. Probability medium-low, since the flow is small relative to the ETP
   (assumed). Cost: read the 497K filings (cheap); the options data is not held (high). Access for a French retail
   client: probably none (unverified).
2. **Card 2, Cboe ATM buy-write roll (BXPX, BXQD).** Mandate is exact (Thursday before the third Friday, 2:00 p.m. ET,
   quoted). Value small on equity ETFs (assumed). Cost: ETF prices not held. Access: US ETFs.
3. **Card 3, buffer-fund period starts (Innovator).** Mandate is exact (start day, FLEX). Value unknown; SPY depth makes
   it probably small (assumed). Cost: read one 497K plus AUM; the options data is not held. Access: unverified.
4. **Card 4, Deribit or on-chain Friday vaults.** Same mechanism as R296 and R409, already NULL. Probability of a new
   result low. Cost: low once a vault's document is read. Rank last.

Recommendation for the room: read the BAGY and BITY 497K filings in full first (Card 1, the cheapest decisive step).
Do not run any test until the fund's net assets are on the page.

## What I could not verify

- The text of the Amplify BAGY summary prospectus was extracted from a saved copy with `pdftotext`; page numbers are
  missing, and I did not read the full 497K filing for AUM.
- The 2025 Cboe consultation text was extracted the same way; the BXPX and BXQD roll rule quotes are from that extraction.
  The current BXM roll rule was not found (the 2008 SEC order is a search excerpt).
- The Innovator buffer quotes and the Deribit expiry quotes are search excerpts, not read in full.
- No covered-call ETF's net assets or notional sold per roll was found, so every Fermi size is assumed.
- The French access status of US-listed ETFs, their options, and Deribit was not checked against a primary source.
  `docs/reviews/venue_access_fr_20261110.md` has no row for them.
- `data/option_expiry` (five dates) was not read; pyarrow is not installed.
- The lab's `seen_rounds.py` run for "overwrit" and "buy-write" returned few hits; "vault" and "expiry" returned many
  unrelated liquidation and funding files, which I did not open beyond the list.
- I did not open any `experiments/*/journal/` folder, and did not grep `experiments/` recursively.
- No file was written outside this report, and no shell redirect went into the repo.
