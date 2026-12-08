# Reader report: Binance fees and collateral pricing for WBETH and BNSOL (2026-12-08)

Primary sources only (binance.com pages and developers.binance.com). Every page was fetched on 2026-12-08. Quotes are from the fetch tool's extraction of the page, so exact punctuation is not guaranteed; the wording is checked against the page, not against a copy.

## 0. What the lab already has (seen_rounds, read before searching)

- `seen_rounds.py --pages "WBETH"`: `lst_discount_count_20261208.md`, `critic_lst_ge1.md`, `lst_queue_check_20261201.md` (stETH and wBETH left open, data.binance.vision named as route), and others.
- `seen_rounds.py --pages "BNSOL"`: the same GE1 pair of pages, plus `lst_queue_check_20261201.md`.
- `seen_rounds.py --pages "redemption-based"`: `lst_discount_count_20261208.md` (2 hits) and `critic_lst_ge1.md` (3 hits). The phrase is not in any other lab page.
- `registry/methods.csv:74` (M073): BLOCKED. Cites Galaxy's post-mortem via `SRC1103-022`: "Binance's redemption-based pricing was not in place in time". Its data is "spot minute history not held".
- `lst_discount_count_20261208.md` (GE1 pilot): taker-fill overlay on WBETH/ETH and BNSOL/SOL, with the fee assumed at 0.10% a side (15-20 bp round trip) and the regular maker route at an assumed 15 bp. Its "What could invalidate" section says: "The fee is assumed. It decides the sign, so it is the first thing to check." It also says: "whether Binance prices WBETH and BNSOL collateral on redemption now is not checked here." These are the two questions this report answers.

What the lab establishes: the GE1 sign depends on the fee, and the collateral price basis was left open. It did not check the primary pages for either.

## 1. Spot fee on WBETH/ETH and BNSOL/SOL

**Answer.** The regular-user spot rate is 0.100% maker and 0.100% taker (VIP 0, 30-day volume under 1,000,000 USD, 0 BNB held). With BNB paying the fee, the page shows 0.075% maker and 0.075% taker ("BNB 25% off"). The fee page does not name WBETH or BNSOL. The only zero-fee promotion for WBETH/ETH I found is the 2023 maker-fee promotion, which has ended. I found no current zero-fee or reduced-fee promotion for WBETH/ETH or BNSOL/SOL.

**Supporting quotes.**
- https://www.binance.com/en/fee/trading (fetched 2026-12-08): "Maker / Taker rate of 0.100% / 0.100% for the Regular User tier (under 1,000,000 USD 30-day volume and 0 BNB)". "BNB 25% off" with "0.07500% / 0.07500%". The page gives no dated sentence about these fees.
- https://www.binance.com/en/support/announcement/binance-launches-wbeth-zero-maker-fee-promotion-2023-11-23-cf402751533e4a939be54dd37394d519 (fetched 2026-12-08): "2023-11-23 03:00 (UTC) until 2023-12-22 03:00 (UTC)." Pairs: WBETH/ETH and WBETH/USDT. "All users will enjoy zero maker fees on the WBETH/ETH and WBETH/USDT spot trading pairs." It waives maker fees only, applies to all users, and has expired.
- BNSOL/SOL: no spot zero-fee promotion was found. The 2024-10-10 listing announcement (https://www.binance.com/en/support/announcement/detail/f6d2a85234594827b9e078bfed5e72c3, fetched 2026-12-08) gives "zero fees" only for Convert: "Users will be able to start trading BNSOL against BTC, USDT, and any other tokens on Binance Convert at zero fees." That is not order-book spot.
- Per-symbol commission endpoint, quoted but not called: https://developers.binance.com/docs/binance-spot-api-docs/rest-api/account-endpoints (fetched 2026-12-08). "GET /api/v3/account/commission (Query Commission Rates, USER_DATA)", described as "Get current account commission rates." Parameter `symbol` is required. The response has `standardCommission`, `specialCommission`, `taxCommission` (each with `maker`, `taker`, `buyer`, `seller`), and `discount` (with `enabledForAccount`, `enabledForSymbol`, `discountAsset`, `discount`). Its `discount` is "Multiplier applied to the standard commission when paying commission in BNB." This endpoint gives the symbol's actual rate for the account. It needs an API key, which I did not use.

**Confidence.** High for the regular 0.10% and the BNB 0.075%. Medium that no current promotion covers these pairs, because the promotion list is not searchable from a static page. The 2023 promotion is high confidence.

**Note.** The page's date is not shown. "Binance© 2026" is the only year in its footer.

## 2. Collateral pricing for WBETH and BNSOL

**Answer.** Since 2025-10-11 14:00 UTC, Binance Margin prices WBETH/ETH and BNSOL/SOL from the staking conversion ratio, not from spot. The change is confirmed on the Binance primary page. It is for Margin only. I found no primary page for Futures multi-asset mode, Loans, or Portfolio Margin using a redemption rate for these two tokens. I also found no 2026 collateral notice for WBETH or BNSOL.

**The change after 2025-10-10.** The announcement is "Binance Margin Will Update the Price Index Components of BNSOL and WBETH (2025-10-11)".
- Fetched 2026-12-08 from https://www.binance.com/en/support/announcement/detail/d6deec042d784b6ba5d8710a8c69d79d.
- Published: "Published on 2025-10-06 09:30." Updated: "Updated on 2025-10-11 16:10."
- Effective: "Effective from 2025-10-11 14:00 (UTC) onwards".
- "Binance Margin will update the price source of WBETH/ETH and BNSOL/SOL from Binance spot price to conversion ratio".
- "The price source BNSOLSOL will be based on the official SOL redemption conversion ratio."
- "The price source WBETHETH will be based on the official ETH redemption conversion ratio."
- Weights, before to after: BNSOL: "Binance: BNSOLUSDT" 30% to 0%; "Binance_cross: BNSOLSOL*SOLUSDT" 70% to 100%. WBETH: "Binance: WBETHUSDT" 20% to 0%; "Binance_cross: WBETHETH*ETHUSDT" 80% to 100%.
- Products: Margin only. The page does not mention Futures, Loans, or Portfolio Margin.
- Liquidation: the page does not say whether the index affects liquidation or collateral valuation.

This is consistent with M073's quote of Galaxy's "redemption-based pricing was not in place in time". The change took effect about 14 hours after the 2025-10-10 event, on the page's own timestamps. I did not fetch the Galaxy post-mortem myself, so that quote is still M073's.

**Other items, not confirmed.**
- A TechFlow report, cited only through search, says a later follow-up "added redemption prices into the price index weighting for BNSOL, WBETH, and USDE" and that Binance would reimburse some users. I did not find that on a Binance page.
- Odaily reports a Portfolio Margin collateral update on 2026-07-10 for SOL, BNSOL, WBTC and VANRY. I did not find it. The only Portfolio Margin collateral notice I fetched (https://www.binance.com/en/support/articles/568fe6d4bcaf4fcea744075e230644bf, fetched 2026-12-08, published 2025-07-07) covers VIRTUAL, ONDO, SAHARA, KAITO, SYRUP, KAIA, THETA, DYDX, DUSK, AI, BAKE and ACE. It does not mention WBETH, BNSOL, ETH or SOL. The claim stays unverified.
- The Portfolio Margin supported-collateral FAQ (https://www.binance.com/en/support/faq/binance-portfolio-margin-program-supported-collateral-and-rates-146ac090710a49f99c4732b00f8c09df, fetched 2026-12-08, "Updated on 2026-01-04 05:00") does not mention WBETH, BNSOL, "conversion", "redemption", "price index" or "market price". Its text is silent on how these tokens are valued.
- The Binance Futures multi-asset FAQ and trading-rule pages (https://www.binance.com/en/futures/trading-rules/perpetual/multi-asset-info) carry an exchange-rate table, but the cached extraction is empty. I could not read which assets it prices or how.
- BNSOL is listed as usable collateral: "Use as collateral in Portfolio Margin for margin / futures trading" (https://www.binance.com/en/solana-staking). This shows it is accepted, not how it is priced.
- Nov 2025 APR notice and Dec 4 2025 collateral-ratio update: they appear in search titles only (https://www.binance.com/en/support/announcement/812a04fb68614da89d8243ba873a59a8). I did not fetch them, so no quote.

**Confidence.** High that Margin switched to a conversion-ratio price index from 2025-10-11 14:00 UTC. Low on Futures, Loans and Portfolio Margin, because none of their primary pages was readable.

## 3. Mint and redeem rules

**WBETH** (https://www.binance.com/en/support/faq/e252366155174ba6887f6b32e3798273, fetched 2026-12-08; the page is dated 2023):
- Fees: "Stake ETH or wrap BETH to WBETH on Binance ETH Staking with zero fees." Redemption: "WBETH is safe because you can redeem it back to ETH anytime with zero fees on the ETH Staking page."
- Ratio update: "The BETH/WBETH conversion rate is dynamic, and will be updated daily at 00:00 (UTC)". The page's update is at 00:00 UTC. Pause: "each day from 23:45 (UTC) till 00:15 (UTC) on the next day." The Stake, Wrap and Redeem functions are paused in that window.
- Waiting period: "The redeemed ETH will be returned to your Spot Wallet after the waiting period." The length is not stated.
- Daily quota: https://www.binance.com/en/eth2 (fetched 2026-12-08) says only "there are limitations on the daily available quota of BETH that can be stake and redeem", with no amount and no reset time. The WBETH-specific figure in search snippets ("a personal quota that is reset at 00:00") is not on the page I fetched, so I did not count it.
- Minimum: the page gives "0.0001 ETH" to earn rewards, from a search snippet, not from a fetch. No minimum for mint or redeem was found.

**BNSOL** (https://www.binance.com/en/solana-staking, fetched 2026-12-08):
- Mint: "Stake SOL and get BNSOL as the tokenized representation on your staked SOL".
- Redeem: "Redeem BNSOL for SOL". "Both your SOL and earned rewards can be reclaimed based on the applicable conversion ratio at redemption."
- Fee: "A -- commission fee on the validator APR is charged to ensure product sustainability and reflected in the staking rewards." The amount is blank on the page.
- Conversion update: "Every Epoch on Solana network (approximately 2-3 days)" and "The ratio is updated daily to reflect the rewards earned from the staked SOL." The page gives both frequencies without reconciling them. Pause: "staking/redemption feature is paused in the period when the BNSOL:SOL conversion rate is being updated (approximately 10 minutes)."
- Daily limit and minimum: none stated. The page says only that Binance offers "lower minimum requirements" than ordinary staking.
- Waiting: "you will not receive any rewards until the first Solana epoch following your subscription".

**Confidence.** High on the WBETH zero-fee and 00:00 UTC update. Medium on the BNSOL pause and the epoch wording, which conflict. Low on both daily quotas and waiting periods (not on the pages I could read).

## What this does to the GE1 overlay

- Fees: Binance's regular spot rate (0.10% a side, 0.075% with BNB) is the number the GE1 cost assumption should use. The 15 bp round trip in the pilot is the BNB case, and 20 bp is the regular case, so both are the right range. The per-symbol endpoint (`/api/v3/account/commission`) would give this account's real rate once someone with a key calls it.
- Collateral: the Margin price index moved to a conversion ratio on 2025-10-11, so on Binance Margin the WBETH/BNSOL discount no longer sets collateral value. Whether Futures or Loans do the same is open. The forced-selling mechanism behind the 2025-10-10 event is weaker on Margin after that date, but the tail is not removed until Futures, Loans and Portfolio Margin are checked.

## URLs tried

- https://www.binance.com/en/fee/trading (fetched)
- https://www.binance.com/en/support/announcement/detail/d6deec042d784b6ba5d8710a8c69d79d (fetched twice)
- https://www.binance.com/en/support/announcement/detail/f6d2a85234594827b9e078bfed5e72c3 (fetched)
- https://www.binance.com/en/support/announcement/binance-launches-wbeth-zero-maker-fee-promotion-2023-11-23-cf402751533e4a939be54dd37394d519 (fetched)
- https://www.binance.com/en/support/articles/568fe6d4bcaf4fcea744075e230644bf (fetched)
- https://www.binance.com/en/support/faq/e252366155174ba6887f6b32e3798273 (fetched)
- https://www.binance.com/en/eth2 (fetched)
- https://www.binance.com/en/solana-staking (fetched)
- https://www.binance.com/en/support/faq/binance-portfolio-margin-program-supported-collateral-and-rates-146ac090710a49f99c4732b00f8c09df (fetched)
- https://developers.binance.com/docs/binance-spot-api-docs/rest-api/account-endpoints (fetched; no authenticated call)
- Search only, not fetched: the Futures multi-asset FAQ and trading-rule pages, the Nov 2025 APR and Dec 2025 collateral notices, the Galaxy post-mortem, the TechFlow and Odaily reports, and the 2026-07 claim.

## Table

| Question | Answer | Confidence | Source |
|---|---|---|---|
| Q1. Regular spot maker/taker, BNB discount | 0.100% / 0.100%; BNB 25% off gives 0.075% / 0.075% | high | https://www.binance.com/en/fee/trading (2026-12-08) |
| Q1. Promotion covering WBETH/ETH or BNSOL/SOL | 2023-11-23 03:00 to 2023-12-22 03:00 UTC zero maker fee on WBETH/ETH and WBETH/USDT (ended). None found for BNSOL/SOL | high (ended); medium (no current one) | binance.com/en/support/announcement/binance-launches-wbeth-zero-maker-fee-promotion-2023-11-23-... (2026-12-08) |
| Q1. Per-symbol commission endpoint | GET /api/v3/account/commission (USER_DATA); quoted, not called | high | developers.binance.com account-endpoints (2026-12-08) |
| Q2. WBETH/BNSOL collateral price basis | Margin: conversion ratio since 2025-10-11 14:00 UTC (spot weight 20%/30% to 0%) | high (Margin); low (Futures/Loans/PM) | binance.com/en/support/announcement/detail/d6deec042d784b6ba5d8710a8c69d79d (2026-12-08) |
| Q2. Post-10/10 change beyond Margin | Not found on a Binance page; TechFlow and Odaily claims unverified | low | search only |
| Q3. WBETH mint/redeem fees | Zero fees to stake, wrap and redeem | high (page dated 2023) | binance.com/en/support/faq/e252366155174ba6887f6b32e3798273 (2026-12-08) |
| Q3. WBETH conversion update and pause | Daily 00:00 UTC; Stake/Wrap/Redeem paused 23:45-00:15 UTC | high | same FAQ; binance.com/en/eth2 (2026-12-08) |
| Q3. WBETH daily quota, waiting period, minimum | Quota exists but amount and reset not on page; waiting period not stated | low | binance.com/en/eth2 (2026-12-08) |
| Q3. BNSOL mint/redeem fees and limits | Redeem at conversion ratio; commission blank; no daily limit or minimum stated; pause about 10 min at each update | medium | binance.com/en/solana-staking (2026-12-08) |
