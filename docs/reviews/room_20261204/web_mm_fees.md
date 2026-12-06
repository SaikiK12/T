# Web research: retail-reachable market making, liquidity provision and rebate economics (2026-12-04)

Room 2026-12-04, web reader. This is a reading. It changes no verdict, runs no statistic, places no order and
registers nothing. Every number from the web is labelled by source quality. Every euro figure is my arithmetic from
stated inputs, not a measurement. Quotes are under 25 words; the rest is paraphrase.

## 0. Bottom line

- **Two candidates are worth acting on first: the HLP and LLP deposits.** They are the only ones with a rule that lets
  a EUR 2-10k account in, a lab series already held, and a forward read already running (R446, R447). Both are
  passive. Neither is a make-and-hedge book.
- **Active maker rebates are out of reach.** Hyperliquid's rebate tiers need a share of exchange-wide maker volume
  that a EUR 10k account cannot reach by orders of magnitude (section 3). The venues with real maker programs
  (Bybit RPI maker, Binance RPI) either restrict who may place the orders or do not serve France.
- **The empirical record on retail maker fills is negative, and it is on the easiest venue.** Albers et al. find a
  loss on the tightest market there is (Binance BTC, one-tick spread). The lab's own R522 (-26.7 bp a fill on Deribit
  thin perps) and R543-R544 (the R513 saving is in doubt) agree. Nothing I found changes that.
- **Everything that needs the owner to be inside a venue's terms excludes the venues the lab used for carry.**
  Binance (stopped serving France 1 Jul 2026), Bybit global, MEXC, Gate and KuCoin all exclude France (section 2).
  I rank nothing that depends on them, including the owner's 2026-11-16 note that those venues are back in scope.
  That note conflicts with today's instruction, so today's instruction wins.

## 1. Ranking

Score = P(real) x EUR per year / H. H is hours: the hours to run the cheapest falsification, plus P(real) times the
hours to deploy. All three inputs are my judgement, not measurements. EUR is for a EUR 5k account, as an excess over
the 4% bill rate where the candidate is a yield, and as a cost saving where it is a route.

| Rank | Candidate | P(real) | EUR/yr at 5k | H (test + P x deploy) | Score EUR/h | Rule status |
|---|---|---|---|---|---|---|
| 1 | HLP deposit | 0.30 | 220 | 1 + 0.30 x 2 = 1.6 | 41 | allowed |
| 2 | LLP deposit (LIT-staked, LIT hedged) | 0.40 | 300 | 1 + 0.40 x 6 = 3.4 | 35 | allowed |
| 3 | Zero-fee retail-protected taker routes (Paradex retail, Lighter Standard) | 0.50 | 150 | 6 + 0.50 x 8 = 10 | 7.5 | allowed, limits apply |
| 4 | Passive entries on carry legs (R513 line) | 0.12 | 120 | 1 + 0.12 x 25 = 4.0 | 3.6 | allowed |
| 5 | Make-and-hedge quoting on speed-bump venues | 0.04 | 500 | 12 + 0.04 x 80 = 15.2 | 1.3 | allowed if real risk; wash if not |
| 6 | Fee-share income (builder code, referral, vault leader) | 0.05 | 100 | 4 + 0.05 x 60 = 7.0 | 0.7 | allowed with real third parties only; regulatory risk |

- P(real) means: the stated net edge is positive at the owner's size for the next 12 months, at no less than half the
  stated euro figure, after fees, adverse selection and a venue-risk haircut.
- **Scale check.** At this account size, route and cost candidates (3, 4) are worth tens to low hundreds of euros a
  year. Only the two vault deposits can plausibly reach the hundreds. None of them is a breakthrough on its own.
- Candidates 1 and 2 are not independent. Both are short the tail where a toxic or manipulated trade hits the pool.
  Hold one, or split a single yield sleeve across both.

## 2. Rule-allowed versus wash, Sybil or excluded

**Allowed by the published rules (as read):**
- Depositing into a protocol pool (HLP; LLP with a LIT stake).
- Resting real orders that carry real inventory risk, hedged on another venue. Positions change hands, so it is not a
  wash trade.
- Placing orders through Paradex's documented interactive JWT, if the account stays inside the retail limits.
- Sharing a referral code or building a front-end for real third parties.

**Do not do (wash, Sybil, self-dealing, or outside the terms):**
- Trading between your own accounts or sub-accounts to earn points or rebates. Lighter's self-trade prevention
  cancels the resting order of a same-account match
  ([Lighter STP](https://docs.lighter.xyz/trading/self-trade-prevention)). Lighter removed self-trade, wash and Sybil
  points from Season 2 ([Phemex report](https://phemex.com/news/article/lighter-concludes-season-2-points-distribution-addresses-malicious-activities-49274)).
- Closing offsetting positions around a points cutoff. Aster's Stage 3 FAQ warns against it
  ([Aster FAQ](https://docs.asterdex.com/stage-3-dawn/faqs)).
- Self-referral through a second wallet. Paradex excludes self-referrals from XP commissions
  ([Paradex affiliate page](https://docs.paradex.trade/docs/xp-referrals/affiliate-referrals), snippet only). Hyperliquid's code
  works only at sign-up, so a second wallet would be the only route, and I found no Hyperliquid text that allows it.
- Routing your own fills through your own builder code. It is not prohibited, but the fee goes from you to you. Net
  zero, so there is nothing to gain.
- Staying on Paradex's retail tag after exceeding its limits. The docs say the account falls back to Pro and loses
  RPI access ([Paradex trader profiles](https://docs.paradex.trade/trading/trader-profiles)). Do not rotate accounts to stay under.
- Any use of a venue that excludes France by its terms, including through a VPN.

**Excluded for a French resident (not recommended; this is the owner's call, not mine):**

| Venue | Evidence | Quality |
|---|---|---|
| Binance | French unit stopped crypto services on 1 Jul 2026 ([Binance Square, email text](https://www.binance.com/en-IN/square/post/338065974992962)) | Binance's own post, quoting its email |
| Bybit (global) | Clause 11.3, effective 16 Oct 2026, lists France ([coinperps](https://www.coinperps.com/learn/bybit-restricted-countries)). Bybit EU does not offer perps ([micalicense.com](https://micalicense.com/)) | Secondary |
| MEXC | User Agreement prohibits France ([kagels-trading](https://kagels-trading.com/blog/mexc-review/)); a report of a phased exit ([academyx](https://www.academyxonline.com/blog/avis-mexc)); the lab read the terms itself on 2026-11-10 (`docs/reviews/venue_access_fr_20261110.md`) | Secondary plus lab |
| Gate, KuCoin | Lab's own read of the terms (same file) | Lab |
| Aster | On the AMF blacklist since 2026-02-27 ([AMF](https://protectepargne.amf-france.org/acteurs-listes-noires/produits-derives-sur-crypto-actifs/wwwasterdexcom)). Its terms name only sanctioned jurisdictions in the snippet I saw | AMF primary; terms not read in full |

**Not checked:** France status in the terms of Paradex, Extended and Bitfinex, and the AMF blacklist for Hyperliquid,
Lighter, Paradex and Extended. Hyperliquid's own terms returned nothing readable; the US and Ontario restriction
comes from secondary sources and the lab. The AMF amended its CFD decision on 19 Nov 2026 to cover crypto
perpetuals sold to French retail ([TradingView/Invezz](https://www.tradingview.com/news/invezz:49ee2f466094b:0-amf-caps-leverage-on-crypto-perpetuals-sold-to-french-retail-investors/)).
The duty falls on the seller, but it matters for any perp leg (candidates 2, 3, 4, 5).

## 3. Venue rules, as read (primary pages unless marked)

| Venue | Rule | URL | Who pays | Reach at EUR 2-10k |
|---|---|---|---|---|
| Hyperliquid perps | Base 0.045% taker, 0.015% maker. Rebate tiers 1-3 (-0.001% to -0.003%) need >0.5%, >1.5%, >3.0% of 14-day weighted maker volume | [fees](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees) | Takers | No (below) |
| Hyperliquid staking | HYPE staked: 5% off at >10, up to 40% off at >500,000 | same | Venue | Cosmetic: 5% of 1.5 bp is 0.08 bp |
| Hyperliquid HIP-3 growth mode | At least 90% off all-in fees, and 90% lower rebates | same | Deployer and venue | Cuts the cost of TradFi-perp legs |
| Lighter Standard | 0 maker, 0 taker on regular orders; 1 bp on TWAP and RFQ. Taker 300 ms, cancel and modify 300 ms, maker 0 ms | [fees](https://docs.lighter.xyz/trading/trading-fees) | No one | Yes |
| Lighter Premium | 0.40 bp maker, 2.80 bp taker. Cancels and post-only are not delayed. Taker delay 140 ms | same | Takers | Yes, with a latency stack |
| Lighter LLP | Open to LIT stakers only: 1 LIT staked allows 10 USDC deposited. 5-minute withdrawal cooldown. Liquidation fee up to 1% goes to LLP | [LIT utility](https://docs.lighter.xyz/about-lighter/lit-utility), [pools](https://docs.lighter.xyz/trading/public-pools), [liquidations](https://docs.lighter.xyz/trading/liquidations-and-llp-insurance-fund) | Liquidated accounts, takers crossing LLP quotes | Yes, via LIT |
| Hyperliquid HLP | No performance fee, 4-day lock-up; user vaults 1 day, 10% profit share to the leader | [protocol vaults](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/protocol-vaults), [depositors](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/for-vault-depositors) | Traders, liquidated accounts | Yes |
| Paradex retail | 0% maker and taker. Retail orders: 300 ms bump on submit and cancel; 3/s, 30/min, 500/h, 2,000/24h; queue priority over API at each price level; access to RPI liquidity | [fees](https://docs.paradex.trade/trading/trading-fees), [profiles](https://docs.paradex.trade/trading/trader-profiles), [RPI](https://docs.paradex.trade/trading/rpi) | RPI makers | Yes |
| Paradex Pro | 0.5 bp maker; taker 4.5 bp base, floor 1.75 bp. Pro takers get 30% off when they hit retail passive orders (FastFills) | [fees](https://docs.paradex.trade/trading/trading-fees), [FastFills](https://docs.paradex.trade/trading/fastfills) | Pro takers | n/a |
| Aster | Maker 0 on all crypto perps; taker 4 bp (general), 10 bp (Group B), 1.25 bp (RWA). RWA maker volume counts 10x toward VIP | [fees](https://docs.asterdexcorp.com/trading/perpetuals/fees-and-specs/fees), [VIP](https://docs.asterdexcorp.com/program-and-rewards/vip-program) | Takers | Regulator flag (section 2) |
| Extended | 0 maker, 2.5 bp taker (0.01% on RWA; secondary). **RFQ markets reverse the roles:** your resting order pays the taker fee | [API docs](https://api.docs.extended.exchange/) (RFQ section, primary) | Resting users on RFQ markets | Do not rest orders there |
| Bitfinex | Zero maker and taker fees on spot, margin, perps, from 17 Dec 2025 | [blog](https://blog.bitfinex.com/products/bitfinex-introduces-zero-fee-trading/) | Bitfinex | France status not read |
| edgeX | Perps regular tier 4.0 bp maker, 4.5 bp taker on one help page; another snippet shows lower VIP numbers. Inconsistent, so unverified | [help page](https://edgexhelp.zendesk.com/hc/en-001/articles/14706963968911-Spot-Trading-Fee-Structure-Fee-Calculations) | | Maker is not cheap |
| Bybit RPI maker | Only approved market makers may place RPI orders; others get an error | [help centre](https://www.bybit.com/en/help-center/article/Retail-Price-Improvement-RPI-Order) | RPI takers (retail) | No |
| Bybit `rpiTakerAccess` | API takers may opt in per order. 50 ms delay, market orders only; the Bybit announcement dates it to 12 Jun 2026 | [announcement](https://announcements.bybit.com/en/article/rpi-liquidity-now-available-to-api-taker-orders-bltb943887bfa4c4d17/) | RPI makers | France excluded |
| Binance RPI | Post-only, matches app and web orders only; the announcement says all eligible futures users may use it (search snippet; page did not render) | [announcement](https://www.binance.com/en/support/announcement/detail/d0ed1c8add7848c8b3e5a87bbabf6300) | Retail takers | France excluded |
| MEXC 0-fee | Lab found 108-143 contracts at 0/0 on the web app; the API pays 6/8 bp | `research/intake/fee_map_20261116.md` | MEXC | France excluded |
| Hyperliquid builder codes | Up to 0.1% perps, 1% spot; the builder needs 100 USDC; users approve a max fee | [builder codes](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/builder-codes) | The user | See candidate 6 |
| Hyperliquid referrals | Code after $10k volume; 10% of referred fees; referred user gets 4% off the first $25M | [referrals](https://hyperliquid.gitbook.io/hyperliquid-docs/referrals) | Venue | Small |

**Why Hyperliquid's rebate tier is out of reach (my arithmetic).**
- DefiLlama puts Hyperliquid L1 perp volume at $60.9B for the 7 days to 2 Dec 2026
  ([DefiLlama](https://defillama.com/perps/chain/hyperliquid-l1)). Over 14 days, that is about $122B.
- Each trade has one maker, so exchange-wide maker volume is about the same. The 0.5% tier then needs roughly $0.6B
  of weighted maker volume in 14 days, or $44M a day. The fee page I read does not define the denominator. I read
  it as a share of exchange-wide maker volume.
- A EUR 10k account would have to turn over about 4,000 times a day. Kill by arithmetic.

## 4. Published empirical evidence on retail maker adverse selection

**Albers, Cucuringu, Howison, Shestopaloff, [arXiv 2502.18625](https://arxiv.org/abs/2502.18625) (v2, Nov 2025).**
The in-repo reader report has the page-level numbers (`docs/reviews/room_20261203/reader_maker.md`). I re-checked the
abstract only.
- Binance BTC perp, minimum-size maker orders at the touch, one week in Feb 2024 and ten days in Aug 2024. The
  spread is one tick (about 0.03 bp), the fee assumes the best tier (1.5 bp taker, -0.5 bp maker).
- Fill likelihood and post-fill return are negatively related. Front-of-queue fills in a large near-side queue earn
  a positive markout; back-of-queue fills lose.
- Naive maker strategy: about -0.44 bp per round trip net of rebate. A logistic filter on 173 features reaches about
  +0.71 bp, which the authors call unlikely to scale and dependent on the best fees.
- **Reading for this lab.** Albers measured the case where the spread is almost nothing and the rebate is the profit.
  The lab's thin books are the opposite: wide spread, high toxicity per fill. Their result does not transfer in
  either direction. It only says the easy case is marginal.

**Lab results on the same question (all from repo files):**
- R522, `experiments/dmake_v1/FINDINGS.md`: quoting around the index on Deribit thin perps lost 26.7 bp a fill at
  k = 15 bp, 205,771 fills. It is a trade-through lower bound, not a touch-level result.
- R497, `experiments/gatemaker_v1/FINDINGS.md`: hedged maker cost on Gate by volume band was -6.23, +0.05, +1.00 and
  +1.83 bp, with every trade at the touch counted as a fill. The sign pattern is the toxicity pattern: the thinnest band
  has the biggest 5-second markout (+8.23 bp).
- R543, R544: R513's +4.91 bp falls to +0.30 bp at five minutes' latency, and the candle-open artefact may mean
  the true figure is negative (about -7 bp by the lab's scaled bound). R545 has not run (PREREG only).

**Follow-ups and adjacent work (none replicates Albers on another venue):**

| Paper | What it adds | Weight |
|---|---|---|
| [arXiv 2409.12721](https://arxiv.org/abs/2409.12721), Lalor and Swishchuk | CME futures (ES, NQ, CL, ZN). Its text says adverse fills are mechanical and occur in the majority of executions in its data; simulations that ignore them inflate maker results | Not crypto. Good method warning |
| [arXiv 2602.00776](https://arxiv.org/abs/2602.00776), Bieganowski and Slepaczuk | Binance Futures, 1-second data to Oct 2025. A fixed-depth maker backtest suffers significant losses in a flash crash while its taker strategy does well | One paper, backtest |
| [SSRN 6693260](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6693260), Chang | BTC perp, passive-buy toxicity from order-book states | Abstract only; the page returned 403 |
| [arXiv 2606.15715](https://arxiv.org/abs/2606.15715), Hyperliquid TWAP study | Announced TWAP orders move price about 10 bp less than unannounced ones; no cost on others | Taker-side impact, not maker fills |
| [arXiv 2607.11888](https://arxiv.org/abs/2607.11888) | Theory of zero-fee perp market making and a "50-200%" APY question | **No data, cs.AI. Not evidence.** Do not use as a prior |

I found no published fill-level study of retail makers on Lighter, Paradex, Aster or Extended. That gap is itself a
finding: any claim that zero-fee DEX making pays is untested in public.

## 5. Candidates

Common: "data held" names lab files; "cheapest falsification" uses public data only and places no order.

### Candidate 1. HLP deposit (rank 1)
- **Rule and URL.** No performance fee, 4-day lock-up, depositors share all profit and loss
  ([protocol vaults](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/protocol-vaults),
  [depositors](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/for-vault-depositors)).
- **Who pays.** Traders who cross HLP's quotes, accounts HLP liquidates, and a share of fees. HLP loses to toxic or
  manipulated flow (the JELLY episode of March 2025,
  [cryptonews](https://cryptonews.com/exclusives/is-hyperliquid-safe-inside-the-13-5m-jelly-exploit-drama/)).
- **Barrier.** A wallet and USDC on Hyperliquid. The 4-day lock restarts at each deposit.
- **Capacity at 2-10k.** Not binding: HLP held about $145M on 2026-12-03
  ([DefiLlama](https://defillama.com/protocol/hyperliquid-hlp)).
- **Held.** R446 `dexvault_v1`: 52 periods, one snapshot fetched 2026-11-10. 2026: +10.65%/yr (NW t 0.89). Last 365
  days +8.38%, last 90 days +8.69%. `hlpinv_v1` has a journal.
- **Needed.** A daily share-price series, and the post-2026-11 months.
- **Conflict to resolve.** A secondary review read about 3.5% APR on about $178M in October 2026
  ([earnpark](https://earnpark.com/en/posts/hyperliquid-vaults-hlp-review/)). The lab's 8-9% trailing figure and
  that 3.5% may use different windows or APR definitions. Neither is verified.
- **Cheapest falsification.** One public call to Hyperliquid's `vaultDetails` info endpoint
  ([docs](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint.md)) returns the vault's
  account-value and PnL history. Its example address is HLP's. Compute daily share return net of deposits and the
  worst rolling 4-day window since 2025-01.
- **Kill.** Trailing-90-day return below 5%/yr at two consecutive weekly reads, or any rolling 4-day window below
  -3%. These are my thresholds; R446's own frozen gate-1 rule stays the authority.
- **P(real).** 0.30. 2026 t is 0.89 and the three trailing windows differ by a factor of two or more.
- **Terms and regulatory risk.** Low for the deposit itself. Hyperliquid has no authorisation anywhere (lab note).
  The owner gets no investor compensation.

### Candidate 2. LLP deposit with LIT staked and LIT hedged (rank 2)
- **Rule and URL.** LLP is open only to LIT stakers, 1 LIT per 10 USDC deposited. No lock-up beyond a 5-minute
  cooldown. Unstaking LIT has a 3-day lock-up. Staking pays a fixed 6% APR
  ([LIT utility](https://docs.lighter.xyz/about-lighter/lit-utility), [pools](https://docs.lighter.xyz/trading/public-pools)).
- **Who pays.** Liquidated accounts (up to 1% fee to LLP) and traders crossing LLP's quotes
  ([liquidations](https://docs.lighter.xyz/trading/liquidations-and-llp-insurance-fund)). Standard-account takers pay
  no fee, so fee income to LLP is small. That is my inference from the fee page.
- **Barrier.** Buying and staking LIT. At EUR 5k of LLP you need about 500 LIT. Unhedged, LIT price risk dominates.
  A hedge needs a perp short, and Hyperliquid or Lighter perps fall under the CFD concern in section 2.
- **Capacity at 2-10k.** Not binding.
- **Held.** R446: 662 days of LLP, 2026 at +10.80%/yr (NW t 3.27), last 90 days +15.79%. R447 `llpstake_v1`: hedged
  unit +10.04%/yr at 1x (NW t 3.94) over 300 days, 72% of capital in LLP, worst day -0.32%, no liquidation. The
  unhedged stake alone was +22.9%/yr with a daily sd 19 times larger. R484 `llphouse_v1`: LLP's extreme days
  carry no signal on BTC.
- **Needed.** Gate-1 forward from 2026-11-11 (frozen reads on 2027-02-08 and 2027-05-09, per R447). Behaviour
  after the 16 Nov 2026 incident.
- **New since the lab's last read.** On 16 Nov 2026 about $10.4M left Lighter through a leaked trader API key. Lighter
  paused withdrawals and new pool creation, then restored withdrawals and recovered about $5M. It says the contracts
  were unaffected ([Cointelegraph](https://cointelegraph.com/news/lighter-dex-pauses-withdrawals-10m-exploit)). The
  cause was a custom signer that reused nonces. This is venue risk for any bot on Lighter. A single-pool figure for
  LLP's own loss, if any, I did not find.
- **Cheapest falsification.** Extend R447's daily series through December from Lighter's public API and read the
  16-17 Nov window for an LLP share-price gap or a LIT-hedge gap. No new lane is needed.
- **Kill.** R447's frozen rule at gate 1. Extra check of mine: any single-day LLP loss above 2%, or a withdrawal
  freeze longer than 24 hours.
- **P(real).** 0.40. Evidence is stronger than HLP (t 3.9 hedged) but the 2025 return was 129% and the 2026 return is
  10.8%, so decay is visible. LLP yield also sits below the 13-15% a KuCoin post quotes, which is unverified.
- **Terms and regulatory risk.** Terms read on 2026-11-10 do not name France (lab). Unauthorised venue.

### Candidate 3. Zero-fee retail-protected taker routes (rank 3)
This is the taker side of liquidity-provision economics: retail takers collect what makers give up in exchange for
protection.
- **Rule and URL.** Paradex Retail Orders (UI, or API with an interactive JWT) pay 0% and get RPI liquidity and queue
  priority, with a 300 ms bump and 3/s, 30/min, 500/h, 2,000/24h
  ([profiles](https://docs.paradex.trade/trading/trader-profiles), [RPI](https://docs.paradex.trade/trading/rpi)).
  Lighter Standard pays 0/0 on regular orders ([fees](https://docs.lighter.xyz/trading/trading-fees)).
- **Who pays.** Paradex RPI makers, who quote tighter in exchange for the bump and limits; and Pro takers lose
  queue priority to retail. On Lighter, resting makers, because takers are delayed 300 ms.
- **Barrier.** Interactive-token rate limits; Paradex's displayed book is unstable (lab saw SOL, BNB and TRX go from
  2-5 bp to 48-99 bp within ten minutes).
- **Capacity at 2-10k.** The lab measured Paradex's cost at $10k about equal to $1k, so size is not the limit. The
  2,000-orders-a-day cap is.
- **Held.** `research/intake/fee_map_20261116.md`: median all-in at $1k on 41 coins: Lighter 2.92 bp, Paradex 6.24 bp,
  Hyperliquid 5.99 bp. A single snapshot.
- **Needed.** Realised fill price against the displayed interactive book after the 300 ms bump. The lab named this as
  the measurement that matters and has not done it.
- **Cheapest falsification (public data).** Record Paradex's order book, including its `best_bid_interactive` and
  `best_ask_interactive` fields ([FastFills](https://docs.paradex.trade/trading/fastfills)), and its public trades, for
  seven days on 10 coins. Compare each print's price with the interactive BBO 300 ms earlier.
- **Kill.** Median all-in cost at $1k above Hyperliquid's 6 bp on more than half of the 10 coins, or the displayed
  interactive BBO is missing or stale on more than 20% of prints.
- **P(real).** 0.50. It is documented, but the protection that makes quotes tighter also hides them from the public book.
- **Terms risk.** Paradex's France status is not read. Automating an "interactive" token is documented as allowed;
  going over the limits changes the order class and is not a bypass. Do not rotate accounts.

### Candidate 4. Passive entries on the carry legs (rank 4)
- **Rule and URL.** No special rule. Kraken's maker fee (2 bp in R513) or a zero-maker DEX
  ([Lighter](https://docs.lighter.xyz/trading/trading-fees), [Aster](https://docs.asterdexcorp.com/trading/perpetuals/fees-and-specs/fees),
  Aster flagged in section 2).
- **Who pays.** Impatient takers on thin books.
- **Barrier.** Execution code and monitoring. Kraken EEA leverage answer was pending in the lab's notes.
- **Capacity at 2-10k.** Not binding: $1,000 orders on coins under $100k a day.
- **Held.** R513 rows; R543 (+4.91 to +0.30 bp at five minutes); R544 (136 of 259 first-candle fills show no
  through-trade after 00:00); R514 journal (sealed); R545, R546 PREREGs only.
- **Needed.** R545's executions-based read and R546's forward read. Without them, R513's saving may be negative.
- **Cheapest falsification.** R545 as registered. Public Kraken executions, no new data, about one hour.
- **Kill.** R545 returns ARTIFACT (mean at or below 0), or R546 fails at 30 days.
- **P(real).** 0.12. R544 already found the candle-open artefact; the lab's scaled bound is about -7 bp.
- **EUR.** My arithmetic: 5 bp x 2 sides x 12 rotations a year x EUR 10k notional = EUR 120. At that size it is
  small even if it holds.
- **Terms risk.** Low.

### Candidate 5. Make-and-hedge quoting on speed-bump venues (rank 5)
- **Rule and URL.** Lighter Premium: 0.40 bp maker, cancels and post-only not delayed, takers delayed 140 ms
  ([fees](https://docs.lighter.xyz/trading/trading-fees)); volume quota needed
  ([volume quota](https://docs.lighter.xyz/developers/reference/volume-quota)). Paradex retail: 0% maker, queue
  priority, but a 300 ms delay on cancels too, and Pro takers get a 30% discount for hitting retail passive orders
  ([FastFills](https://docs.paradex.trade/trading/fastfills)).
- **Who pays.** Impatient takers. But on Paradex retail the structure points the wrong way for a maker: the discount
  invites fast takers to hit you, and your cancel is slow. That is my reading of the two pages.
- **Barrier.** A recorder, a hedge account, uptime, and a 300 ms or 140 ms cancel path. Lighter's Nov 16 incident
  came from a custom signer, so key handling is part of the cost.
- **Capacity at 2-10k.** Inventory-limited. Paradex allows 2,000 orders a day on retail.
- **Held.** R522 (FAIL), R497 (conditional), R426 (a 225-second Lighter fragment: all 18 priced cases negative before
  funding), Lighter tape recorder.
- **Needed.** Touch-level fills with book data on the venue that would host the quotes. No such public study exists.
- **Cheapest falsification (public data).** Record Lighter and Paradex BBO plus trades for two weeks on 10 coins.
  Compute the signed 1 s, 5 s and 30 s markout of each print from the maker's side, by spread bucket. This is the
  public-tape "realised spread". It is an upper bound for a retail maker, who sits behind the queue.
- **Kill.** Median 5 s markout, as a share of the half-spread, above 100% in the half-spread buckets over 6 bp,
  which is where a hedge on Hyperliquid (6 bp all-in) could be covered.
- **P(real).** 0.04. Albers, R522 and R497 all lean negative; no public evidence on these venues.
- **EUR if real.** My guess at EUR 500, capital- and rate-limit-bound. Low confidence.
- **Terms risk.** Allowed if it carries real inventory risk. Self-hitting your own quotes, or quoting both sides from
  linked accounts to earn volume, is wash trading and would breach Lighter's rules.

### Candidate 6. Fee-share income: builder code, referral, vault leader (rank 6)
- **Rule and URL.** Builder fee up to 0.1% on perps, claimable through the referral claim route
  ([builder codes](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/builder-codes)). Referral gives 10% of
  referred fees ([referrals](https://hyperliquid.gitbook.io/hyperliquid-docs/referrals)). User-vault leaders keep a 10%
  profit share ([depositors](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/for-vault-depositors)).
  Paradex vaults let anyone create one with a $100 owner deposit
  ([Paradex FAQ](https://github.com/tradeparadex/paradex-docs/blob/main/fern/pages/vaults/faqs.mdx?plain=1)).
- **Who pays.** The user (builder fee), the venue (referral), vault depositors (profit share).
- **Barrier.** An audience or a track record. Builder revenue is concentrated: about $90M paid to 1,411 builders,
  $274.9B routed, the top five holding about 65%; Phantom alone $23.6M from 153,128 users
  ([CoinMarketMan, July 2026](https://coinmarketman.com/blog/phantom-earned-23m-on-hyperliquid-heres-who-else-is-cashing-in--en/)).
  That is about 3 bp on routed volume. A builder with no users earns nothing.
- **Capacity.** Set by the audience, not the account.
- **Held.** R450 `hlvaultsel_v1`: following Hyperliquid's best-looking user vaults lost 23.2%/yr (NW t -2.26), with
  three picks down over 90% in one month. So depositors should not be expected to arrive on a new vault.
  `copylead_data` exists.
- **Needed.** The public builder-fill files (`stats-data.hyperliquid.xyz/Mainnet/builder_fills/...`) to see the
  median builder.
- **Cheapest falsification (public data).** Download a sample of the public builder fill files and read the
  distribution of builders by revenue. Kill if the median builder with at least 100 users earns under EUR 500 a year.
- **P(real).** 0.05.
- **Terms and regulatory risk. High.** Running a front-end that routes other people's orders, or managing others'
  money in a vault, may be a regulated service in France. I did not research that. It is the reason this is last.
  Self-referral and self-builder routing are covered in section 2.

## 6. Eliminated before ranking

| Item | Why it is out |
|---|---|
| Hyperliquid maker-rebate tiers | Share of maker volume out of reach by about 4,000x (section 3) |
| Hyperliquid HYPE staking discount | Saves a fraction of a bp at the sizes here |
| Bybit RPI maker | Approved market makers only |
| Bybit `rpiTakerAccess`, Binance RPI, MEXC 0-fee | France excluded by the venues' terms or service status |
| Aster 0-maker | AMF blacklist; no fill-level evidence either |
| Extended resting orders on RFQ markets | The resting order pays the taker fee |
| Bitfinex 0-fee | Real zero fee, but France status unread. Check before the lab's R524 sleeve is read as a retail book |
| edgeX maker | 4 bp maker on the page I read, and conflicting pages |
| Points programmes (Paradex S3 4M XP a week, others) | The lab measured about 1-3 bp of volume at launch value (`research/intake/points_value_20261121.md`). Counted at zero, per the lab's rule. Volume that loses before points does not become a candidate |
| Copying Hyperliquid user vaults | R450 NULL, -23.2%/yr |

## 7. What I did not check

- Hyperliquid's terms, the terms of Paradex, Extended, Bitfinex and Lighter in full, and the AMF blacklist for any
  venue except Aster.
- Any live number for HLP or LLP. The HLP and LLP APRs above are secondary and the lab's earlier windows; I pulled no
  series.
- Binance's RPI page and rules (the pages did not render). Binance's "all eligible users" line is from a search snippet.
- Lighter's LLP operator fee and the current LIT price, so the LIT amount for a EUR 5k LLP deposit is a ratio, not a
  euro figure.
- Whether Lighter's 16 Nov 2026 incident touched LLP's share price.
- Any hours figure is my estimate. P(real) values are my judgement from the evidence above.

Content was rephrased for compliance with licensing restrictions.
