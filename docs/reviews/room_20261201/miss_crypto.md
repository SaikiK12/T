# Room reader report: crypto predictors and market-structure rules the lab has not looked at

Date: 2026-12-01. Reader: miss_crypto (Haiku room, one report only).

Lab checks used only `registry/rounds.csv` (title search with Grep), `docs/reviews/mechanism_map.md`,
`docs/reviews/family_ledger.md` and `docs/reviews/open_questions.md`. No `experiments/*/journal/` folder was opened.
Grep output was truncated on broad patterns, so every "not found" below lists the terms searched; several hits from
broad patterns were false positives (`DAI` matched "daily", `decile` matched "top-decile", `beta` matched hedge beta).
Scratch text extracts: `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/ltw_1796121514/ltw.txt`
(Liu-Tsyvinski-Wu) and `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/survey_1796121526/s.txt`
(survey).

## Part 1: factor catalogue

### Source A (primary): Liu, Tsyvinski and Wu, "Common Risk Factors in Cryptocurrency", J. Finance 77(2), 2022
- Legal copy: NBER w25882, https://www.nber.org/system/files/working_papers/w25882/w25882.pdf (read as text with pdftotext).
- Sample: weekly, 2014-2018, coins from marketcap.com. 25 price- and market-based factors in four groups (their Table 2).
- Their words: "the returns of the zero-investment strategies are statistically significant for 9 out of the 25 factors."
  The nine: market capitalization, price, maximum price; one-, two-, three- and four-week momentum; dollar volume; standard
  deviation of dollar volume. Sixteen are insignificant (their Section 3.5).
- Their 3-factor model (market, size, momentum) "accounts for the excess returns of all of the nine successful" strategies.

| Group | Factor (LTW Table 2) | Definition | LTW significant? | Lab rounds (Grep on rounds.csv titles) |
|---|---|---|---|---|
| Size | MCAP | log last-day market cap | yes | not found (searched: size, market cap, micro-cap, small-cap, cross-section) |
| Size | PRC | log last price | yes | not found (same) |
| Size | MAXDPRC | max price in formation week | yes | not found (same) |
| Size | AGE | weeks listed | no | partly: R188 and R189 new-listing returns (both NULL), not an age sort |
| Momentum | r1,0 (1 wk) | one-week momentum | yes | partly: R230 (28-day momentum top-3, NULL); no weekly cross-sectional sort found (searched: momentum, reversal, trend, TSMOM) |
| Momentum | r2,0, r3,0, r4,0 | 2-, 3-, 4-week | yes (all three) | same as r1,0: not found at the weekly horizon |
| Momentum | r8,0, r16,0, r50,0, r100,0 | 8, 16, 50, 100 week | no | partly: R230 (28-day only) |
| Volume | VOL | log average daily volume | no | partly: R245 (liquidity terciles, NULL), R236 (Amihud, NULL); not a volume sort |
| Volume | PRCVOL | dollar volume (long low, short high) | yes (about -3.2%/wk) | partly: R245 and R236 test liquidity only inside the top-50 perps |
| Volume | VOLSCALED | volume / market cap | no | not found (searched: turnover, volume, market cap) |
| Volatility | BETA, BETA2 | market beta and its square | no | not found (searched: beta; only hedge beta in R194, R242) |
| Volatility | IDIOVOL | idiosyncratic volatility | no | not found (searched: idiosync, volatil) |
| Volatility | RETVOL | st.dev of daily returns | no | not found (searched: volatil; R382 and R209 are sizing and DVOL, not a sort) |
| Volatility | RETSKEW, RETKURT | skewness, kurtosis of daily returns | no | not found (searched: skew, kurt) |
| Volatility | MAXRET | maximum daily return | no | not found (searched: MAX, lottery, max return) |
| Volatility | DELAY | R2 gain from lagged market returns | no | not found |
| Volatility | STDPRCVOL | st.dev of dollar volume | yes (the only volatility factor) | not found (searched: volatil) |
| Illiquidity | DAMIHUD | Amihud, |return| / dollar volume | no | tested: R236 amihud_v1 (30-day Amihud, discovery +11.9 bp/day t 2.28, validation -9.2 bp/day t -1.07, NULL) |

### Source B (survey, not fully independent): Borri, Liu, Tsyvinski and Wu, "Cryptocurrency as an Investable Asset Class: Coming of Age", arXiv:2510.14435v4 (Feb 2026), Annual Review of Financial Economics 18 (2026)
- Same group as Source A, so it is a survey, not an independent replication. Legal copy: https://arxiv.org/pdf/2510.14435
- Predictors: CSIZE (market cap), CMOM (past two-week return), CVALUE (price-to-new-address ratio) are significant in the
  full sample (size and value negative, momentum positive). Not significant: MOM12, MOM24, VOL (24-week return st.dev),
  VOLUME (24-week dollar volume), CMKT BETA, MKT BETA.
- Its footnote 10 cites Fieberg et al. (2024), who examine 20,736 research designs for 43 sort variables: "size and momentum
  remain consistently robust across various specifications, but the others do not."

| Predictor (survey) | Survey result | Lab rounds |
|---|---|---|
| CSIZE (market cap) | significant, negative | not found (same terms as Source A) |
| CMOM (past 2-week return) | significant, positive | not found at 2 weeks; R230 is 28-day momentum (NULL) |
| CVALUE (price / new addresses) | significant, negative | not found (searched: new address, on-chain, network effect, CVALUE, value factor) |
| MOM12, MOM24 | not significant | partly: R230 (28-day); R237 is 12-month TSMOM on ETF/FX series, not crypto |
| VOL (24-week return st.dev) | not significant | not found |
| VOLUME (24-week dollar volume) | not significant | partly: R245, R236 (liquidity proxies) |
| CMKT BETA, MKT BETA | not significant | not found as a sort (beta appears only in hedge terms: R194, R242) |

### Independent recent check: CTREND (trend factor) replication
- Pang and Wang, "The Cryptocurrency Trend Factor Revisited", arXiv:2611.01951 (Nov 2026). Legal copy: https://arxiv.org/pdf/2611.01951
- Their abstract (read in the fetched text): the stage-one correction "lowering its annualized Sharpe ratio from 2.08 to 1.48";
  after the comprehensive correction, "the mean return, Sharpe ratio, and alpha fall to 0.05%, 0.01, and −1.38%, respectively,
  and the alpha is no longer significant."
- Lab: not found (searched: CTREND, trend factor). R242 (vol-managed trend, validation +2.0 t 0.52, NULL) and R230 are
  adjacent but not CTREND.
- Not read: Fieberg et al., JFQA 2025 (CTREND original); ScienceDirect "Cryptocurrency anomalies and economic constraints"
  (fetch returned HTTP 403).

## Part 2: market-structure rules

Map status for the rows listed in the brief (from `docs/reviews/mechanism_map.md`): stablecoin mint/redeem "not mapped";
funding interval and caps, settlement and expiry, listing and delisting, spot lending, index-fund rolls: "partly" or
"NULL"; mark price and liquidation: mapped rule, no edge tested; margin regimes: "not yet read for an edge".

| Mechanism | Rule, as the primary source states it (URL, read or not) | Who is forced to trade, when | Barrier | Cheapest observation | Data or API | Lab rounds |
|---|---|---|---|---|---|---|
| Stablecoin redeem: USDC | Circle: direct redemption is for "exchanges, institutional traders, banks, and large financial institutions"; "Mint is not available to individuals or small businesses." No minimum, fee or cut-off stated on the page. Monthly attestations. https://www.circle.com/en/usdc (read) | holders off-peg on a stress day | institutional-only redemption; retail can only trade the peg on exchanges | distribution of USDC/USD price on two exchanges, 2024-26, and the tails on stress days | exchange candles (public) | not found (searched: stablecoin, USDC, USDT, Tether, peg, redeem). open_questions Q19 mentions USDC only as FX exposure |
| Stablecoin mint/redeem: USDT | not read (Tether docs not fetched) | unsure | unsure | unsure | unsure | not found (same terms) |
| Stablecoin mint/redeem: USDe (Ethena) | https://docs.ethena.fi/technical-design/minting-usde/mint-and-redeem-key-functions (read): minter and redeemer roles are held by "Ethena Labs, with 20 EOAs" each; "a maximum limit for the number of USDe tokens that can be minted or redeemed per block." No cooldown on the mint page; the sUSDe unstake cooldown is on another page (search snippet, not verified). A KYC/KYB claim appears only in a search snippet, not on this page | the hedge desk must short perps as supply grows; funding flows to the short side | minting is role-gated; retail cannot mint | daily change in USDe supply (on-chain) against next-day ETH and BTC perp funding | on-chain USDe supply; public funding history | partly: R190 (hedged funding carry, CONFIRMED), R191, R207 (carry crash, reversed). No USDe-supply flow test found (searched: USDe, Ethena, stablecoin, supply) |
| Spot ETF creation/redemption | SEC press release 2025-101, "Washington D.C., July 29, 2025": in-kind creations and redemptions permitted for bitcoin and ether ETPs, where they "were limited to creations and redemptions on an in-cash basis." https://www.sec.gov/newsroom/press-releases/2025-101-sec-permits-kind-creations-redemptions-crypto-etps (read). The release gives no cut-off time | authorized participants arbitraging the ETF to NAV | AP status (large brokers); retail cannot create | premium or discount to NAV on large-flow days against other days | issuer daily holdings and shares outstanding; NAV (public) | not found (searched: ETF, creation, redemption, in-kind). R237 is an ETF-series TSMOM, not creation flows |
| Auto-deleveraging (ADL) and insurance fund | Hyperliquid liquidation page (read): "Positions that are below 2/3 of the maintenance margin can be taken over by the liquidator vault"; "the pnl stream from liquidations go entirely to the community through HLP." https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations. The ADL ranking rule is not on this page: unsure | counterparties on the profitable side of a bankrupt account | leverage and side | count of vault takeovers and ADL events against the price move that caused them | Hyperliquid public data (availability unsure) | not found (searched: ADL, deleverag, insurance fund, liquidat, oracle). R206 (liq_v1, fade of Gate liquidation spikes, NULL) is centralized-exchange only |
| Liquidation engines and fees | as above; fee schedule not read | liquidated accounts | leverage | liquidation volume against mark-to-last gap | Hyperliquid public data | partly: R206 (CEX, NULL, h12 -36 bp/day net) |
| Oracle and mark update, DEX perps | Hyperliquid mark: median of {oracle + EMA150s(mid - oracle), median(bid, ask, last), median of Binance, OKX, Bybit, Gate, MEXC perps}; liquidation on the mark (mechanism_map row "Mark price and liquidation"; HL docs) | accounts whose mark crosses maintenance, after a lagged move at another venue | lag and cost | lag between a Binance move and the Hyperliquid mark-triggered liquidations | Hyperliquid candles and mark (public) | mapped, no edge tested; not found (searched: oracle, mark price) |
| Token unlock schedules, vesting cliffs | project schedules | sellers at cliffs | not a barrier issue | — | — | tested: R180 (forward, armed), R181 (CONFIRMED in-sample), R258 (PARTIAL), R265-R266 forward. Excluded from the ranking |
| Liquid-staking redemption queue (Lido stETH) | Lido help centre: "Under normal circumstances, the stETH or wstETH withdrawal period can take anywhere between 1-5 days"; queue size, validator exits and bunker mode can lengthen it. https://help.lido.fi/en/articles/7858315-how-long-does-an-ethereum-withdrawal-take (read) | holders who need ETH before the queue clears | queue time and capital; a discount to ETH is the only fast exit | daily stETH/ETH market ratio against queue length, 2024-26 | Lido withdrawal queue state (on-chain); DEX pool prices | not found (searched: stETH, Lido, staking, liquid staking) |
| Exchange listing rules (Upbit, Coinbase, Binance) | Binance: no primary page read for this brief. Upbit and Coinbase rules not read | buyers at a listing | Upbit requires a Korean account (unsure for other terms) | announcement-to-listing return on Coinbase listing dates | exchange announcement feeds | Binance tested: R271 (64 families, NULL), R188 and R189 (perp listing fade, NULL), R272 (forward, running). Upbit and Coinbase: not found (searched: listing, Upbit, Coinbase) |
| Index inclusion and CME CF reference rates | CF Benchmarks BRTI page read: it covers BRTI for event contracts; the BRR fixing time is not on the page (unsure) https://www.cfbenchmarks.com/indices/BRTI | index funds, futures settling on the fixing | public, one exchange | — | — | index-fund rolls (GSCI, BCOM): R529 NULL. Crypto index rebalances: not found (searched: index, rebalance, reference rate) |
| Options expiry and settlement (Deribit 08:00 UTC) | Deribit support: daily options expire at 08:00 UTC; delivery price is the time-weighted average of the index over the last 30 minutes, index computed every 4 seconds (https://support.deribit.com/hc/en-us/articles/29734325712413-Settlement; search snippet, not fetched). A Coinbase help page says the daily 08:00 UTC settlement does not apply to options; this conflict is open | options hedgers unwinding into settlement | options depth | spot return in the 07:30-08:00 UTC window on expiry days against other days | Deribit public index | partly: options family (11 tests, 0% pass); R209 (DVOL minus realized, NULL); open_questions O7, O7d (weekend straddle), O4 (vanna, closed at Fermi) |
| Regional premium and capital control (Korea, Coinbase premium) | open_questions K2: Korea's FX act (effective about 2026-12-03, secondary source); USDT/KRW premium median +1.4% (2024-25), -0.04% (2026) | Korean buyers | capital control; no KRW account for a French retail account | — | — | partly: R210 (Coinbase premium, NULL), K2 (open, forward). Excluded from the ranking (barrier) |
| Funding intervals and caps | mechanism_map "Funding formula" row (floor venues, clamp); interval differences by venue not read | longs on floor venues | — | — | funding history | partly: R223 (settlement capture, NULL), R271 (1-hour funding long, NULL), R272 (forward) |
| Pre-IPO and pre-launch perps | mechanism_map row: oracle switches at listing; xyz, Lighter, Variational; "watch" | buyers before listing with no hedge | no hedge pre-listing; retail can buy on trade.xyz | sign of the conversion-hour move against the pre-IPO mark gap | Hyperliquid candles; each IPO's first print | partly: open_questions L2 (P about 0.20, open); mechanism_map M296 untested |

## Ranked: 8 untested items most likely to hold a forced payer behind a barrier a French retail account can cross

Ranking is my judgement from the table. The forced-payer and barrier claims are the weakest part of this report.

1. **Lido stETH/ETH discount against queue length.** Forced: holders who need ETH inside the 1-5-day queue. Barrier: queue
   time and capital, and a wallet or DEX is available to retail. Cheapest test: daily stETH/ETH market ratio against queue
   length, 2024-26, and its drift after queue spikes. Source: https://help.lido.fi/en/articles/7858315-how-long-does-an-ethereum-withdrawal-take
2. **ETF premium or discount to NAV on creation-heavy days** (in-kind since 2025-07-29). Forced: authorized participants
   and issuers. Barrier: AP status; retail sees the premium and may trade the ETF if the broker lists US ETFs (unsure).
   Cheapest test: premium to NAV on large-flow days against other days. Source: https://www.sec.gov/newsroom/press-releases/2025-101-sec-permits-kind-creations-redemptions-crypto-etps
   (cut-off time not stated: unsure).
3. **USDe supply against next-day perp funding** (Ethena). Forced: the hedge desk shorts perps as supply grows. Barrier: role-gated
   minting (retail cannot mint), but the hedge is replicable in perps. Cheapest test: daily USDe supply change against next-day
   ETH and BTC funding. Source: https://docs.ethena.fi/technical-design/minting-usde/mint-and-redeem-key-functions
4. **Deribit 30-minute pre-expiry index window (08:00 UTC).** Forced: options hedgers unwinding into settlement. Barrier: options
   depth, but retail trades spot and perps. Cheapest test: spot return in 07:30-08:00 UTC on expiry days against other days. Source:
   https://support.deribit.com/hc/en-us/articles/29734325712413-Settlement (conflict with Coinbase's page is open).
5. **Hyperliquid liquidator-vault takeovers and ADL.** Forced: accounts below 2/3 of maintenance margin, and ADL counterparties.
   Barrier: leverage and side; a retail perp account can cross. Cheapest test: vault takeovers against the price move at takeover.
   Source: https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations (ADL rule not on the page: unsure).
6. **Mark-driven liquidations on DEX perps, lagged to other venues' perps.** Forced: accounts whose mark crosses maintenance after a
   CEX move. Barrier: lag and cost. Cheapest test: lag between a Binance move and Hyperliquid liquidations. Source: mechanism_map
   row "Mark price and liquidation" (Hyperliquid docs, cited there).
7. **Pre-IPO and pre-launch perp conversions.** Forced: buyers before listing with no hedge. Barrier: no pre-listing hedge; retail can
   trade the perp. Already in the register as open_questions L2 (P about 0.20); M296 untested. Cheapest test: sign of the
   conversion-hour move against the pre-IPO mark gap. Source: mechanism_map row "Pre-IPO and pre-launch perps".
8. **USDC/USD peg dislocations.** Forced: holders on a stress day. Barrier: redemption is institutional-only (Circle), so the
   arbitrage leg is closed to retail and the trade is on exchanges only. Likely small (rare events): unsure. Cheapest test:
   distribution of USDC/USD on two exchanges, 2024-26, and the tails on stress days. Source: https://www.circle.com/en/usdc

Excluded from the ranking: token unlocks (tested, R180/R181/R258), Korean premium (no KRW account for a French retail
account; K2 open), Upbit listing rules (Korean account barrier), CME and CF reference-rate timing (not verified), and the
Source A and B size and new-address predictors (predictors, not forced flows; a crypto size or value sort is an untested
predictor for the registry, not a forced payer).

## What was not checked
- Tether (USDT) mint and redeem rules: not read.
- Upbit and Coinbase listing rules: not read; Binance listing rules were tested by the lab, not read here.
- CME CF Bitcoin Reference Rate fixing time: not verified (the page read covered BRTI only).
- Hyperliquid ADL ranking rule: not on the page read.
- Deribit settlement: read from a search snippet (support.deribit.com); the learn.deribit.com host did not resolve.
- Ethena KYC/KYB claim: from a search snippet only; the mint page read says minting is role-gated.
- Lido 1-5 day figure: read on the Lido help page; the finalization mechanics were not checked against the contract.
- Liu-Tsyvinski-Wu: read from the NBER PDF text, not from an independent reproduction.
- Survey Source B and the CTREND replication: read from arXiv PDFs; the ScienceDirect 2024 anomaly replication was not read (HTTP 403).
- Lab checks are title searches only; the truncated Grep lines were not individually checked, so "not found" means no title matched the listed terms.
