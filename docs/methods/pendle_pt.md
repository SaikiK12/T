# Dossier: Pendle principal tokens (PT) held to maturity

Started 2026-12-09 (rule 16), for register row GE2 and method M508. Sources read: Pendle's PT page (quoted below,
checked by me on 2026-12-08), the room's reader (`docs/reviews/room_20261208/reader_pendle_pt.md`), the only paper
found (arXiv 2610.34930, read in its data and trading sections), and the lab's M508 probe (`registry/methods.csv:415`).

## 1. The instrument, from Pendle's own page
- "Upon maturity, PT can be redeemed at 1:1 for the accounting asset, which appears in brackets at the end of each PT
  name." And: "PT is redeemable 1:1 for the accounting asset, NOT the **underlying asset." Its value will "match the
  value of accounting asset on maturity when redemption is enabled"
  (https://docs.pendle.finance/pendle-v2/ProtocolMechanics/YieldTokenization/PT, fetched 2026-12-08).
- So a PT is a zero-coupon claim on the SY's accounting asset. The page is silent on what happens when the asset
  loses value or redemption is paused. The reader's inference, not a source: PT has no protection of its own and takes
  the asset's loss. That is the risk the question is about.
- Price and yield: with τ years to maturity, PT price in the accounting asset P = (1 + implied APY)^(−τ). The paper
  writes the same relation (arXiv 2610.34930, §3). The swap fee and the on-chain `lnImpliedRate` were not found on a
  fetched page.

## 2. The question and the mechanism
- **Question.** Does a stablecoin PT bought on the agent's filter (liquidity ≥ $2.5m, implied ≥ 8% a year, ≥ 30
  days left; `scripts/live_paper_trader.py:371`) and held to maturity earn more than the stake's break-even (5.55% a
  year, 1.52 bp a day), net of the issuers that fail?
- **Who pays.** YT buyers pay PT holders a fixed rate for the floating yield and the points. A stablecoin PT at 10-24%
  when T-bills pay about 4% carries a spread: points demand, or the price of the issuer's default risk, or both.
- **Barrier.** None: anyone can buy PT. So the spread should be fair pay for the default risk unless points demand
  pushes it higher. Only the realized outcomes of all markets, failures included, can tell.
- **Fermi, assumed.** At 12% locked and 4% cash, the excess is 8% a year. An issuer that fails once in ten market-years
  with a 50-80% loss costs 5-8% a year. The two are of the same size, which is why the sign is open.

## 3. What the field and the lab know
| Source | What it gives | Limit |
|---|---|---|
| arXiv 2610.34930 (Jia et al., Oct 2026): 340 Ethereum markets, Jan 2024 to Jan 2026 | Data "via an automated pipeline interfacing with the Pendle V2 REST API" (§3); a PT buy-and-hold benchmark, median ROI 2.9% on the 181 markets where its own model wins (App. A.4) | The API's universe (survivors), "zero-slippage execution", and B&H reported only on a subset chosen by another strategy. Not an answer to this question |
| M508 probe, 2026-11-11 (`registry/methods.csv:415`) | Ethereum's factories created 668 markets; 160 are unlisted; 48 of those still have Pendle history; 112 return 404, incl. PT-sdeUSD-11DEC2025 | Counts only, no rates or returns read |
| Recorder from 2026-12-08 (`scripts/record_pendle_pt.py`, branch `claude/pendle-data`) | Every active market daily, with PT and asset USD marks and the full listing | Forward only. On 12-08 `markets/all?isActive=false` gave 772 markets on all chains, against 840 expired in M508's probe of 11-11. The endpoints may differ, so whether the list shrinks is not established; the daily listing will show it |
| Reader's incident list (`reader_pendle_pt.md` §3) | Stream xUSD (2025-11), Elixir deUSD (2025-11), Usual USD0++ (2025-01), Resolv USR (2026-03), Ethena's Binance print (2025-10-10) | Mostly news and summaries; no PT loss figure from a primary source |

## 4. The ladder
1. **Rung a, listed markets only (an upper bound).** Each matured stablecoin market from the API, bought on the filter's
   first day and held to maturity, valued at its accounting asset's USD price at maturity. Survivors only, so a FAIL
   here closes the question, and a PASS does not.
2. **Rung b, every market the factories created.** The same rule on the 668 Ethereum markets (and other chains' factories),
   the unlisted ones rebuilt from on-chain events and state. This is the decisive rung. Its route is the scout's report
   (`docs/reviews/room_20261208/scout_pendle_onchain.md`).
3. **Rung c, forward.** The recorder's markets, bought on the filter and marked daily to maturity, with the exit cost
   read from the pool. It cannot see a tail in months; it checks the marks and the execution.

### Rung b's route, checked 2026-12-09 (scout's report, key claims re-run by me)
- **What I re-ran on the sources.**
  - **The market universe.** Blockscout's keyless `getLogs` on Pendle's five Ethereum factory addresses gives the
    full creation list. The addresses are from `deployments/1-core.json` in pendle-core-v2-public.
    - v1 returns 38 `CreateNewMarket` logs, the first created 2022-11-23. v4 returns 13.
    - The scout counts 38 + 56 + 13 + 335 + 257 = 699 markets. M508 counted 668 on 11-11. The gap of 31 is not
      checked; markets created since 11-11 are one likely cause.
  - **"404" is not "no history".** An unlisted market (`0x01d143a7…`) returns 120 days of history.
    - The 404 body is `{"message":"market is unsafe",…}`: an API safety flag. M508's 112 × 404 are therefore flagged
      markets, not vanished ones.
    - In the scout's sample of 12 unlisted markets, 6 return history and 6 are flagged.
  - **The xUSD market whose history I read** (`0x577aff6d…`) returns history from 2025-07-11 to 2025-09-24.
    - It matured before xUSD fell (1.26 on 11-02, 0.24 on 11-04, from the scout's DefiLlama read).
    - A rule that bought it lost nothing to the failure. The loss sits in the markets that matured after
      November 2025.
- **What stays open.**
  - What "unsafe" marks: likely the failed or exploited markets, which are exactly the survivorship gap. It is
    unproven.
  - The archive RPC: eth.drpc.org answered an old-block `expiry()`. That value is immutable, so a mutable read
    (a pool's reserves at an old block) is the next probe.
  - deUSD has no DefiLlama history. The PT-sdeUSD markets need the sdeUSD series, which exists.
- **The order.**
  1. A census: per market, its factory, PT, expiry and API status (200 or flagged). It needs about 700 calls at
     1 s and reads no return, so it is a frame, not a measurement.
  2. A PREREG for rungs a and b together, with the census as the frozen universe.
  3. On-chain state only for the flagged markets that matured after their asset's failure.

## 5. Not yet known
- The swap fee and price impact for a 2,000 € buy (pool liquidity is in the recorder).
- Which accounting assets have a USD price series that covers their failure (DefiLlama or an on-chain oracle).
- Whether a French retail client can use the front-end (the owner's access; rule 8).
