# Reflection 2026-11-30: where the lab's passes live, and what that says about how I pick subjects

- **Lens:** "Change the scale", from one test to the whole record.
- **Question:** after R532 (a deep-market clock, NULL), is there a pattern in which of my tests pass? The tests here are
  every decided round since R430 that measured a strategy, not infrastructure.
- **Method:** each round tagged by me on two axes, from its registry row and its FINDINGS headline:
  - **depth:** "deep" means BTC/ETH majors, ES/SPX, SPY/TLT/IEF, Deribit BTC/ETH options, CME. "Thin" means alt coins,
    HIP-3 and Lighter stock or commodity perps, new listings, small venues.
  - **payer:** "rule" means a venue rule forces a transfer (a funding formula, a closed-market oracle, leverage demand
    on a new venue). "Pattern/event" means a price pattern or an announcement.
- **The tags are my judgment, not code.** The critic checks each verdict against `registry/rounds.csv` and the FINDINGS.

## 1. Numbers
| Round | What | Depth | Payer | Decided outcome (source: FINDINGS headline or registry verdict) |
|---|---|---|---|---|
| R507 | design-gap carry, Binance + Bitfinex | thin (alts) | rule | pass (in sample) |
| R508 | design-gap carry, Kraken + Hyperliquid | thin ("mostly on Kraken's thin perps") | rule | pass (in sample) |
| R516 | listing-phase carry | thin | rule | pays per trade, "dried up" |
| R519 | static design gap, Deribit + HL | mixed (Deribit leg on liquid coins) | rule | **FAIL** ("locked the wrong sign") |
| R525 | 12 design-gap pairs (R508 and R519's pair are inside it) | mixed (Kraken thin; Deribit and Bitfinex pairs on more liquid coins) | rule | pass (in sample) |
| R462 | weekend fade, trade.xyz stock perps | thin | rule (closed oracle) | PARTIAL |
| R465 | weekend fade, Lighter | thin | rule | PARTIAL |
| R468 | Asian stock perps across the home close | thin | rule | PARTIAL |
| R475-R478 | HIP-3 stock, index and futures-priced perp funding carry (4 rounds) | thin | rule | PARTIAL ×4 |
| R464 | weekend fade on xyz index/commodity/FX perps | thin | rule | NULL |
| R470 | funding carry, xyz vs Lighter, same stock | thin | rule | NULL |
| R481 | Lighter futures-priced perp roll carry | thin | rule | NULL |
| R442, R436 | stock X-Perp carry (OKX Europe), stock perp carry (MEXC) | thin | rule | NULL ×2 |
| R433, R434, R435 | Lighter flow, commodity residuals, stock tug of war | thin | pattern | NULL ×3 |
| R450, R452, R484, R486 | vault selection and vault signals | thin | pattern | NULL ×4 |
| R461, R485 | earnings on stock perps, listing short | thin | event | NULL ×2 |
| R430 | OKX X-Perp carry, BTC/ETH | deep | rule | NULL |
| R432 | weekend reopen of Binance TradFi perps vs CME | deep | rule | NULL |
| R444 | Hyperliquid spot-perp carry | deep (majors) | rule | NULL |
| R409, R410, R416 | crypto VRP (2), S&P GEX filter | deep | pattern/flow | NULL ×3 |
| R431 | Binance USDC-perp lead | deep | pattern | NULL |
| R460, R488 | BTC after USDT mints, USDe supply | deep | event | NULL ×2 |
| R471, R472 | crypto weekend to Monday stocks; balanced-fund rebalancing | deep | flow | NULL ×2 |
| R473 | end-of-month TLT rally | deep | flow | PARTIAL |
| R528, R529, R532 | ES close momentum; index roll front-run; LETF close in BTC | deep | flow | NULL ×3 |

**Counts (from the table):**
| Group | Decided | Passes or partials | Share |
|---|---|---|---|
| thin + rule | 17 | 11 (R507, R508, R516, R525, R462, R465, R468, R475-R478) | 65% |
| thin + pattern/event | 9 | 0 | 0% |
| deep, any payer | 15 | 1 (R473) | 7% |

- **Weakest links:**
  - The thin passes are mostly in sample (gate 0 or 1). Their forward reads are due in December and later.
  - On Kraken + Hyperliquid (card A1), measured costs are 2-3 times the 1x assumption; other thin venues are not
    measured on this page.
  - R516 counts as a pass, but its supply had dried up.

## 2. What it says, after the room's critic (`room_20261130/critic_where_passes.md`; checked by me)
- **Row fixes:**
  - R462 is "PASS gate 0" (recorded PARTIAL);
  - R516 is "PASS gate 0, supply dried up";
  - R485 is INSUFFICIENT (4 events against a floor of 20) and leaves the denominator;
  - R519 and R525 are "mixed" depth: Deribit's leg is on liquid coins, and R525 says the Deribit pairs earn "+6-7%/yr".
- **Rounds I omitted:** R437, R438, R439 and R483 (carry audits and hurdle, all pass), R531 (FAIL) and R466
  (inconclusive). With them, thin + rule is about 15 of 22 (68%). No share moves by more than 5 points. The omissions
  favoured my story.
- **The depth split is not in the table.** Thin + pattern/event passes 0 of 8, and deep passes 1 of 15: the same rate
  (the critic's one-sided Fisher p = 1.0). The split the table shows is the payer:
  - rule payers in thin markets pass 11 of 17 (65%);
  - everything else passes 1 of 23.
  - Deep + rule is only three rounds (R430, R432, R444), too few to say anything about depth.
- **This is L031 again** ("payer families pass 43-64% of decided tests, pattern families 0-23%"). I re-derived a known
  result and dressed it as a new one (smallness). "Have you seen it before?" applied to my own lessons would have
  caught it.
- **"Smallness is the barrier" is not supported.** Two explanations fit the record equally well:
  - a smallness barrier;
  - discovery and testing on the same noisy thin data. The design gap came from R275's best-of-560 pick on these
    venues, and R525's twelve pairs move with three floorless venues.
  - Against the second: R475-R478 were frozen before their fetch and passed, though on one window.
  - The December-May forward reads are what separates them.

## 3. The change (a way of thinking, rule 11)
- **No new prior and no new test in the approach.** The payer rule (L031) already orders the triage. The depth idea
  waits for the forward reads, and for a pre-registered deep rule-payer test with its power written first.
- **What I change in how I think:** before writing a "new" pattern about my own record, search `docs/LESSONS.md` for
  it, as I search the registry before a test. My own lessons are part of "what the lab already knows".
- **Triage of today's sweep:** rule payers first (funding caps, tokenized stocks' redemption gates, settlement-rule
  gaps), patterns last. Depth is noted, not weighted.

## 4. What could invalidate this
- **The tags are mine.** The critic regrouped by family: 4 of 5 thin rule families have a pass. Families were chosen
  after their first results, so the family rate is no more independent than the round rate.
- **In-sample flattery:** most thin passes are gate-0/1 reads on seen data. The December reads decide.

## Second correction, 2026-11-30 night (self-review 5; `room_20261130/audit_critics_since_1126.md`)
- Three of the critic's accepted points had reached the prose but not the table: R519 and R525 are now tagged
  "mixed", R508 and R519 are marked as parts of R525, and the cost line names Kraken + Hyperliquid.
- With R519 and R525 out of the thin + rule cell, it holds 10 passes of 15 decided rounds instead of 11 of 17. The
  conclusion (the split is the payer rule on thin venues) does not change.
