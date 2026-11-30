# US-listed crypto leveraged and inverse ETFs: AUM, exposure, benchmark windows, rebalancing demand

Reader note, 2026-11-30. Scope: BTC, ETH, SOL, XRP and MSTR/COIN funds. Sources: issuer fund pages, plus the
few secondary snippets flagged below. The SEC EDGAR prospectuses, N-PORT and CME/CF PDFs did not open (binary or
HTTP 503), so the quotes below are from the issuer web pages as summarised by WebFetch, not from a checked PDF.

## Verification status (read first)
- Every "quote" below is a short extract from a WebFetch summary of the issuer page. It is not a byte-for-byte
  copy. Re-check each one before a money decision.
- Not opened: SEC prospectuses and N-PORT, CF BRR methodology PDF, CME rulebook, IBIT fact sheet (binary or
  HTTP 503). Several issuer figures are undated; conflicts are listed below.

## 1. Fund table (AUM from issuer pages unless marked)

| Ticker | Issuer | Lev | Underlying | Inception (issuer page) | Net assets (issuer page) | Source |
|---|---|---|---|---|---|---|
| BITX | Volatility Shares | +2 | BTC | 06/27/2023 | $584,658,373.94 as of 11/24/2026 | https://www.volatilityshares.com/BITX |
| BITU | ProShares | +2 | BTC | 4/1/24 | $296,693,141, date not labelled (nearest "as of 11/25/2026" is a price date) | https://www.proshares.com/our-etfs/leveraged-and-inverse/bitu |
| SBIT | ProShares | -2 | BTC | 4/1/24 | $144,397,868, date not labelled (nearest 11/25/2026) | https://www.proshares.com/our-etfs/leveraged-and-inverse/sbit |
| BITI | ProShares | -1 | BTC | 6/21/22 | $87,810,410, date not labelled (nearest 11/25/2026) | https://www.proshares.com/our-etfs/leveraged-and-inverse/biti |
| BTCL | REX/T-REX | +2 | BTC | 07/10/2024 | $17,526,600.00 as of 11/24/2026 ("Fund Assets") | https://rexshares.com/btcl |
| ETHU | Volatility Shares | +2 | ETH | 06/04/2024 | $487,263,825.71 as of 11/24/2026 | https://www.volatilityshares.com/ETHU |
| ETHT | ProShares | +2 | ETH | 6/7/24 | $133,373,141, date not labelled (nearest 11/25/2026) | https://www.proshares.com/our-etfs/leveraged-and-inverse/etht |
| SOLT | Volatility Shares | +2 | SOL | 3/20/2025 | $82,487,476.93 as of 11/24/2026 | https://www.volatilityshares.com/SOLT |
| UXRP | ProShares | +2 | XRP | 7/14/25 | $21,681,475, date not labelled (nearest 11/25/2026) | https://www.proshares.com/our-etfs/leveraged-and-inverse/uxrp |
| XRPT | Volatility Shares | +2 | XRP | not checked | $54.49M, P&I fact sheet dated 17 July 2026 (snippet only) | https://etf.pionline.com/fund/XRPT (snippet, not opened) |
| MSTU | T-REX/REX | +2 | MSTR | not confirmed (summary says 09/18/2024) | $200,700,376.80 as of 11/24/2026 ("Fund Assets") | https://rexshares.com/mstu |
| MSTZ | T-REX/REX | -2 | MSTR | 09/18/2024 | $112,190,400.00 as of 11/24/2026 | https://rexshares.com/mstz |
| MSTX | Defiance | +2 | MSTR | 08/14/2024 | $85.28M as of 11/24/2026 ("Net Assets") | https://www.defianceetfs.com/mstx/ |
| CONL | GraniteShares | +2 | COIN | 2022 (Yahoo 2022-08-08; TradingView 2022-08-09) | $623.01M as of 9/18/2026 (Yahoo snippet, not opened) | https://ca.finance.yahoo.com/quote/CONL/analysis/ (snippet) |

No other crypto-linked LETF above $200M checked: the market was not screened.

Exact quotes (issuer pages, as summarised):
- BITX: "twice the performance of BTC for a single day"; BITX "invests in derivative instruments along with
  investments that collateralize those derivative instruments."
- BITU: "BITU invests in futures and swaps and does not directly invest in bitcoin."
- SBIT: "SBIT invests in futures and swaps and does not directly short bitcoin."; objective "-2x the daily performance".
- BITI: "BITI invests in futures and swaps and does not directly short bitcoin."; objective "-1x the daily performance".
- BTCL: "seeks daily investment results, before fees and expenses, of 200% of the daily performance of spot Bitcoin"
  (rexshares.com/btcl); the Cboe listing adds "The Fund will not invest directly in Bitcoin".
- ETHU: "ETHU invests in derivative instruments along with investments that collateralize those derivative instruments."
  The page does not mention swaps.
- ETHT: "ETHT invests in futures and swaps and does not directly invest in ether."
- SOLT: "It does not directly invest in SOL."
- UXRP: "UXRP invests in futures and does not directly invest in XRP."
- MSTU: "The Fund seeks daily investment results, before fees and expenses, of 200% of the daily performance of MSTR."
  Holdings labelled "TRS" (total return swaps); the page does not state the instrument.
- MSTZ: "The Fund will obtain inverse or 'short' exposure through the use of swap agreements".
- MSTX: holdings show "Strategy Inc Swap Marex" and "Strategy Inc Swap Bmo"; the page has no exposure sentence.
- CONL: "uses swaps and options on the stock to get there" (Yahoo snippet, not the issuer page).

Note: ETHT is a ProShares fund, not Volatility Shares.

## 2. Exposure and reset timing
- Counterparties named on issuer holdings tables (not in a prose sentence): BITU: Barclays, JPMorgan, Goldman, Cantor
  Fitzgerald, Citibank, Marex, Nomura. SBIT: Barclays, Goldman, Citibank, Marex, Nomura. ETHT: Marex, Nomura,
  Goldman, Citibank. MSTX: Marex, BMO (labels). Holdings tables are dated only by the page snapshot.
- Reset time: 4:00 pm ET NAV. Assumed, not verified in a prospectus.
- Volatility Shares funds (BITX, ETHU, SOLT) describe futures and collateral, not swaps, on their pages.

## 3. Benchmark windows
- CF Benchmarks BRR New York Variant index page (https://www.cfbenchmarks.com/indices/BRRNY), summarised quote:
  "synchronized to the traditional US financial market close of 1600 New York Time" and "is a once a day benchmark
  index price for Bitcoin". The page does not state the calculation window.
- The 3-4 pm New York window is from a CF Benchmarks blog snippet (cfbenchmarks.com suitability analysis), not from
  the methodology PDF. Assumed until the PDF is read.
- CME CF Reference Rates methodology PDF (https://docs.cfbenchmarks.com/CME CF Reference Rates Methodology.pdf):
  not readable (binary).
- Spot bitcoin ETF NAV: BlackRock IBIT fact sheet (binary, not readable). A search snippet says the BRRNY is "set at 4
  p.m. ET" for the NAV. Not verified from text. Prospectus wording not opened.
- CME BTC futures: standard BTC contract is cash-settled to the BRR, published at 4:00 pm London (search snippet of
  CME rulebook chapter 350/451, not opened). Final settlement: "the BRR's value at that time" (2017 rule filing
  snippet, https://www.cmegroup.com/content/dam/cmegroup/market-regulation/rule-filings/2017/12/17-417S.pdf).
- CME Bitcoin Friday (BFF) futures use the BRRNY at 4:00 pm New York on the last trade date (CME BFF fact card URL
  returned HTTP 503; the text is from a search snippet).
- Daily settlement price time for the standard BTC future: not found. Assumed to be 4:00 pm London; not verified.

So spot-ETF NAV (NY 4 pm, BRRNY) and CME standard futures settlement (London 4 pm, BRR) use different clocks.

## 4. Public estimate of LETF rebalancing as a share of volume
- Not found. The academic LETF papers found are equity-only: Mathis and Moerke (FoFI 2022) and a Swiss study (rp2240)
  on end-of-day rebalancing (https://ideas.repec.org/p/chf/rpseri/rp2240.html). They say rebalancing happens almost
  exclusively at the end of the day. No crypto or volume-share number. Assumed: no public crypto volume-share
  estimate exists in what I could reach.

## 5. Rebalancing demand, +1% underlying day
Formula: AUM x L x (L - 1) x 0.01 (dollars, in millions). All funds trade the same direction on an up day (buy),
since L(L-1) > 0 for L = +2 and for L = -1 and -2. Magnitudes only.

Bitcoin (primary AUM):
- BITX, L=2, 584.658 -> 11.693
- BITU, L=2, 296.693 -> 5.934
- SBIT, L=-2, 144.398 -> 8.664
- BITI, L=-1, 87.810 -> 1.756
- BTCL, L=2, 17.527 -> 0.351
- Total: 28.40 $M per +1% BTC day.
- Alternative, BITU at 586.698 (the other figure, see conflicts): total 34.20 $M.

Ether (primary AUM):
- ETHU, L=2, 487.264 -> 9.745
- ETHT, L=2, 133.373 -> 2.667
- Total: 12.41 $M per +1% ETH day.
- Alternative, ETHU at 708.568 (11/10/2026 snippet): total 16.84 $M.

MSTR (primary AUM):
- MSTU, L=2, 200.700 -> 4.014
- MSTX, L=2, 85.280 -> 1.706
- MSTZ, L=-2, 112.190 -> 6.731
- Total: 12.45 $M per +1% MSTR day.
- Alternative, MSTU 387.07 and MSTX 352.81 (snippet dates May and July 2026): total 21.53 $M.

Extras (not asked):
- CONL (COIN, L=2, 623.01 snippet): 12.46 $M per +1% COIN day.
- SOLT 1.65, UXRP 0.43, XRPT 1.09 $M per +1% day.

These are gross dollar demand, not net. They ignore the swap-hedge positions of the issuers and the creations.
Do not compare them to volume without the volume numbers (not gathered here).

## Conflicts (the snapshot disagrees; I did not resolve them)
- BITU: $296.7M (fetched, undated) vs $586.7M (ProShares snippet, "as of 10/21/2026") vs $1,327M (undated screener).
  Earlier: $1.176B on 11/30/2024 (semi-annual report, snippet: https://www.proshares.com/globalassets/proshares/documents/semi-annual-reports/semiannual_bitu.pdf)
  and $1.26B around 1/17/2025 (mutualfunds.com snippet).
- ETHU: $487.3M (fetched, 11/24/2026) vs $708.6M (snippet, 11/10/2026).
- ETHT: $133.4M (fetched) vs $190.3M and $273.9M (undated snippets).
- BITX: $584.7M (fetched, 11/24) vs $689.6M (11/17, snippet) vs $852.2M (9/1, Yahoo snippet) vs $922M (7/17, P&I).
- MSTX: $85.3M (fetched, 11/24) vs $352.8M (5/18/2026, Defiance snippet) vs $150.9M (7/24, Yahoo snippet).
- MSTU: $200.7M (fetched, 11/24) vs $387.1M (7/1/2026, Yahoo snippet).
- CONL: $623.0M (Yahoo, 9/18) vs $1.05B and $772.5M (TradingView snippets).
- SBIT: $144.4M (fetched) vs $151.2M (holdings snippet).

## Earlier AUM (end-2024, mid-2025)
- BITU: $1.176B on 11/30/2024 and $1.26B around 1/17/2025 (snippets above). Year-end 2024 exact figure not found.
- Mid-2025: not found.

## Open items
1. CME chapter 350 and the CF BRR methodology from a legal copy (exact windows).
2. BITX/ETHU/BITU N-PORT or N-CSR to replace undated figures; confirm the 4 pm ET NAV line.
3. CME BTC daily volume, for the volume-share ratio.
