# Scout: European exchange-traded crypto products (ETPs/ETNs), 2026-11-30

Status: PARTIAL. Primary sources were reached for two issuers and for the Xetra venue rules.
Most issuer PDFs could not be read, and several issuer pages returned 403, 404 or unreadable binary.
Nothing here is a trade, a size or a status word. Every claim is either quoted from a fetched page or
labelled "not found" or "unverified".

## 1. What the lab already knows (read first)

- `registry/methods.csv:398` (M491): crypto ETP premium or discount to NAV. Status BLOCKED. "No free intraday ETP
  quote or iNAV source identified." Same note cites a Fed FEDS note: median absolute crypto-ETP premium 0.1% in 2024
  (max 19%). Any ETP trade in this scout hits the same data blocker first.
- `registry/methods.csv:395` (M488) and `research/intake/funding_notional_20261103/coinbase_eea_sources_20261106.md:67`:
  "ETP" in the Coinbase files is a **Coinbase CDE futures contract** (ETP-20DEC30-CDE, 0.1 ETH), not an exchange-traded
  product. Do not confuse the two. The CDE data does not help with ETP questions.
- `experiments/closeclock_v2/FINDINGS.md:1` and line 9: bitcoin's New York close hour shows no footprint from
  leveraged-ETF rebalancing (close hour -0.003, t -0.30). This is a bitcoin-side null, not an ETP test.
- `registry/methods.csv:199` (M198, R244): BTC weekend return against the NASDAQ Monday open gap is NULL
  (QQQ t -0.14; gap correlation +0.46 but session correlation +0.07). The closest prior test of a weekend
  gap; the ETP version has the same structure, so the R244 null is the prior to beat.
- `registry/methods.csv:189` (M188): TradFi perps over the weekend vs Monday open is PARTIAL.

## 2. Primary-source table (what was read, and what was not)

| Item | Claim | Source (URL) | Quote or status |
|---|---|---|---|
| CoinShares Bitcoin ETP (BITC) | Management fee cut to 0.15% | https://etp.coinshares.com/news/coinshares-reduces-management-fee-on-europe-s-largest-physically-backed-bitcoin-etp-to-0-15-/ | "a permanent reduction in the management fee on its flagship CoinShares Bitcoin ETP (ticker: BITC) to 0.15%"; "effective immediately" (announcement dated 23 Feb 2026) |
| CoinShares BITC | Valuation | https://etp.coinshares.com/etp/physical-bitcoin/ | "daily Coin Entitlement figure" (no NAV time or benchmark stated on the page) |
| CoinShares BITC | Redemption | same | "built-in 'physical redemption' mechanism" |
| CoinShares BITC | Creation, NAV time, benchmark, ISIN, listing venues, PEA | same | not found on the fetched page |
| CoinShares BITC | Fee history 0.98% (launch), 0.35%, 0.25%, 0.15% | search snippets only (not fetched) | unverified |
| 21Shares Bitcoin ETP | Xetra ticker 21XB GY | DFSA prospectus, cdn.21shares.com (search snippet) | unverified: the PDF body could not be read |
| 21Shares Bitcoin ETP | Redemption in kind unless the Issuer permits cash | mfsa.mt Final Terms dated 20 Dec 2022 (search snippet) | "shall be settled on an in-kind basis unless the Issuer permits such redemption to be settled in accordance with Condition 5.5 (Cash Settlement)". 2022 document, may be superseded |
| 21Shares Bitcoin ETP | Index | same final terms (snippet) | "CCIX Bitcoin USD (CCBTC)" |
| 21Shares (STRC product, a different product) | Redemption fee | final terms (snippet) | "$150 plus 4 bps" per order. Not transferable to the Bitcoin ETP |
| 21Shares product page | Fee, creation, NAV, eligibility | https://www.21shares.com/en-eu/product/21shares-bitcoin-etp | HTTP 404 |
| Xetra trading hours | Continuous trading | https://cashmarket.deutsche-boerse.com/cash-en/trading/etfs-etps/products | "On Xetra, orders can be executed continuously from 9:00 until 17:30." |
| Xetra liquidity (ETFs) | Designated sponsors | same | "Liquidity is provided continuously by Designated Sponsors with binding bid and ask prices." |
| Xetra liquidity (ETCs) | Designated sponsors | same | Designated Sponsors "offer buy and sell prices at high quotation volumes" |
| Xetra crypto ETNs | Coverage | https://cashmarket.deutsche-boerse.com/cash-en/trading/etfs-etps/fokus-crypto-etns | "through 16 providers tracking 24 cryptocurrencies". Issuer list and quotation rules not on the page |
| Xetra closing auction | Call at 17:30, price fixed at 17:35 | search snippets of trading-parameters PDF and Trade-at-Close factsheet | unverified: PDF text unreadable. The factsheet covers German stocks and ETFs |
| Xetra extended window | 08:00-22:00 | search snippet | conflicts with the 9:00-17:30 regular window on the product page; unresolved |
| iNAV on Xetra for crypto ETPs | Publication rule, market maker obligations | none found | not found |
| Creation/redemption rules for any product | who, cutoffs, cash or in-kind | none fully read | not found (except the 21Shares 2022 redemption line above) |
| French CTO or PEA eligibility | any product | none | not found. Do not assume either |
| WisdomTree, Bitwise, VanEck, iShares, Euronext, SIX | all items | WisdomTree page 404; Bitwise page 404 or not reached; others not reached | not found |

Fetch notes: the Deutsche Boerse trading-parameters PDFs (Xetra and FWB) and the 21Shares prospectus returned
compressed PDF binaries with no readable text. The Xetra product page and the crypto-ETN page were readable.

The target of 5-8 products was not reached. Two issuers are partially covered.

## 3. Candidate questions

Each question is a rule difference. The payer must be named, and the cheapest observation is stated.
None has a size yet.

### Q1. Monday 09:00 Xetra open after a weekend move

- Hypothesis: the first Xetra print after a weekend move in bitcoin deviates from bitcoin's own price at
  the same minute by more than the round-trip spread. Opposite: the designated sponsor's binding quotes
  track bitcoin within the spread at 9:00 CET.
- Payer: the buyer or seller who transacts at the open against the designated sponsor's binding quote.
  The sponsor must be paid for the weekend inventory it cannot hedge on Xetra until 9:00. Why must they pay:
  the Xetra quote is binding (quote from the Xetra page above), and the hedge (BTC on 24/7 venues) is available
  only at the cost of a second venue.
- Why not already known: M491 (`registry/methods.csv:398`) covers premium to NAV at any time, not the open
  after a weekend. R244 (`registry/methods.csv:199`) tested the NASDAQ open, not an ETP open. Not tested here.
- Data: BTC hourly bars held at `data/klines_1h/BTCUSDT.parquet` (4.5 MB, present). ETP prices: none held.
  Candidate public endpoints to check (not fetched, not verified): Deutsche Boerse end-of-day ETP files on
  cashmarket.deutsche-boerse.com; issuer NAV history pages. Both need checking before any use.
- Fermi size: not sized (no ETP volume fetched).
- Cheapest observation: after one fetch of Xetra intraday or EOD prices for one product, compare the 09:00
  CET print with the BTC close at 08:00 UTC (winter) across the weekends in the window.
- What would kill it: median absolute deviation at the open below the sponsor's quoted spread, or below
  the round trip (spread plus perp fee), on 20 or more weekends.

### Q2. Xetra close (17:30 CET) against bitcoin at the same minute

- Hypothesis: the ETP's last price drifts from bitcoin between the Xetra close and the next Xetra open
  more than the drift inside the trading session. Opposite: the ETP tracks bitcoin across the close.
- Payer: holders who must trade on Xetra at the close, or who hold overnight. Why must they pay: Xetra trading
  ends at 17:30 (product page), and bitcoin keeps trading. The gap is a rule difference, not an opinion.
- Data: as Q1. Note the time-zone conversion: 17:30 CET is 16:30 UTC in winter and 15:30 UTC in summer. The
  closing auction time is unverified (search snippet, 17:30 call, 17:35 price).
- Fermi size: not sized.
- Cheapest observation: BTC hourly close at 15:00 and 16:00 UTC against the ETP last print on the same days.
- What would kill it: the overnight drift is no larger than the in-session drift on the same days.
- Overlap: `experiments/closeclock_v2/FINDINGS.md:9` already showed no close-hour footprint in bitcoin for
  the US close. This test asks a different question (the ETP's own close, not the US hour), but its prior
  is weak for the same reason.

### Q3. Fee and valuation differences across issuers (low value, listed for completeness)

- Hypothesis: a product's fee gap is a cost to any trade, not an edge. Example: BITC at 0.15% versus a
  0.25% product gives 0.10 percentage points a year. Opposite: none needed.
- Payer: the holder of the higher-fee product. Why must they pay: the fee accrues daily to the coin entitlement
  (`etp.coinshares.com/etp/physical-bitcoin/`, "daily Coin Entitlement figure").
- Data: only BITC's 0.15% is verified. Other issuers' fees are not found.
- Fermi size: not sized.
- Cheapest observation: none needed to kill it. The fee is a fixed cost, and it can only lower the value of
  Q1 or Q2 if they produce an edge.
- What would kill it: it is already a cost, not a signal. Keep it as a cost input for Q1 and Q2 only.

## 4. Open items for the next scout

- Fetch one Xetra end-of-day file for one product (e.g. 21Shares or CoinShares ETP line) and check whether it
  is legal and public. This is the blocker for Q1, Q2 and M491.
- Get the 21Shares current base prospectus text (not the 2022 final terms) and the Xetra trading-parameter
  PDF in a readable form, so the closing auction time and the creation/redemption rules can be quoted.
- Fetch the CoinShares Physical Redemption document (linked from the product page) for the creation process.
- Fetch the Euronext Amsterdam and SIX product pages for the other venues, since the Xetra data alone covers
  one venue.

## 5. What was not checked

- The 21Shares prospectus and Xetra parameters PDFs were not read. Any claim that depends on them is "unverified".
- The 2022 21Shares final terms may be superseded, so the redemption rule is not current.
- The fee history (0.98%, 0.35%, 0.25%) comes from search snippets only.
- No ETP price has been fetched, so no premium, spread or size has been measured.
