# Scout: tokenized stocks (room 2026-11-30)

Scope: issuer and venue pages fetched on 2026-11-30. Quotes are from the fetched page unless marked [S] (secondary:
news, aggregator, third-party analysis, not verified on a primary page). "not found" means not on the page I fetched.
No orders, accounts or logins were used. No bot-check was bypassed.

## 0. What the lab already knows (grep for xstock / tokenized / Backed / Ondo)

- registry/methods.csv and registry/rounds.csv: no row names xStocks, Backed, Ondo or Robinhood tokens.
- registry/methods.csv:400 (M493): "tokenized-stock perps" as a payer (MEXC stock perp funding). Tested in R436 (NULL):
  funding 55%/yr at entry, 15%/yr while held, costs take 45%. Not the same family, but the same payer story.
- research/intake/idea_wave6_20261111.md:17: the off-hours pricing question (weekend overshoot or under-reaction). Same
  question as Q1 below. Lines 59-63 quote IMF, Binance and Cong et al. (secondary; Cong deck not read).
- research/intake/idea_wave6_20261111.md:111: "Kraken xStocks are not available in the EEA [V]". Kraken's own page
  says the same (section 1), but the Kraken FAQ does not (conflict).
- research/intake/idea_wave4_20261111.md:109 and idea_wave5_20261111.md:112: Backed primary docs and Cong et al. slides
  listed, not read. source_methods_20261020.json:16838: off-hours pass-through hypothesis, no test row.
- data/: no folder for tokens (listing checked). Lab's trade.xyz perp hourly bars are in data/xyz_wknd (klines_1h and
  funding for 38 stocks, 2026-04-17 to 2026-11-10; manifest.json). These are perp prices, not token prices.

## 1. Primary-source facts by product

### Backed xStocks (issuer docs.xstocks.fi, FAQ)
- Mint and redeem hours: "Issuance and redemption by minters and redeemers are limited to business days when the US
  market is open, normally 24/5." No cutoff time on the page (not found).
- Who: "Retail users are legally permitted to redeem directly with the issuer, subject to KYC requirements and the
  $5,000 minimum transaction size." Secondary-market trades have no issuer minimum.
- Fees: not found. Redemption "up to T+5": [S] only.
- Dividends: "Dividends received on the underlying equity are reinvested into additional units of the same asset."
- Splits: "token balances adjust proportionally."
- EU or France: not addressed. Only "not marketed, offered, or solicited ... where such activity is prohibited."

### Kraken xStocks (support.kraken.com and kraken.com/xstocks)
- Hours for US-listed names: "Trading is open from 8:00 PM ET on Sunday through 8:00 PM ET on Friday" (Market Hours
  Explained). "Select US-listed xStocks are available for trading on Kraken 24 hours a day, seven days a week."
- The 24/7 list (xStocks FAQ): TSLAx, QQQx, SPYx, NVDAx, CRCLx, AAPLx, HOODx, MSTRx, GLDx, GOOGLx. "All other US-listed
  xStocks trade 24/5 and are not available on weekends."
- Holidays: no trading on market holidays for most US-listed names. UK and EU-listed names follow their exchange hours.
- Fees: "No trading fees when purchasing xStocks with USDG or USD." "A fixed 1% trading fee applies when converting
  xStocks."
- Dividends: "Dividend payouts are automatically reinvested into more of the underlying asset" (via an issuer multiplier).
- Geography, conflict: the FAQ says "available to eligible non-U.S. clients in 110+ countries ... not accessible in the
  US (or to US persons), Canada, UK, or Australia." The xstocks page says "Not available in the US, EEA, and certain
  other regions." France: not found.
- Public REST (api.kraken.com/0/public/AssetPairs, fetched 2026-11-30): 1,437 pairs, none with an xStock base. Ticker
  calls for TSLAx/USD, TSLAXUSD and NVDAXUSD return "EQuery:Unknown asset pair". So the public REST route does not give
  xStock prices, under these names. Kraken Pro's UI or other feeds were not checked.

### Ondo Global Markets (ondo.finance FAQ and legal page)
- Direct mint and redeem: "available 24/5 (Sunday 8:00 pm ET to Friday 7:59 pm ET) for all assets."
- Exception: "24/7 for six of the most actively traded assets": NVDAon, SPYon, CRCLon, TSLAon, QQQon, GOOGLon.
- Halts: minting "may be temporarily halted due to certain corporate actions."
- Trading: "can be transferred and traded peer-to-peer 24/7."
- Dividends: "Dividends are automatically reinvested into the underlying stock (net of applicable withholding taxes)."
- Fees: not found.
- Geography: "Ondo Stocks are offered only outside the United States and only to eligible non-U.S. persons." Legal page:
  "certain Ondo Stocks are only available to professional investors in the EEA/EU." Which names are retail in the EEA, and
  France: not found.

### Robinhood Stock Tokens, EU (docs.robinhood.com/chain/stock-tokens)
- Mint window: "Monday 02:00 CET/CEST - Saturday 02:00 CET/CEST" (DST applies); "not supported outside this window."
  My arithmetic, not on the page: late November this is Sunday 20:00 ET to Friday 20:00 ET.
- Trading outside the window: "End users may still buy and sell Stock Tokens on-chain outside the tokenization window."
- Who mints: market makers place orders; only Authorised Participants subscribe directly from RHJ. "at issuance, the only
  Authorised Participant is BBVI."
- What the token is: "tokenised debt securities issued by Robinhood Assets (Jersey) Limited." Holders get no legal or
  beneficial right in the underlying shares.
- Corporate actions: "manages dividends and stock splits through an onchain multiplier" (uiMultiplier, ERC-8056).
- Fees: not found. EEA or France eligibility: not found on the docs page. Restricted: US, Canada, UK, Switzerland.
- [S] "eligible EU and EEA residents" and weekend app trading planned for early 2027 (news summaries, not verified).
- [S] Weekend measure, SQD (sqd.dev/learn/robinhood-stock-token-volume): Saturday $222.0M and Sunday $270.6M chain-wide
  volume in the week of 29-30 Aug 2026; weekend-to-weekday ratio 1.96x. It is a chain total, not per name, and no
  price gap. Data is SQD's private Portal dataset, not reproducible here.
- [S] A developer blog claims 18.2% weekend volume and 37 of 37 gaps moving toward the gap before the open. Not verified.

## 2. Candidate questions

Each question names the rule that forces a payer. None is sized, because I have no token volume per name from a primary
or public feed.

### Q1. Weekend token price against the weekday mint (Robinhood EU tokens, Ondo)
- Rule: minting stops Saturday 02:00 CET, but on-chain trading goes on. The price that ties the token to the share is
  shut for the weekend.
- Payer: weekend sellers into thin on-chain pools; they cannot create or redeem. Barrier: the mint right, one AP at issuance.
- Hypothesis: the token's Friday-to-Monday gap exceeds the trade.xyz perp's gap on the same name. Opposite: equal.
- Data: token pool prices from a Robinhood Chain RPC or explorer (endpoint not fetched; SQD dataset is private). Perp
  side: data/xyz_wknd/klines_1h/<TICKER>.parquet, already held, ends 2026-11-10.
- Size: not sized. The only figure is the SQD chain-wide weekend volume (section 1), which gives no per-name split.
- Cheapest observation: for 10 weekends, pool price at Friday 16:00 ET and at Monday 09:30 ET on five names, against the
  perp over the same hours.
- Kill: the token gap minus the perp gap is zero after 1x cost, or within 10 bp on every weekend.

### Q2. Kraken's 24/7 names against the 24/5 names
- Rule: 10 names trade 24/7 on Kraken, the other US-listed names 24/5. Backed issuance is closed on weekends, so the
  24/7 names carry weekend flow with no creation to anchor them.
- Payer: weekend sellers of the 24/7 names. Hypothesis: they lead the weekend move, and more of it reverts by Monday's open
  than in the 24/5 names. Opposite: no difference.
- Data: Kraken's weekend trade or OHLC feed for xStock pairs. The public REST route does not show these pairs (section 1).
  Not found: a public feed that works. The lab has no Kraken xStock data.
- Size: not sized.
- Cheapest observation: check whether any public Kraken feed carries the 24/7 names over one weekend, before any
  analysis. If none, this question is blocked on data.
- Kill: no lead or reversion difference between the two groups over 8 weekends.

### Q3. Dividend timing: the multiplier against the ex-date
- Rule: each issuer reinvests the dividend through a multiplier, not cash. Backed and Kraken update it; Robinhood exposes
  uiMultiplier on-chain; Ondo reinvests net of withholding.
- Payer: buyers between the ex-date and the multiplier step. Hypothesis: the multiplier steps late. Opposite: they move together.
- Data: uiMultiplier history from a Robinhood Chain RPC (not fetched); ex-dates from the share issuer's announcements.
- Size: not sized.
- Cheapest observation: for 10 ex-dates on 5 names, the block time of each multiplier change against the ex-date.
- Kill: steps match the ex-date within a session on every event.

### Q4. Mint-hour groups on Ondo
- Rule: six Ondo names mint 24/7, the rest 24/5. Only the six have a weekend creation path.
- Payer: weekend sellers of the 24/5 Ondo names. Hypothesis: the six 24/7-mint names have smaller weekend gaps. Opposite: no difference.
- Data: Ondo token prices (venue not identified; [S] only: Uniswap pools on Robinhood Chain), and underlying closes from
  the lab's Yahoo daily store (per M493).
- Size: not sized.
- Cheapest observation: the same weekend-gap table for three groups: six Ondo 24/7 names, the other Ondo names, and the
  Robinhood names.
- Kill: gap size is the same in all three groups.

## 3. Not found (weakest links)

Backed fees, cutoff and T+5 (only [S]); Kraken EEA status (pages conflict) and any public xStock price feed; Ondo fees
and per-name EEA retail status; Robinhood fees and EEA or France eligibility on the primary page; all weekend volume
shares (only [S]).

## 4. Family verdict

The rule difference is real (mint shut on weekends, token trades) and a payer exists (weekend sellers without an AP).
Sizing and data are missing. Cheapest first step: one token product's pool or trade prices at Friday 16:00 ET and Monday
09:30 ET, not a strategy. French retail access is not confirmed on any primary page, so no test is framed as an EU retail
trade yet.
