# R563 amendment 1: a halted coin is not a card

Written 2026-12-17, after step 3 was accepted and before step 4's decision. PREREG.md, replay.py and inputs.sha256
are unchanged; replay.py's own `check_frozen` still passes.

## What happened
- `replay.py submit` accepted step 3 (line 3 of orders.jsonl), then crashed while printing step 4's cards:
  `ZeroDivisionError` in `feats` (replay.py:189, `math.log(hi / c[-1]) / f["a"]`), because one drawn card had an
  ATR of exactly 0.
- The coin (masked K11) has zero quote volume and flat bars (open = high = low = close) on every day from 2026-06-24
  to the last complete day before step 4. Binance halted the contract and kept printing flat hourly bars, so
  `alive` (a bar at D − 1 h) counts it as alive. The universe rule (median volume over May-June) admitted it.
- Not foreseen in the PREREG: its blind zone names a ticker migration (PREREG.md:237), not a halted contract.

## What I read to diagnose it
Only data before step 4's decision time, the same data `show` prints: the six cards' ATR at step 4, and the halted
coin's last 20 daily bars and last 5 hourly bars. Nothing at or after step 4's decision time was read, printed or
counted (in particular, not how many later days draw a halted coin).

## The fix (amend1.py, sha256 cf9c5e12a4c3cb08c131dedcab12d29dbeb1da7d278e605a1533f25bd7dd5a37)
- `amend1.py` imports replay.py unchanged and replaces only `schedule`: each day's cards are still drawn by the
  frozen code (same coins, same seed, same draw); a drawn coin whose last complete UTC day before the decision time
  has zero quote volume is removed from that day's cards. Such a day shows five cards (or fewer).
- Downstream, through the same function: the removed coin takes no call and no trade (`validate`), H3 scores no call
  on it (`rebuild`), and `X_sel` leaves it out of the day's other coins (`score`).
- Checked on steps 1-4: steps 1-3 keep exactly their six cards (so the three accepted order lines rebuild as
  before); step 4 drops K11 only.
- From step 4 on, every command is `python amend1.py show|submit FILE|score`.

## What it can still get wrong
- The rule needs one full day of zero volume: a coin halted for part of the last day is still a card.
- The breadth line of the market block still counts halted coins (as flat): display only, left as frozen.
- A position held into a halt is marked at the flat last price and exits at its time cap there, with no haircut.
  Binance settles a delisted contract at a settlement price near the last price, so this is close, but not exact.
- The halted coin was in the universe (and in the 36-coin mask) all along; that is unchanged.
