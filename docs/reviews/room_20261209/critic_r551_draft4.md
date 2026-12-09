# Critic, second pass on R551 draft 4 (Haiku room, 2026-12-09)

Returned as a message (the agent wrote nothing under the repo). Copied here with my verification under each item.
Verdict as returned: **BLOCKING**, 4 blocking items, 6 minor. All answered in draft 5 (`experiments/pendle_pt_fix_v1/DRAFT.md`,
"Answers to the second critic").

## Items as returned, with my verification
| Item | Critic's verdict | Verified | What I did |
|---|---|---|---|
| 1a choose_k on atvUSDC, fUSDC, normalised | OK | Yes, on `units_by_market.csv` | None |
| 1b `choose_k(2, 1.5, 0.05)` agrees on k 2 for a normalised share; E 0.01 inside E_SANE, so no gate sees it | BLOCKING | Yes: reproduced the arithmetic. For gaps of 7 or more a wrong k moves E by at least 10⁷ and leaves the window; for 1 to 6 it does not | `flip_small_gaps` and a sensitivity verdict that withholds when it differs |
| 1c a tie picks 0 | MINOR | Yes (`min` returns the first) | A tie is "ambiguous" |
| 2 `diff_vs_r549` maps "units unread" to "ok", so "ok at +168h" differs | BLOCKING | Yes, from the code (draft 4, `diff_vs_r549`) | `exit_status_r549` kept before the unit and compared |
| 2b entry_ts written as a float would fire every row | MINOR | Checked R549's `markets.csv`: integer strings on 206 rows, 143 empty | None |
| 3 rescale on no-entry markets changes the universe context | MINOR | Yes, intended | Declared in the PREREG |
| 4a a real dead token below 10⁻⁶ withholds the whole run | MINOR | Yes | Low E withholds only without an entry anchor (`anchored`); a confirmed one is counted |
| 4b gate never fires on k off by 10² to 10⁶ | BLOCKING | Same as 1b | Same fix |
| 5 Inputs table PENDING; R549's markets.csv and PREREG missing | BLOCKING | Yes | Both added at the freeze |
| 6 revert check not in the archive | MINOR | Yes: the cache stores 200s only | `prefreeze/revert_check.py` and its output |
| garbled sentence on a dollar wrapper's share price | MINOR | Yes | Rewritten with the 10^(kd/2) limits |

## What the critic did not check
- It did not open R549's `results/` (told not to), so its statements on R549's columns came from code. I checked the
  two columns it named (`entry_ts`, `hist_status`) on the file.
- It ran `choose_k` and `diff_vs_r549` on synthetic inputs only; the end-to-end run on the two outside markets is mine.
