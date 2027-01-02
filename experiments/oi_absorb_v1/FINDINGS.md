# FINDINGS: oi_absorb_v1 (R1455). Frozen, unread

**Verdict: unread.** No statistic was computed.

- **Registry row:** R1455 (trials: 0, ABANDONED)
- **Reproduce:** PREREG sha 7c7c6b88…; the fetch of Binance EOH and aggTrades was stopped before any read.

## What happened
The page froze a Binance 2023 translation of reel 36. Before the read, the OI source was corrected: Deribit is the chain that matches the reel, and the lab's Deribit recorder is the history that exists. R1456 is the Deribit page. R1455 stays frozen and unread.
Registry: R1455 is ABANDONED, withdrawn before any read; superseded by R1456. F1263 and F1264 void F1247 and F1248.

## What this does not show
Nothing about the reel rule. Binance EOH 2023 was not scored.
