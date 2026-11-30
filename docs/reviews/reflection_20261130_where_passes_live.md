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
| R519 | static design gap, Deribit + HL | thin | rule | **FAIL** ("locked the wrong sign") |
| R525 | 12 design-gap pairs | thin | rule | pass (in sample) |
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
  - Costs on thin venues are 2-3 times the 1x assumption (STRATEGY_BOOK A1).
  - R516 counts as a pass, but its supply had dried up.

## 2. What it says (interpretation of rows that exist)
- **The record splits on depth before it splits on idea.** In deep markets, 1 of 15 decided tests passed (partially),
  whatever the payer. On thin venues with a rule payer, 11 of 17 did.
- **The barrier that protects these rents is smallness, not knowledge.**
  - The design gap's 97% comes from coins under $100k a day on Kraken (STRATEGY_BOOK A1).
  - The weekend fade holds about $5k a trade (approach page, closed-market row).
  - A professional fund cannot deploy there; a €2-10k account can. The owner's size is the edge's condition.
- **Why R532 was a poor pick, beyond its result.**
  - Its approach page said "barrier: none for knowing". The record says a deep-market test passes about 1 time in 15.
  - The cheap-test argument (one run, under an hour) was true but incomplete: each such test also costs a cycle of
    reflection and a slot in the owner's attention.
- **What I was missing:** I scored subjects by mechanism (who must trade) and size (net flow ÷ window). Both are
  necessary. The record adds a third gate: **is the market thin enough that the people who could take this rent
  don't bother?**

## 3. The change (a way of thinking, rule 11)
- **Approach item 3 gains a test:**
  - write the market's depth in the window, and who could take the rent if it were larger;
  - in a deep market, the prior starts at the deep base rate (about 7% here), not the family's;
  - a thin market with a rule payer starts at the thin-rule rate (about 65% in sample, lower after confirmation).
- **Triage of today's sweep uses it:**
  - funding caps on small venues, tokenized stocks and European ETPs are thin-market candidates;
  - cross-venue BTC/ETH option settlement is deep, so its prior starts low.

## 4. What could invalidate this
- **Selection:** I chose which thin ideas to test after earlier thin passes, so later thin tests may be better
  designed, not better markets.
- **In-sample flattery:** thin passes are gate-0/1 reads on seen data. If the December forward reads fail, the 65%
  is an artefact of in-sample testing on noisy thin data.
- **My first count was wrong** (12 of 18 and 1 of 16); I recounted before the critic read it. The arithmetic slip
  flattered the thin group.
- **My tagging:** "thin" vs "deep" is a judgment. R444 (Hyperliquid majors) and R432 (Binance TradFi perps) are
  borderline.
