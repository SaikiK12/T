# Reader report: SqueezeMetrics GEX and DIX originals

Read in full: three free SqueezeMetrics PDFs (index at https://squeezemetrics.com/ lists these three).
- WP = "Gamma Exposure (GEX)", Mar 2016, rev. Dec 2017, 8 pp. https://squeezemetrics.com/download/white_paper.pdf (text identical to https://squeezemetrics.com/monitor/download/pdf/white_paper.pdf)
- IOB = "The Implied Order Book: GEX Ed.", 6 Jul 2020, 12 pp. https://squeezemetrics.com/monitor/download/pdf/The_Implied_Order_Book.pdf
- SIL = "Short is Long", Mar 2018, 8 pp. https://squeezemetrics.com/monitor/download/pdf/short_is_long.pdf

Page = PDF page (IOB has no printed page numbers). Quotes are from the text layer; ligature glyphs in WP (e.g. "5rst", "eQect") are corrected here.

## Claims table

| # | Claim | Quote | URL | Page |
|---|---|---|---|---|
| 1 | Call GEX per strike | "GEX = Г · OI · 100" (Г = gamma, OI = open interest) | WP | 5 |
| 2 | Put GEX | "GEX = Г · OI · (-100)" | WP | 5 |
| 3 | Dealers long calls, short puts (assumed) | "Call options are sold by investors; bought by market-makers." / "Put options are bought by investors; sold by market-makers." | WP | 4 |
| 4 | Units | "When computing GEX for SPX, we denominate GEX in dollars." (footnote) | WP | 5 |
| 5 | Sum | "The GEX of a stock (or index) is the summation of GEX at every strike price in every available contract." | WP | 5 |
| 6 | Sign reading | "A GEX figure that is positive implies that option market-makers will hedge..." ; "a GEX figure approaching zero will allow the market to move naturally" | WP | 6 |
| 7 | Dealer direction from trades | "Because publicly reported open interest (OI) only tells us the number of contracts in existence" | IOB | 3 |
| 8 | Quartile evidence | "the 1-day standard deviations are 0.55% and 0.85%, respectively" (GEX high vs second-high); VIX lowest vs second-lowest "0.51%" and "0.66%" | WP | 2 |
| 9 | Test design | Figure title "SPX Returns to Prior Day GEX Close (2004 - Present)" | WP | 6 |
| 10 | Sign of GEX | "GEX is very rarely negative." ; "it's never been below $-200mm per SPX point" | IOB | 5 |
| 11 | Range by regime | "daily ranges tighten to an average of 0.20%" ; "average daily ranges rise to 6.00%" | IOB | 8 |
| 12 | Zero GEX | "It means that SPX option dealers are neither providing nor taking liquidity." | IOB | 5 |
| 13 | IV lowers GEX | "When implied volatilities go up, gammas (and thus GEX) move toward zero." | IOB | 6 |
| 14 | Combination (sum) | "it's all additive... we can literally add VEX to GEX" ; "Let's add GEX and VEX together. And let's call it GEX+" | IOB | 8, 9 |
| 15 | Crash mechanism | "crash risk is a function of how many investors have sold puts, plain and simple." | IOB | 9 |
| 16 | DIX | "Very high relative percentages (≥45%) of dollar-weighted short volume are associated with mean 60-market-day returns of 5.3%, as compared to a mean of 2.8%" | SIL | 5 |
| 17 | Intraday buckets | "the mean intraday return of the lower quantile is -0.0593%; the upper, 0.1184%" (12.74M stock-days, 11,254 securities) | SIL | 4 |
| 18 | Thesis | "whenever a market-maker fills an investor's buy order, the MM is facilitating the trade by shorting shares." | SIL | 2 |

## Precise definitions the lab should copy

- **WP GEX (per option):** Γ × OI × 100 for calls, −Γ × OI × 100 for puts; summed over all strikes and expiries (WP p.5). Dealers are assumed long calls and short puts (WP p.4). Units: shares per 1-point SPX move, "denominated in dollars" for SPX (WP p.5). Open interest, not volume. Gamma model: **not seen** in WP.
- **IOB, dealer direction:** DDOI is inferred from transaction-level trade direction and checked against the next-day OI change (IOB p.3). This replaces the fixed WP sign assumption, so the two papers do not use the same dealer position.
- **IOB, gamma model:** Black-Scholes delta, r = 0, implied vol (IOB p.2, p.4). Dealer delta per contract is multiplied by 100 (IOB p.4: 27 deltas = $81,000 at SPX 3000).
- **IOB, "$393 is the GEX" of one put (IOB p.4): not reproduced.** I recomputed with their setup (S 3000, K 2900, T 30/365, IV 20%, r 0, multiplier 100): gamma ≈ 0.00191 per point, so ≈ $574 per point. Their own 50-point example gives $28,150 / 50 = $563 per point. Do not copy $393.
- **VEX:** "An option dealer's delta sensitivity to changes in options' implied volatility" (IOB p.3). No formula is written. Its scale is quoted as "$-400mm per SPX point" (IOB p.8).
- **GEX+ = GEX + VEX** (IOB p.9). This is the only combination in the three papers.
- **Zero gamma / gamma flip:** **not defined and not seen** in any of the three papers (no "flip" or "zero gamma" in the text). The nearest is "GEX near zero" (IOB p.5).
- **DIX:** dollar-weighted dark-pool short volume share across S&P 500 components, from FINRA TRF data (SIL pp.3-5, 7).

## What their evidence does and does not show

- **WP:** one scatter (WP p.6), no table, no N, no t-statistic, no out-of-sample test. The quartile result (WP p.2) gives sample dates **not seen**. Horizon: next day (prior-day GEX). Target: dispersion of 1-day close-to-close returns, read by eye. The paper calls the screen result "yielded excess returns" (WP p.7) with no numbers, and says "All of the above are subjects for further investigation." (WP p.7).
- **IOB:** horizon is daily ranges. Sample "back to 2004" (IOB p.5), "last 16 years" (IOB p.9). Support is scatterplots and anecdotes (2008, 2020), with no regression, no out-of-sample test, and no cost or capacity. The crash mechanism (IOB p.9) is a narrative, and the claim "the ratio of SPX puts bought to sold" (IOB p.9) is not tested. The IOB GEX scale (never below −$200mm per point) and the WP scale (figure axis to −3e9 to +4e9, WP p.6) are not clearly in the same units: a unit mismatch to resolve before use.
- **SIL:** strongest of the three in data: 12.74M stock-days, 2010 onward (SIL p.4), with the stated limit "less than 10 years of data" (SIL p.6). The DIX 60-day figure (SIL p.5) gives no period, no N, no out-of-sample test. The paper says of DIX "Since DIX tends to rise into corrections" with no number.
- No transaction costs, portfolio test or capacity estimate in any of the three.

## Caveats the authors state

- Every option is facilitated by delta-hedgers (WP p.4); hedging bands are unknown and ignored (WP p.5).
- Call direction is partly circular: "(circularly) the effects of GEX" (WP p.4).
- Single-stock use is "subjects for further investigation" (WP p.7).

## Hosts that failed

- https://squeezemetrics.com/download/implied_order_book.pdf returned HTML, not a PDF; use the /monitor/download/pdf/ path above.
- dix.sqzme.co and FINRA/CBOE pages: not fetched, **not seen**.
