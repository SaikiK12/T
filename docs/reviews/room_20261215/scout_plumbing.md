# Scout: plumbing (breadth sweep 2026-12-15), Haiku report as returned

Kept verbatim below the line. What I verified myself is in "Verified" at the end.

---

PLUMBING scout report, 2026-12-15.

## Step 1: what the lab already holds (seen_rounds.py --pages, then grep of the top hits)
- Deribit 08:00 UTC expiry TWAP and charm into expiry: M303 (registry/methods.csv:275), R289 NULL (registry/rounds.csv:107), R296 NULL, 5 trials (docs/DIRECTION.md:457-462). Covered.
- Unlock short: M057 (methods.csv:58), R265 (rounds.csv:83), R179/R181 (docs/OLD_SESSION_EDGES.md:42), R266 forward. Covered. Unlock history is forward only (data/recorders/unlocks, 13 snapshots, 2026-10-20 to 2026-11-06; docs/reviews/room_20261125d/scout_supply.md:28).
- Delisting notice short: R267 NULL at +1h (rounds.csv:85). Binance only. Hyperliquid delisting is not in any registry row.
- Index rebalances: M222 skipped (methods.csv:223); M494 "Crypto index reconstitution as forced flow", BLOCKED, data not held (methods.csv:401); R472 balanced-fund rebalance NULL (rounds.csv:259); R529 commodity index roll (rounds.csv:309).
- ETF creation at the 4pm NY fix: M304 queued, not run (docs/reviews/room_20261203/scout_crypto_plumbing.md:20).
- LST withdrawal queue: MA-S1 open, never registered (docs/reviews/open_questions.md:40; room_20261201/scout_lst_queue.md:4-5). No queue series held; no free API found (scout_lst_queue.md:27-30).
- Upbit/Bithumb delisting clock: K1 open (open_questions.md:45).
- Binance quarterly and OKX expiry settlement windows: room_20261209/reader_okx_hodler.md (OKX 30-min vs 1-h conflict unresolved).

## Card 1. Lido stETH withdrawal queue and LST discount (MA-S1, the open lane)
- Mechanism: a holder who wants ETH now sells stETH at a discount; an arbitrageur who redeems earns the discount less the queue's time value. Rule-set price: ETH at par on finalization.
- Primary: https://docs.lido.fi/contracts/withdrawal-queue-erc721.md "A FIFO queue for withdrawal requests and an NFT implementation representing the position in the queue." (read via a fetch summary).
- Size: assumed (2025 queue peak 235,728 stETH, secondary); discount 0.3-0.6% in 2025 (secondary, assumed).
- Data: no queue endpoint found; Curve pool price free on chain; queue needs an on-chain read of the withdrawal queue contract.
- Cheapest observation: daily Curve stETH/ETH ratio against unfinalized ETH, 90 days. Kill: discount under about 25 bp at every queue length.
- Lab: open row only (open_questions.md:40). Not new.

## Card 2. Hyperliquid validator delisting: forced settlement at a 1-hour TWAP
- Primary: https://hyperliquid.gitbook.io/hyperliquid-docs/trading/delisting: "the perps will settle to the 1 hour time weighted spot oracle price"; "all positions are settled"; "no new orders will be accepted after settlement." The page does not cover HIP-3 deployer markets.
- Counter-evidence (assumed): March 2025 JELLY delisting settled at $0.0095 against differing oracle prices (news snippets).
- Size: not given; assumed small.
- Cheapest observation: for each past delisting, the settle price against the 1h TWAP of the spot oracle before the vote. Kill: settlement equals the TWAP within noise in all cases.
- Lab: no row on Hyperliquid delisting; closest R267 (Binance).

## Card 3. CF Benchmarks XLM removal (extraordinary rebalance, 2026-10-14)
- Primary: https://www.cfbenchmarks.com/blog/cf-digital-asset-index-family-multi-asset-series-extraordinary-rebalance-announcement. Announced Oct 07, 2026; effective "October 14th, 2026, at 4:00 p.m. London time"; "XLM will be removed from the affected indices, with its weight redistributed among the remaining constituents."
- Size: unknown; needs the CF weight file (not held).
- Cheapest observation: XLM's returns from 10-07 to 10-14 16:00 London against the market. Kill: abnormal return within noise. M494 BLOCKED for data; one event.

## Card 4. Deribit/CME monthly settlement: no new candidate (M303, R289, R296 NULL).

Not searched: CME settlement history, ETF flow data, other chains' staking queues, unlock calendars beyond what the lab holds.

Weakest link (scout's own): Lido mechanics read from a summary; CF methodology section 4.2 not read.

---

## Verified (by me)
- Pending: triage after the other three scouts return.
