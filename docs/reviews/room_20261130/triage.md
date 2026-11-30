# Triage of the 2026-11-30 breadth sweep (four families)

- **Families:** funding caps and intervals across venues, tokenized stocks, EU crypto ETPs, and option and futures
  settlement rules.
- **Order:** rule payers first (L031, and `reflection_20261130_where_passes_live.md` §3). Each scout's claims that move
  a row were checked by me on the cited line.
- **Score:** value × probability ÷ cost.

| Family | Best question | Payer (rule) | Data | Verified by me | Value | P | Cost | Decision |
|---|---|---|---|---|---|---|---|---|
| Tokenized stocks | **W1**: do stock tokens whose mint is shut on weekends gap more over the weekend than tokens with 24/7 minting (Ondo's six 24/7 names against its 24/5 names) and than trade.xyz's perp on the same stock? | weekend sellers into on-chain pools that no one can create into or redeem from until Monday | not held: token prices (Robinhood Chain or Ondo pools; no endpoint fetched); perp side held (`data/xyz_wknd`) | the lab's own note that "Kraken xStocks are not available in the EEA [V]" (`research/intake/idea_wave6_20261111.md:111`) | medium: a natural experiment inside one issuer, and it would tell whether the weekend fade's cause is the closed creation path | 0.2 | medium (a data source first) | **register W1**, status "data source first" |
| Funding caps | a cap binding on one venue while another's is wider | longs on the uncapped venue | held (`data/fundingRate`: 318 of 900 files change interval) | Binance clamp ±0.05% quote in the scout | low as a new edge: the carry book already harvests funding gaps whatever their cause | — | — | no row; note in the mechanism map's funding row |
| EU crypto ETPs | Monday Xetra open after a weekend move | traders against the sponsor's quote | blocked: no free intraday quote or iNAV (`registry/methods.csv` M491, verified) | M491 row | low: sponsors hedge on 24/7 spot all weekend, so there is no unhedgeable inventory | — | — | no row (M491 stays BLOCKED) |
| Settlement rules | C1: CME's London 16:00 settlement against Deribit's 08:00 UTC on the same last Friday | hedgers across an 8-hour gap, which is drift, not a rule | not held: CF BRR history (not fetched) | **measured, recomputed by me from the scout's saved API outputs:** OKX against Deribit BTC delivery prices over 93 dates (2026-08-30..11-30) differ by a mean +0.14 bp (SD 0.36, max 1.02 bp). Both venues settle on a 30-minute average to 08:00 UTC | low: the two 08:00 venues agree to about 1 bp, far below any cost; C1 is a drift, and the clock tests R289 and R296 were NULL | — | — | no row; the settlement row of the venue map gains the measurement |

## What the sweep says
- **Three of four families add nothing new.**
  - Funding caps are a cause of gaps the carry book already harvests.
  - ETPs are blocked on data, and their sponsors can hedge 24/7.
  - The 08:00 UTC option venues settle within about 1 bp of each other (93 dates).
- **The live question is W1.** It is the first natural experiment on the weekend family's mechanism: the same stock,
  the same issuer, with and without a weekend creation path.
- **Weakest links:**
  - no token price was fetched;
  - French retail eligibility for Robinhood's EU tokens and Ondo is not on any primary page read.

## Room behaviour
- Three Haiku agents this week made stray calls to session or document tools (create_session, a Docs batch). All
  were denied by the classifier, and nothing was created.
- Scout prompts from now on say "use only file, shell and web-reading tools".
