# N2: a real-fill calibration, the owner's choice (2026-12-01)

- **What this is.** A measurement of the lab's execution models against real orders. It is not a strategy and earns
  nothing by design.
- **Why it is written** (`reflection_20261201_quants.md` §3.2):
  - Funds measure costs on their own fills.
  - The lab has none.
  - Its largest open biases are execution ones:
    - R498's validity selection;
    - R513's passive fills;
    - R508's costs at 2-3 times the model.
- **Whose act.** The owner's (`AGENTS.md` rules 5-6: no real orders without the owner; real money only after a paper
  proof). Doing it before a paper proof would be an exception to the owner's own rule. This page does not recommend
  that exception. It describes what the measurement would be, so the owner can decide with the facts.

## What already covers it, and what does not
- **Stake 1 already includes this calibration.** It is the €2,000 on Kraken + Hyperliquid after a December pass, and
  the December note calls it "a calibration, not an income" (`december_decision_20261125.md:25`).
- **If the December reads fail, stake 1 does not happen** (R510 FAIL: "no Kraken stake",
  `december_decision_20261125.md:38`). The lab then keeps zero real fills.
- **N2 is that same measurement, separated from the pass.** It is smaller and could run at any date the owner chooses.

## The measurement (if the owner chooses it)
- **Venue:** Hyperliquid perps, the stake's leg with public fills by address. Kraken would follow the same steps.
  Before any order, I read Hyperliquid's terms of use myself; `venue_access_fr_20261110.md` says they were not read.
- **Size:**
  - about 20 orders of $20-50 each, opened and closed within an hour, on coins of R509's book;
  - about $100-200 of collateral on the venue;
  - expected fees: a few dollars (taker 4.5 bp, maker 1.5 bp, base tier, through a search summary of the fee page).
- **Orders:**
  - half resting at the best bid or offer (post-only);
  - half crossing at the touch;
  - sides and coins in an order fixed before the first order.
- **Recorded:**
  - for each order, the time, side, price and size;
  - the public book at that second (recorded by a script I write);
  - the fill times and prices, from the account's public fill history.
- **Compared:**
  - the paper models' predicted fill or no fill and cost for the same orders: `lab/maker.py`'s trade-through rule and
    R498's queue rule;
  - the book-walk cost.
- **Written before the first order:** if the real cost per order exceeds 1.5 times the model's, or the resting fill
  rate is under 0.7 times the paper rate, every card that assumes those models is re-costed. Otherwise the models
  stand. The numbers 1.5 and 0.7 are my choice, written now.

## What it cannot do
- Twenty orders measure a direction and a size, not a precise rate.
- It does not measure funding, the transfers between venues, or behaviour in a crash.
