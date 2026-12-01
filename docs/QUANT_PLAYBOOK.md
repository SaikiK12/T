# Quant playbook: how the work goes before, right after, and while a discovery lives

- **Why this file.** The owner, 2026-11-30: "fais-toi un .md… axé sur la façon dont un Quant réfléchit à faire ses
  trucs et strats et à la suite de ses découvertes… il doit y avoir bien 20 autres choses".
- **What it holds.** Each item names the check, script or file that enforces it, and "not built" where none exists.
  The open step runs `scripts/lab_board.py`; its queue (`registry/refresh_queue.csv`) is where items 7-24 land as
  work.
- **How it sits with CLAUDE.md.** CLAUDE.md says how I think. This says what a working quant does, in order.

## A. Before a discovery
| # | What a quant does | Enforced by |
|---|---|---|
| 1 | Asks what the lab already knows: the registry, the lessons, the data held (L040, L067) | approach item 0; `scripts/lab_board.py` |
| 2 | Names the payer rule, then sizes the net forced flow against the window's liquidity, from fetched numbers (L031, L052, L066) | approach items 2-4 |
| 3 | Reads the field's best paper in full before designing (L038, L049) | approach item 0; `scripts/verify_citations.py` |
| 4 | Pre-registers forecast, supply per year, break-even, power and pre-mortem, then freezes | `lab/prereg.py`; `python -m lab integrity` |
| 5 | Designs the placebo together with the test: same pipeline, the mechanism removed | not built as a check (R533 is the first carry placebo) |
| 6 | Counts every trial against the program and haircuts the winners (deflated Sharpe, Harvey-Liu-Zhu t > 3) | `lab/registry.py` `program_trials`; `lab/inference.py` `dsr`; `scripts/registry_haircut.py` over `registry/live_claims.csv` (HLZ t > 3 and a family Bonferroni bar); `lab/formulas.py` (Romano-Wolf, CPCV) |

## B. Right after a discovery (the part I skipped; L068)
| # | What a quant does | Enforced by |
|---|---|---|
| 7 | Attribution with a placebo: is the stated mechanism what pays, or something it travels with? | R533 `mechanism_placebo_v1` |
| 8 | Refreshes every old run in the family with the new engine, measured costs, adopted filters and the latest data end | `registry/refresh_queue.csv`; board section 6 |
| 9 | Widens: more venues, coins and pairs, and the same rule on markets nobody read | R525 pattern; breadth sweeps |
| 10 | Stresses: tails, venue failure, ADL, delisting, a one-day decision delay | `docs/reviews/reflection_20261126_tail.md`; R526 |
| 11 | Draws the capacity curve: edge against size, cost at size from book depth | `lab/executable_quotes.py`; `experiments/book_costs_v1`; Q3 in the queue |
| 12 | Researches execution: maker vs taker, timing, fills measured on paper | `lab/maker.py`; R513/R514; Q5 in the queue |
| 13 | Finds what drives the edge over time (leverage demand, volatility, BTC regime) and whether it can be forecast | not built for carry beyond cycle 8's regime note |
| 14 | Models decay: the rolling edge, its half-life, a stop when it falls below cash | not built as a monitor; STRATEGY_BOOK notes about −30%/yr |
| 15 | Watches the venues' rules (funding formula, caps, fees, listings), since a rule change ends a rule rent | `lab/fee_evidence.py`, `lab/fee_routes.py`; a docs-page watcher is not built |
| 16 | Asks who else harvests it (crowding) and what their arrival would look like in the data | not built |
| 17 | Compares after tax (31.4%) and against euro cash, at 1x/2x/3x costs | every FINDINGS (step 4 of the chain) |
| 18 | Measures how it combines with the other books, in stress months too | Q26 in `docs/reviews/open_questions.md`; R525 correlations |
| 19 | Writes the kill rule before any money | `docs/reviews/december_decision_20261125.md`; `lab/gate.py` |

## C. While it lives
| # | What a quant does | Enforced by |
|---|---|---|
| 20 | Keeps it reproducible: pinned data hashes, a pinned environment, a rerun that matches | `docs/provenance/*.json`; `requirements-test.lock`; R533's reproduction check of R525 |
| 21 | Keeps the recorders alive and knows within a day when one stops | board section 4 |
| 22 | Keeps the cards and docs in sync with the latest measured numbers | Q4 in the queue; STRATEGY_BOOK |
| 23 | Keeps the owner's view current | the lab map page (refreshed at each money read) |
| 24 | Spends one cycle in five on the board's queue only (the global cycle) | the chain, from 2026-11-30 |
| 25 | Audits look-ahead: timestamps, funding-period alignment, where each venue's day starts | unit tests per lane; L050-style loader checks |
| 26 | Freezes the universe at the start (survivorship), with delisted names kept | data manifests; `lab/data.py` |
| 27 | Caps exposure per venue, and checks marks against a second source | `lab/margin.py`; `scripts/stake_watch.py` |
| 28 | Stops a family after N trials with no pass that survives the deflated-Sharpe bar | `scripts/base_rates.py` (rates only; a stop rule is not built) |
| 29 | Proves the freeze came before the read (commit order, sidecar) | `lab/prereg.py`; integrity check |
| 30 | Keeps the room's roles separate: critic, auditor, reader, each writing only its own report | CLAUDE.md rule 3; `scripts/precommit_guard.py` |
| 31 | Lists every validity condition of a sample and asks whether it depends on the outcome (an unfilled order dropped for a missing mid; a delisted coin dropped for a missing price) | not built (L073, R498) |

## What is not built yet (the gaps this playbook exposes)
- **Item 5:** a placebo as a standard part of every carry or flow PREREG template.
- **Item 13:** a model of what drives the carry edge over time.
- **Item 14:** a decay monitor with a stop.
- **Item 15:** a watcher on the venues' funding and fee pages.
- **Item 16:** crowding indicators.
- **Item 28:** a family stop rule.
- **Item 31:** a validity-selection check.
