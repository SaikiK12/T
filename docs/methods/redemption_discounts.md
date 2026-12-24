# Redeemable tokens sold under their redemption value: buying what others must sell, then waiting (dossier, opened 2026-12-24)

Written by Kiro's orchestrator while unit REDEEMDATA builds the data. The owner asked to build on research that
already exists ("tu peux aussi te baser sur des recherches déjà faites"). This page gathers that research, the lab's
own tests, the ladder, and the first-principles card of `docs/reviews/back_to_basics_20261224.md` section 5.

## 1. The mechanism
- A liquid staking or restaking token (LST, LRT) can be redeemed for a known amount of ETH after a wait W. The
  protocol publishes its own rate (wstETH `stEthPerToken`, weETH `getRate`, and so on). On a DEX it trades at a price
  q. Its discount is d = 1 - q / rate.
- A holder who wants ETH now, rather than after the queue, sells at a discount. In equilibrium:

  d ≈ (r + y_lost) x W + E[haircut] + a risk premium + an immediacy premium - the value of holding the token
  (points, collateral use).

  Here r is the ETH opportunity cost and y_lost is the staking yield lost during the wait. Lido freezes a request's
  amount when it is made.
- **Who pays:** the seller in a hurry. Examples are leveraged loopers being liquidated, farmers leaving at a season's
  end, holders exiting after an incident, and funds meeting withdrawals.
- **Why they keep paying:** the queue is set by protocol rules (Ethereum's churn limit, EigenLayer's escrow, each
  LRT's own queue), and the need for cash now recurs.
- **Who competes for the discount:**
  - natural holders, stakers who would hold the token anyway;
  - arbitrage and MEV bots, which take the instantaneous part;
  - DeFi funds, where capacity is large.
- **TradFi forms of the same trade:**
  - merger arbitrage: the spread to a known offer, lost if the deal fails;
  - closed-end funds, which trade at a discount when shares cannot be redeemed;
  - ETF creation and redemption;
  - the other session's convergence lanes: twin share classes (R581-R586), Warsaw new shares that convert one for
    one (R587), token-sale refund rights (R588), and fund discounts (`fund_discounts.md`).

## 2. What published research shows (read 2026-12-24; abstracts and introductions unless stated)
| Source | Finding | What it means here |
|---|---|---|
| Scharnowski and Jahanshahloo (2025), "The economics of liquid staking derivatives: basis determinants and price discovery", *J. Futures Markets* 45:91-117 ([repec](https://ideas.repec.org/a/wly/jfutmk/v45y2025i2p91-117.html)) | The liquid staking basis varies a lot over time. Staking rewards, concentration risk, limits to arbitrage and behavioural factors drive it | The discount is not a constant. Model it as time-varying, and look for its drivers |
| Gogol, Velner, Kraner and Tessone, "SoK: Liquid Staking Tokens (LSTs) and Emerging Trends in Restaking" ([arXiv 2404.00644](https://arxiv.org/abs/2404.00644)) | LST prices track staking rewards. Temporary de-pegs come in extreme market events (FTX, Terra). Not every gap between DEX price and protocol price can be arbitraged: each protocol's design matters | Model each token's redemption path, its pauses and its minimums. A gap that cannot be redeemed is not a discount |
| Lido, "A look at stETH liquidity" ([blog, 2023](https://blog.lido.fi/concerning-steth-liquidity/)) | Withdrawals allow a time-based arbitrage: buy stETH under 1:1 and withdraw. The larger the discount, the larger the demand | On a deep LST, the discount is capped near the cost of waiting. The lab measured 0.12 bp per day of waiting (R885) |
| Mitchell and Pulvino (2001), "Characteristics of risk and return in risk arbitrage", *J. Finance* ([SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=268144)) | 4,750 deals, 1963-1998: about 4%/yr excess return after costs. Returns behave like selling index puts: uncorrelated in calm markets, falling with severe declines | Expect many small gains and rare large losses, the losses coming when a redemption fails |
| Mitchell, Pedersen and Pulvino (2007), "Slow moving capital", *AER P&P* | After specialised arbitrageurs lose capital, prices fall relative to fundamentals, and the rebound takes months | Dislocations last long enough for a slow, patient buyer. That is our side |
| Nagel (2012), "Evaporating liquidity", *Rev. Financial Studies* 25(7) ([repec](https://ideas.repec.org/a/oup/rfinst/v25y2012i7p2005-2039.html)) | The expected return to liquidity provision varies strongly over time and rises in turmoil (high VIX) | Deploy in stress, and stay in cash the rest of the time |
| Pontiff (1996), "Costly arbitrage: evidence from closed-end funds", *Quarterly J. Economics* (not re-read) | Discounts persist where arbitrage is costly: holding costs, idiosyncratic risk | Costs and risk set the floor of the discount |
| "Optimal decisions for liquid staking" ([arXiv 2507.14810](https://arxiv.org/html/2507.14810), 2025) | A model of optimal allocation between the protocol, an AMM and direct holding, and of the optimal exit time | Sell back or redeem: a choice the rule must make ex ante |
| "Liquid staking tokens in automated market makers" ([arXiv 2403.10226](https://arxiv.org/abs/2403.10226)) | Pool fees often cover impermanent loss, but fully staking pays more in many pools | Providing liquidity in the pool is a different trade, not this one |

Taken together:
1. Normal-time discounts on deep tokens are competed down to the cost of waiting.
2. Any excess return should come in stress episodes on thinner tokens, where arbitrage capital is short.
3. The payoff is short-put-like.
4. The decisive quantities are:
   - the executable discount at a given size;
   - the redemption path, including its pauses;
   - the base rate of permanent haircuts.

## 3. Episodes (static facts; the data unit measures them on executable quotes)
- **stETH, June 2022.** Celsius and Three Arrows sold under forced selling, before withdrawals existed. Withdrawals
  opened with Shapella in April 2023. The discount was widely reported at several percent; REDEEMDATA measures it on
  the Curve pools from 2022-05-01.
- **ezETH, 2024-04-24.** Renzo's tokenomics post came at the end of an airdrop season, and withdrawals did not exist
  yet. ezETH traded down to about $688 on Uniswap intraday, against about $3,000 before. DeFi liquidations passed $60M
  ([Protos](https://protos.com/depeg-of-3b-restaking-token-ezeth-causes-over-60m-in-defi-liquidations/)). On coingecko
  ratios, R889 shows 56 bp before, 307 bp on average over days 0-14, and 549 bp at the maximum. One trader's reported
  profit of about $400,000 ([Cointelegraph](https://cointelegraph.com/news/renzo-ezeth-depegs-688-airdrop)) is a
  survivor's anecdote, not a base rate.
- **rsETH, 2026-04-18.** A forged LayerZero message minted 116,500 rsETH with no backing, about 18% of the supply and
  $292M ([Nexus Mutual incident report](https://nexusmutual.io/blog/kelpdao-layerzero-incident-report);
  [sqd.dev](https://sqd.dev/learn/kelpdao-rseth-exploit/)).
  - Aave faced up to about $230M of bad debt, and about $6.2B left Aave within 24 hours.
  - Backing was restored to 100.01% on 2026-05-25, according to a secondary source to be checked against Kelp's own
    posts.
  - In the same weeks, stETH's executable Curve discount widened too (R886's 2026-04/05 episode: 32.6 bp captured).
- **Post-cut facts seen by the orchestrator on 2026-12-24, in news results.** These must not be used to choose any
  rule:
  - early December 2026: stETH's discount widened to about 0.4%, on volume about six times normal;
  - 2026-12-22: Lido's exit queue was about 1.38M ETH;
  - 2026-12-23: the radar's dry run printed stETH d/W 0.31-0.33 and weETH 1.25.

  Any forward lane that includes stETH or weETH must disclose this. The cleanest design keeps them as labels only.

## 4. Lab tests
| Test | Result |
|---|---|
| R553 `lst_discount_v1` (Binance WBETH/ETH and BNSOL/SOL, resting bid under a causal envelope, 7.5 bp a side) | PASS in sample, weak. Under partial fills only BNSOL/SOL holds, at +0.47 bp/day. R555 reads it forward: interim 2027-06-13, final 2027-12-13. Binance's French registration ended on 2026-07-02, so it is not the owner's venue |
| R885-R889 `x_waitprice_v1` | NULL. stETH: 0.12 bp per day of waiting, on executable Curve quotes. The patient-counterparty book is under the Livret A at 2x after tax; its gross is mostly perp funding (lesson L2). The LRT residuals rest on coingecko ratios (lesson L1) |
| R884 `x_yieldtri_v1` | Hedged staking ETH/SOL CONFIRMED at gate 0: 2.89 bp/day at 2x, 1.14 over 2025-26 |
| M1218, the radar's redeemable alarm | Live executable quotes. ezETH and rsETH return NO_MARKET because their Balancer V2 pools are empty |
| Untested | M1220 (LRT exit discount with the EigenLayer delay), K37 (depth, not time), K29 (a discount-aware LST leg), K36 (Kraken LST pairs: spot fees probably too high), K39 (Hyperliquid spot LSTs: spot maker fee 4 bp) |

## 5. The ladder
| Rung | What | Status |
|---|---|---|
| a | Aggregator ratios (coingecko) | done (R885); failed as a bp-level measure (L1) |
| b | Executable quotes at one block, stETH only (Curve, daily, 1 ETH) | done (R885, post hoc) |
| c | Executable quotes across 12 LSTs and LRTs at 1, 10 and 100 ETH, best of the top pools, daily, with protocol rates, redemption paths and incidents | **running: REDEEMDATA (2026-12-24)** |
| d | A patient buy-and-redeem book: entry when the executable discount exceeds a threshold set from first principles (hurdle x wait + costs + failure allowance from the base rate), exit by redemption, pauses and haircuts applied. ETH-denominated, and hedged with the funding shown apart | next, frozen before any discount statistic |
| e | Stress-conditional deployment and capacity per event (the depth curve at 1/10/100 ETH, K37) | with d, as labels |
| f | A forward read on daily executable quotes after the cut, fetched at the read through the archive RPCs | to freeze with d |
| g | Live execution at small size | only after f, and only with the owner's checks |

## 6. The card
1. **Source:** immediacy (source 2) and risk transfer (source 1). The payer is the seller in a hurry, and the buyer
   carries the token's redemption and credit risk.
2. **Why large players leave it:**
   - capacity per event is small, the depth of a few pools;
   - capital is locked for one to four weeks;
   - mandates exclude LRT credit risk;
   - bots take only the instantaneous part.

   A self-funded, patient buyer can wait. That is the owner's advantage (`back_to_basics_20261224.md` section 2).
3. **What kills it, and what warns first:**
   - deeper pools or instant redemption: watch executable depth;
   - a permanent haircut: watch incident posts and the protocol rate;
   - a protocol pause: watch the redemption-path table;
   - a crowd of patient buyers: watch the discount's half-life after shocks.
4. **Capacity:** measured by the depth curve (1, 10, 100 ETH) on the event days. A 2k-50k EUR stake is 1 to 20 ETH.
5. **Worst case:** a permanent haircut on the token held. A cap per token and a failure allowance in the threshold
   bound it. The base rate comes from the incident table. On the record so far, rsETH's 2026 exploit was made whole
   and ezETH's 2024 crash had no haircut. That is a short record, not proof of safety.

## 7. What is retained
- Deep LSTs: the discount is about the cost of waiting. Expect no premium there (R885, Lido).
- If anything pays, it pays in rare stress episodes on thinner tokens, with put-like risk. Size it like merger
  arbitrage, not like a carry.
- Only executable quotes at one block count. Aggregator ratios do not (L1).
- Funding earned on a hedge is a separate carry. Report it apart from the discount captured (L2).
