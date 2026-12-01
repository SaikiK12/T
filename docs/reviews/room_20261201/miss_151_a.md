# Miss check A: "151 Trading Strategies", chapters 2-7 (options to volatility)

Room reader A, 2026-12-01. Scope: 114 strategies in chapters 2-7 of Kakushadze and Serur, plus 3 background sections (5.1, 6.1, 7.1).

## Source and its limits

- **Copy read:** https://arxiv.org/pdf/1912.04492 (arXiv v1, 2019-11-14; the authors' full Spanish translation of the book, 398 pp, "La versión en inglés: 17 de agosto de 2018"). Read through pdftotext from /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/src151/arxiv.txt. Body text of chapters 2-7 extracted to body.txt (lines 648-5063 of the PDF text).
- **Not read:** the SSRN abstract (https://papers.ssrn.com/abstract=3247865) and the English edition. The Springer link returned HTTP 404 to my fetch.
- **Retraction flag (important):** a web search result labels the Springer and Palgrave editions "RETRACTED BOOK: 151 Trading Strategies". I could not load the Springer page to confirm, and I did not find the reason. Treat the book as a source of candidate ideas, not as evidence. The strategies' claims are the authors' own.
- **How rules were read:** for the stock, ETF, bond, index and volatility chapters, I read the opening paragraphs of each strategy (about 4 lines each), not the full formula sections. For the options chapter (2.2-2.57) I read the general section 2.1 and classified each structure from its name and strike layout, against the standard payoff definitions. The option rows are therefore "structure as named", not the book's own rule text.
- **Source codes:** S = forced or mandated flow; P = risk premium; B = behavioural or price pattern; A = arbitrage between related instruments. The options codes are my assignment: a credit structure (someone is paid to take risk) is P, a debit or directional structure is B, a parity or box is A. Codes marked as assumed are my judgment, not the book's.
- **Lab check:** I searched only registry/rounds.csv, registry/methods.csv, docs/reviews/mechanism_map.md, docs/reviews/family_ledger.md and docs/reviews/open_questions.md, with 2-4 synonyms per strategy. "Not found" means none of those files cites a round or method on that exact idea. Where only an adjacent round exists, the row names it.
- **Unverified existence claims:** Deribit DVOL futures (row 7.2) and crypto leveraged tokens (row 4.5) are named as analogues from general knowledge. I did not verify that they trade or what data exists for them.

## Table

| # | strategy (section) | rule | source code | crypto analogue | lab rounds found (quote) or not found |
|---|---|---|---|---|---|
| 2.2 | Covered call (2.2) | Long stock + short OTM call | P | Spot + Deribit BTC/ETH call (short) | not found (searched: covered call, buy-write, overwrite; only option-flow work R295 NULL, R292 NULL) |
| 2.3 | Covered put (2.3) | Short stock + short OTM put | P | Short spot/perp + Deribit put (short) | not found (searched: covered put) |
| 2.4 | Protective put (2.4) | Long stock + long put (insurance) | B | Spot + Deribit put (long) | not found (searched: protective put, collar) |
| 2.5 | Protective call (2.5) | Short stock + long call | B | Perp short + Deribit call (long) | not found (searched: protective call) |
| 2.6 | Bull call spread (2.6) | Long call K1, short call K2>K1 | B | Deribit call spread | not found (searched: spread, vertical; only R307 risk reversal NULL) |
| 2.7 | Bull put spread (2.7) | Short put K1, long put K2<K1 (credit) | P | Deribit put credit spread | not found (searched: put spread, credit spread) |
| 2.8 | Bear call spread (2.8) | Short call K1, long call K2>K1 (credit) | P | Deribit call credit spread | not found (searched: call spread) |
| 2.9 | Bear put spread (2.9) | Long put K1, short put K2<K1 | B | Deribit put debit spread | not found (searched: put spread) |
| 2.10 | Synthetic forward long (2.10) | Long call + short put, same K/T | A | Deribit synthetic forward vs dated future (parity) | not found (searched: synthetic, parity; adjacent: R301 dated-basis NULL, R335 DATA_PASS locked carry) |
| 2.11 | Synthetic forward short (2.11) | Short call + long put, same K/T | A | Deribit synthetic forward vs dated future (parity) | not found (searched: synthetic, parity) |
| 2.12 | Long risk reversal / combo (2.12) | Long OTM call, short OTM put | B | Deribit 25-delta risk reversal | R307 "Deribit 25-delta risk reversal (M174) as a weekly BTC/ETH perp timing signal" NULL; M174 TESTED |
| 2.13 | Short risk reversal (2.13) | Short OTM call, long OTM put | B | Deribit 25-delta risk reversal (short) | R307 NULL (same family as 2.12) |
| 2.14 | Bull call ladder (2.14) | Long call K1, short calls K2 and K3 | B | Deribit call ladder | not found (searched: ladder) |
| 2.15 | Bull put ladder (2.15) | Short put K1, long put K2, long put K3 (credit) | P | Deribit put ladder | not found (searched: ladder) |
| 2.16 | Bear call ladder (2.16) | Long call K1, short calls at higher strikes | B | Deribit call ladder | not found (searched: ladder) |
| 2.17 | Bear put ladder (2.17) | Long put K1, short puts at lower strikes (credit) | P | Deribit put ladder | not found (searched: ladder) |
| 2.18 | Calendar call spread (2.18) | Short near call, long far call, same K | B | Deribit calendar (term structure) | not found (searched: calendar; adjacent: R301 dated basis NULL, M251 BLOCKED) |
| 2.19 | Calendar put spread (2.19) | Short near put, long far put, same K | B | Deribit calendar put | not found (searched: calendar) |
| 2.20 | Diagonal call spread (2.20) | Short near call, long far call, different K | B | Deribit diagonal | not found (searched: diagonal) |
| 2.21 | Diagonal put spread (2.21) | Short near put, long far put, different K | B | Deribit diagonal | not found (searched: diagonal) |
| 2.22 | Long straddle (2.22) | Long ATM call + long ATM put | B | Deribit straddle (long vol) | R295 option flow NULL; O7d "Is BTC's Sunday one-day straddle still rich after 2026?" (open_questions.md, forward only); M249 BLOCKED (vol-regime structures) |
| 2.23 | Long strangle (2.23) | Long OTM call + long OTM put | B | Deribit strangle (long) | M249 BLOCKED (vol-regime structures); M236 BLOCKED (equity-option dispersion basket) |
| 2.24 | Long guts (2.24) | Long ITM call + long ITM put | B | Deribit guts | not found (searched: guts) |
| 2.25 | Short straddle (2.25) | Short ATM call + short ATM put | P | Deribit weekly ATM straddle (short) | R408 "M477 crypto variance risk premium: delta-hedged short weekly ATM straddles" NULL; R409 NULL; R410 NULL; O7d (open_questions.md) |
| 2.26 | Short strangle (2.26) | Short OTM call + short OTM put | P | Deribit strangle (short) | R408-R410 family (ATM straddle); M249 BLOCKED |
| 2.27 | Short guts (2.27) | Short ITM call + short ITM put | P | Deribit guts (short) | not found (searched: guts) |
| 2.28 | Long call synthetic straddle (2.28) | Long call + 2 short stock | B | Perp + Deribit call | not found (searched: synthetic straddle) |
| 2.29 | Long put synthetic straddle (2.29) | Long put + 2 long stock | B | Spot + Deribit put | not found (searched: synthetic straddle) |
| 2.30 | Short call synthetic straddle (2.30) | Short call + 2 long stock | P | Spot + Deribit call (short) | not found (searched: synthetic straddle) |
| 2.31 | Short put synthetic straddle (2.31) | Short put + 2 short stock | P | Perp short + Deribit put (short) | not found (searched: synthetic straddle) |
| 2.32 | Covered short straddle (2.32) | Long stock + short ATM straddle | P | Spot + short Deribit straddle | R408-R410 (short ATM straddle, NULL); covered-stock variant not tested |
| 2.33 | Covered short strangle (2.33) | Long stock + short strangle | P | Spot + short Deribit strangle | not found (searched: covered strangle) |
| 2.34 | Strap (2.34) | 2 long calls + 1 long put, same K/T | B | Deribit strap | not found (searched: strap) |
| 2.35 | Strip (2.35) | 2 long puts + 1 long call | B | Deribit strip | not found (searched: strip) |
| 2.36 | Call ratio backspread (2.36) | Short 1 call K1, long 2 calls K2>K1 | B | Deribit call backspread | not found (searched: backspread, ratio) |
| 2.37 | Put ratio backspread (2.37) | Short 1 put K1, long 2 puts K2<K1 | B | Deribit put backspread | not found (searched: backspread, ratio) |
| 2.38 | Ratio call spread (2.38) | Long 1 call K1, short 2 calls K2>K1 (credit) | P | Deribit call ratio spread | not found (searched: ratio spread) |
| 2.39 | Ratio put spread (2.39) | Long 1 put K1, short 2 puts K2<K1 (credit) | P | Deribit put ratio spread | not found (searched: ratio spread) |
| 2.40 | Long call butterfly (2.40) | Long K1 call, short 2 K2 calls, long K3 call | B | Deribit call butterfly | not found (searched: butterfly) |
| 2.40.1 | Modified call butterfly (2.40.1) | Call butterfly with unequal wings | B | Deribit call butterfly | not found (searched: butterfly) |
| 2.41 | Long put butterfly (2.41) | Long K1 put, short 2 K2 puts, long K3 put | B | Deribit put butterfly | not found (searched: butterfly) |
| 2.41.1 | Modified put butterfly (2.41.1) | Put butterfly with unequal wings | B | Deribit put butterfly | not found (searched: butterfly) |
| 2.42 | Short call butterfly (2.42) | Short K1 call, long 2 K2 calls, short K3 call (credit) | P | Deribit call butterfly (short) | not found (searched: butterfly) |
| 2.43 | Short put butterfly (2.43) | Short K1 put, long 2 K2 puts, short K3 put (credit) | P | Deribit put butterfly (short) | not found (searched: butterfly) |
| 2.44 | Long iron butterfly (2.44) | Long straddle + short strangle wings (debit) | B | Deribit iron butterfly | not found (searched: iron butterfly, iron condor) |
| 2.45 | Short iron butterfly (2.45) | Short straddle + long strangle wings (credit) | P | Deribit iron butterfly (short) | R408-R410 (short ATM straddle, NULL) cover the body; wings not tested |
| 2.46 | Long call condor (2.46) | Call butterfly with flat middle (4 strikes) | B | Deribit call condor | not found (searched: condor) |
| 2.47 | Long put condor (2.47) | Put butterfly with flat middle | B | Deribit put condor | not found (searched: condor) |
| 2.48 | Short call condor (2.48) | Short call condor (credit) | P | Deribit call condor (short) | not found (searched: condor) |
| 2.49 | Short put condor (2.49) | Short put condor (credit) | P | Deribit put condor (short) | not found (searched: condor) |
| 2.50 | Long iron condor (2.50) | Long strangle + short wider strangle wings | B | Deribit iron condor | not found (searched: iron condor) |
| 2.51 | Short iron condor (2.51) | Short strangle + long wider strangle wings (credit) | P | Deribit iron condor (short) | not found (searched: iron condor) |
| 2.52 | Long box / conversion (2.52) | Long call + short put K1, long put + short call K2 across strikes | A | Deribit box (European settle) vs funding/rates | not found (searched: box, conversion; closest R335 coin-margined locked cash-and-carry DATA_PASS, R405 Deribit locked carry NULL) |
| 2.53 | Collar (2.53) | Long stock + long put + short call | P | Spot + Deribit put/call collar | not found (searched: collar) |
| 2.54 | Bullish short seagull (2.54) | Call spread + short put | B | Deribit seagull | not found (searched: seagull) |
| 2.55 | Bearish long seagull (2.55) | Put spread + short call | B | Deribit seagull | not found (searched: seagull) |
| 2.56 | Bearish short seagull (2.56) | Short call spread wing + long put | B | Deribit seagull | not found (searched: seagull) |
| 2.57 | Bullish long seagull (2.57) | Long call + put spread | B | Deribit seagull | not found (searched: seagull) |
| 3.1 | Price momentum (3.1) | Long top decile 12-1 month return, short bottom, dollar-neutral, monthly | B | Perp cross-sectional momentum | R222 "slow altcoin cross-sections: low beta, residual momentum (+ plain momentum" NULL; R238 NULL; R230 NULL; M017 PARTIAL |
| 3.2 | Earnings momentum (3.2) | Rank by standardized unexpected earnings (SUE) | B | none (no earnings; closest token unlock/listing) | not found (searched: earnings, SUE, post-earnings); M222 N/A (paid data, listed as idea) |
| 3.3 | Value (3.3) | Rank by book-to-price, long cheap short expensive | P | Crypto value: fee yield / NVT-type ratio on tokens | M271 "Fee yield: protocol fees over 30 days... (crypto value factor)" TESTED; R193 owner breadth ask PARTIAL (FX value) |
| 3.4 | Low-volatility anomaly (3.4) | Long low-vol stocks, short high-vol | P | Low-vol / low-beta perps | R222 "low beta, residual momentum" NULL; R238 "IVOL" NULL; M180 PARTIAL (IVOL, MAX) |
| 3.5 | Implied-vol change (3.5) | Long stocks with largest 1-month rise in call IV, short largest put IV rise | B | Deribit IV change by coin (IV term/skew) | R307 risk-reversal NULL; M099 QUEUED (option-surface slope); M174 TESTED |
| 3.6 | Multifactor portfolio (3.6) | Combine value, momentum, etc. ranks | B | Multi-factor crypto ranks (perps) | R238 "Eight cross-sectional features" NULL; R253 allocations NULL; M042 TESTED (ML rankers); R299 PARTIAL |
| 3.7 | Residual momentum (3.7) | Price momentum on Fama-French residuals | B | Perp residual momentum vs BTC/market | R222 "residual momentum" NULL; M017 "Residual momentum split by liquidity tier" PARTIAL |
| 3.8 | Pairs trading (3.8) | Long/short two correlated stocks on divergence | A | Perp pairs (dollar-neutral), cross-venue perp pairs | R250 "Pairs trading on top-20/top-50 perps" NULL; M045 TESTED ("Crypto pairs lose after costs") |
| 3.9 | Mean reversion, one group (3.9) | Residual reversion of N correlated stocks in one group | B | Perp cluster reversion (PCA residual) | R287 "PCA residual reversion (Avellaneda-Lee, M298)" NULL; R380 weekly reversal NULL |
| 3.9.1 | Mean reversion, multiple groups (3.9.1) | Same, K industry groups | B | Perp cluster reversion | R287 NULL; M183 correlation-cluster rotation UNTESTED |
| 3.10 | Weighted-regression mean reversion (3.10) | Regression-weighted reversion of stock returns on a factor | B | Perp reversion | not found (searched: weighted regression, regression reversion); R287 related NULL |
| 3.11 | Moving average (3.11) | Long above MA, short below (price vs SMA/EMA) | B | Perp/spot trend MA rule | R231 "Partial execution of unchanged slow spot trend targets" NULL; R237 "Cross-asset time-series momentum" NULL; no price-MA round found (searched: moving average, MA cross, EMA) |
| 3.12 | Two moving averages (3.12) | MA(10) vs MA(30) crossover | B | Perp/spot MA crossover | same as 3.11; not found as crossover |
| 3.13 | Three moving averages (3.13) | MA(3)>MA(10)>MA(21) stacked filter | B | Perp MA stack | same as 3.11; M210 chartist brute force PARTIAL, and R263 (5,472 chart strategies) NULL |
| 3.14 | Support and resistance (3.14) | Pivot S/R levels, fade or follow | B | Crypto floor pivots, round levels | R248 "Fade a close beyond the prior day floor pivot R1/S1" NULL; R243 pivot breaks NULL; M203 PARTIAL; R306 "Malaysian support and resistance" NULL |
| 3.15 | Channel (3.15) | Buy floor, sell ceiling of a price channel | B | Perp channel/Donchian | M205 "Trendline breaks" UNTESTED; R263 chart families NULL; channel itself not found |
| 3.16 | Event: M&A arbitrage (3.16) | Long target, short acquirer on deal spread | A | none (assumed: no crypto deal-spread market) | not found (searched: merger, M&A, acquisition, deal spread) |
| 3.17 | Machine learning: KNN per stock (3.17) | K-nearest-neighbour return forecast | B | Perp ML classifier/KNN | M042 "ML cross-sectional rankers (ridge, GBM, HGB)" TESTED; R299 "ML cross-sectional rankers (M042)" PARTIAL; M043 walk-forward ML UNTESTED; M040 analog memory UNTESTED; no KNN round found |
| 3.18 | Statistical arbitrage, optimization (3.18) | Mean-variance optimal dollar-neutral stock portfolio | B | Perp stat-arb portfolio optimizer | R253 "Static long-only min-variance, equal-risk and HRP" NULL; M027 PARTIAL (HRP, min variance); R287 NULL |
| 3.19 | Market making (3.19) | Capture bid-ask spread | P | Perp/spot market making, Deribit quoting | M058 BLOCKED (Avellaneda-Stoikov market making); R497 resting order measurement DATA_PASS; R513 PENDING; R522 "make on Deribit's thin new linear perps" PENDING |
| 3.20 | Alpha combination (3.20) | Combine hundreds of machine-mined alphas | B | Perp alpha mix | R299 PARTIAL; R253 NULL; M003 gate TESTED |
| 4.1 | Sector momentum rotation (4.1) | Rank sector ETFs by momentum, long top decile | B | Crypto sector baskets (DeFi, L1, AI) rotation | M183 "Correlation-cluster rotation" UNTESTED; M186 "ETH, SOL and sector-leader lead-lag" UNTESTED; no sector-basket momentum round found (searched: sector) |
| 4.1.1 | Sector momentum with MA filter (4.1.1) | 4.1 with price above MA(T') filter | B | Sector baskets + MA filter | not found (searched: MA filter, sector MA) |
| 4.1.2 | Sector dual momentum (4.1.2) | Relative plus absolute momentum | B | Sector baskets dual momentum | R237 "Cross-asset time-series momentum (12m sign and 1/3/12m blend)" NULL (time-series side) |
| 4.2 | Alpha rotation ETFs (4.2) | 4.1 with regression alpha instead of return | B | Perp alpha rotation | not found (searched: alpha rotation); R222 residual NULL (adjacent) |
| 4.3 | R-squared (4.3) | Combine alpha with R-squared of ETF regression | B | Perp R-squared vs BTC | not found (searched: R-squared, r2) |
| 4.4 | ETF mean reversion, IBS (4.4) | Buy when close near day's low, short when near high | B | Perp internal-bar-strength reversion | R245 "1-day and 7-day reversal books inside the most and least liquid terciles" NULL; R380 NULL; IBS itself not found |
| 4.5 | Leveraged ETFs (4.5) | Daily reset rebalancing of 2x/3x funds | S | Crypto leveraged tokens (assumed: exist, reset daily) | R532 "leveraged-ETF reset at the 16:00 New York close in bitcoin's close hour" PENDING (M565; a TradFi ETF clock, not crypto tokens) |
| 4.6 | Multi-asset trend following (4.6) | Trend across ETFs of several asset classes | B | Multi-coin trend, cross-asset | R237 "Cross-asset time-series momentum" NULL; R239 "FX/index battery" NULL |
| 5.1 | Bond basics (5.1) | Background: zero, coupon, FRN, swaps, duration | - | none | not applicable (background section) |
| 5.2 | Bullets (5.2) | Bonds all maturing at T | B | Dated futures, single expiry curve point | not found (searched: bullet, single-expiry); R301 "Quarterly dated-futures basis cross-section" NULL is adjacent |
| 5.3 | Barbells (5.3) | Long short and long maturity, curve bet | B | Dated futures barbell across expiries | not found (searched: barbell, curve fly) |
| 5.4 | Ladders (5.4) | Equal-weight across n maturities | S | none (assumed) | not found (searched: ladder, bond ladder) |
| 5.5 | Bond immunization (5.5) | Duration match a known future liability | S | Stablecoin/fixed-yield liability matching (assumed) | not found (searched: immunization, duration match) |
| 5.6 | Duration-dollar-neutral butterfly (5.6) | Barbell long vs bullet short, cost neutral | A | Dated-futures curve butterfly | not found (searched: butterfly, fly) |
| 5.7 | Fifty-fifty butterfly (5.7) | Equal-dollar butterfly variant | A | Dated-futures butterfly | not found (searched: butterfly) |
| 5.8 | Regression-weighted butterfly (5.8) | Butterfly weights from regression of short vs long rate changes | A | Dated-futures fly with beta weights | not found (searched: regression-weighted butterfly) |
| 5.8.1 | Maturity-weighted butterfly (5.8.1) | Weights from bond maturities | A | Dated-futures fly | not found (searched: butterfly) |
| 5.9 | Low-risk factor, bonds (5.9) | Long low-risk bonds, short high-risk | P | Low-vol perps/token low-beta | R222 low beta NULL; R238 IVOL NULL |
| 5.10 | Value factor, bonds (5.10) | Long bonds with wide credit spread vs peers | P | Token value/yield | M271 TESTED (fee yield value, adjacent); R193 value untested (FX) |
| 5.11 | Carry factor, bonds (5.11) | Long high roll-down/carry bonds | P | Funding carry, dated-futures carry | R190 "hedged funding carry on liquid perps" CONFIRMED (in-sample); R503 "commodity term-structure carry" PENDING; R474 "hedged TLT carry" PENDING |
| 5.12 | Roll-down the curve (5.12) | Hold bonds that roll to cheaper maturities | P | Dated-futures roll-down | not found (searched: roll-down, rolldown); R503 curve carry PENDING |
| 5.13 | Flattener and steepener (5.13) | Trade 2s10s curve spread | A | Dated-futures calendar spread (curve) | R301 "Quarterly dated-futures basis cross-section" NULL; R501/R502 CME vs Binance basis PENDING; no curve-slope round found |
| 5.14 | CDS basis arbitrage (5.14) | Bond vs CDS basis trade | A | none (assumed: no liquid crypto CDS) | not found (searched: CDS, credit default) |
| 5.15 | Swap spread arbitrage (5.15) | Long swap vs short Treasury, same maturity | A | Funding vs dated-futures basis | R190 CONFIRMED (carry, adjacent); not found (searched: swap spread) |
| 6.1 | Index background (6.1) | Index weighting background | - | Crypto index products (weight rules, rebalances) | not applicable (background section) |
| 6.2 | Cash and carry index arbitrage (6.2) | Long spot basket, short futures when basis above cost | A | Dated-futures cash-and-carry; locked coin-margined carry | R405 "R335's locked cash-and-carry forward on paper on Deribit BTC/ETH" NULL; R335 DATA_PASS; R301 NULL; M244 PARTIAL; M047 BLOCKED (premium carry) |
| 6.3 | Index dispersion trading (6.3) | Long constituent vol, short index vol | A | Coin-level dispersion vs DVOL index (Deribit) | R260 "Flow books A/B/X2 at half size when 30 d cross-sectional dispersion" NULL (gate, not trade); M236 BLOCKED (equity-option dispersion basket); M003 TESTED |
| 6.3.1 | Dispersion, portfolio subset (6.3.1) | Subset of constituents with listed options | A | Coin subset dispersion (assumed: few alts have listed options) | M236 BLOCKED; not found beyond |
| 6.4 | Intraday index ETF arbitrage (6.4) | Two ETFs on the same index, trade mispricing | A | Spot BTC ETFs vs NAV / futures; spot ETF NAV fixing | M304 "ETF fixing hour" QUEUED; R261 TradFi perps NULL |
| 6.5 | Index vol targeting (6.5) | Hold risky asset with vol-target leverage, cash otherwise | S | Vol-targeted BTC/ETH exposure | R225 (R217 volatility target applied forward) PENDING; R382 NULL; M185 PARTIAL (vol forecast as sizing input) |
| 7.1 | Volatility background (7.1) | Background: vol as asset class | - | none | not applicable (background section) |
| 7.2 | VIX futures basis trading (7.2) | Long/short VIX futures vs spot VIX, roll basis | A | DVOL futures basis vs DVOL index (assumed: DVOL futures list on Deribit) | R241 "SVXY in VIX contango" NULL; M214 "VIX term-structure carry" TESTED NULL; R239 VIX reversal NULL |
| 7.3 | Volatility carry, two ETNs (7.3) | Short VXX, long VXZ, rebalanced | P | Short DVOL / short vol via Deribit straddles | M214 TESTED NULL; R241 NULL (SVXY) |
| 7.3.1 | VXX hedge with VIX futures (7.3.1) | Basket of mid-maturity VIX futures instead of VXZ | P | DVOL futures basket (assumed) | not found (searched: VXZ, VIX futures basket) |
| 7.4 | Volatility risk premium (7.4) | Sell ATM straddles, delta-hedge; implied above realized | P | Deribit ATM straddle short, delta-hedged | R408 NULL ("M477 crypto variance risk premium: delta-hedged short weekly ATM straddles"); R409 NULL; family_ledger: "The variance premium is real (R411) but does not survive the hedge at taker costs (R409, R410)"; M215 TESTED (VRP measured, R239) |
| 7.4.1 | VRP with gamma hedging (7.4.1) | 7.4 with gamma hedge rules | P | Deribit short straddle, gamma-hedged | R409 NULL; R410 NULL (cost levers); R292 dealer gamma NULL |
| 7.5 | Volatility skew combo, long (7.5) | Long OTM call, short OTM put (skew bet) | B | Deribit risk reversal | R307 NULL (Deribit 25-delta risk reversal) |
| 7.6 | Variance swaps (7.6) | Trade realized vs implied variance without delta hedge | P | Deribit variance (DVOL) swap-like; no crypto variance-swap product assumed | R408-R410 (VRP via straddles, NULL); O5 "Vomma: does DVOL's own variance forecast realized vol" open, low priority (open_questions.md); M018 PARTIAL (RV forecast race) |

## Counts

Strategies counted: 114 (3 background sections excluded).

By source code (all 114): B 59, P 34, A 17, S 4.

By lab status: found (at least one round or method cited, some only adjacent) 47; not found 67.
By code, not found: B 36, P 20, A 9, S 2. By code, found: B 23, P 14, A 8, S 2.

Note that "found" includes adjacent work. Most option structures have no lab round at all. The lab's option work is limited to straddles (R408-R410, R292, R295), risk reversal (R307) and the Sunday straddle (O7d).

## S- and A-type strategies with a crypto analogue the lab has not run

Ranked by how plausible a forced payer is. "Not run" means no round tests it; a queued method is listed separately.

1. **6.4 spot-ETF creation/redemption against NAV fixing (A; forced payer: authorized participants at a daily NAV fixing).** Lab status: M304 is QUEUED (ETF fixing hour), not run. Data needed: daily NAV and shares outstanding for US spot BTC ETFs, the fixing reference rate history, and the creation/redemption timing. Check data/ first; the fixing-rate series is the key input.
2. **5.13, 5.6, 5.7 dated-futures calendar spreads and butterflies across quarterly expiries (A; forced payer: holders who must roll out of an expiring contract in a fixed window).** Lab status: R301 (cross-section of basis) and M244 (PARTIAL) cover the level, not the calendar spread between expiries. Data needed: daily settlement curves for BTC and ETH dated futures (all listed expiries), with the roll-window dates. Assumed available on Deribit and CME; verify.
3. **4.5 crypto leveraged tokens daily reset (S; forced payer: the token issuer rebalancing to a fixed leverage at the daily reset).** Lab status: not run on crypto tokens. R532 tests a TradFi leveraged-ETF clock, not these. Data needed: token NAV and the venue's reset/rebalance records; availability unverified.
4. **2.52 box / conversion and 2.10-2.11 synthetic-forward parity on Deribit (A; forced payer: weak, the arbitrage is closed by market makers; included for completeness).** Lab status: no box, conversion or parity round. Data needed: Deribit option quotes and trades by strike and expiry, perp and dated-future prices, and the fee schedule. Note R335 and R405 cover locked cash-and-carry, a neighbour, not a parity test.
5. **7.2 and 7.3.1 DVOL futures basis (A; forced payer: none identified in crypto, weak).** Lab status: R241 and M214 test short-vol ETP carry, not the DVOL futures basis. Data needed: DVOL index history (R411 lists DVOL as DATA_PASS) and DVOL futures settlements, whose existence is unverified.
6. **6.3 and 6.3.1 dispersion, constituent vol against index vol (A; forced payer: none identified).** Lab status: M236 BLOCKED; R260 uses dispersion only as a gate. Feasibility is doubtful: listed options exist only for a few coins (assumed), so there is no basket. Verify the listed-option universe before any work.

S-type with analogue already in the lab: 4.5 (R532, not crypto tokens) and 6.5 (R225, R382). S-type with no analogue: 5.4 ladders and 5.5 immunization.

## Not verified and not done

- The Springer retraction label, and its reason. Not confirmed.
- The option rule text beyond the section 2.1 notation (classified from structure names).
- Existence of Deribit DVOL futures, crypto leveraged tokens and an alt-coin option universe: all assumed.
- No data was fetched into the repo. Scratch files are under /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/miss151/ (rows.tsv, table.md).
