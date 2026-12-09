# Audit of the December readers against their frozen PREREGs (Haiku room, 2026-12-09), with my verification

The auditor read code and PREREGs only. It ran no reader, and opened no journal, reserved, paper_ledger or
forward_status path. It did not open the values of `status.json`.

## Rules: PREREG against code (the auditor's table)
| Read | PREREG | Code | Match |
|---|---|---|---|
| R510 | `xfund_eea_fast/PREREG.md:42-49`: NW lag 5 t ≥ 2.5 and cum net_book > 0 at 30 or 45 days; FAIL mean ≤ 0; kill −3% | `read_xfund_eea_fast.py:30, 48, 62, 65-76` | yes |
| R512 | `xfund_eea3_fwd/PREREG.md:51-55`: PASS first day 30-180 with E ≥ 40; FAIL kill, 90-day mean ≤ 0, 180 no crossing | `read_xfund_eea3_fwd.py:35, 82, 86-97` | yes (the mapping was not) |
| R514 | `passive_kraken_fwd/PREREG.md:28-41`: mean saving at H 1 h, PASS ≥ 30 days mean > 0 and NW lag 5 t ≥ 2.0; FAIL mean ≤ 0 or 60 days | `forward_passive_kraken.py:197-213` | yes (candle rule and daily look caveats) |
| R520 | `xfund_dhl_fwd/PREREG.md:45-49`: looks 90 (t ≥ 2.5) and 180 (t ≥ 2.0), NW lag 10, kill −3% | `read_xfund_dhl_fwd.py:27, 45, 51-53` | yes |
| R521 | `xfund_dhl_fast/PREREG.md:27-31` | `read_xfund_dhl_fast.py:29-30, 37, 42-48` | yes |
| R523 | `gap_combo_fast/PREREG.md:26-31`: NW lag 5 t ≥ 3.0, cum net > 0 at 20 or 30 common days; "A verdict is final" | `read_combined_gap_fast.py:29-30, 45-56` | yes, except the kill after a PASS |
| R527 | `gap_combo3_fast/PREREG.md:26-37` | `read_combined_gap3_fast.py:55-56, 70` | as R523 |

Dates: no read can happen before its PREREG allows (the backup gates on the count; the readers gate again).

## Findings and what I did (each checked on the code)
| # | Finding | Verified | Done |
|---|---|---|---|
| B1 | R514's nested verdict ("H1:PASS\|H6 (reported):RUNNING") fell to the default text for every verdict | Yes (`action_fr` tested `startswith("PASS")`) | `action_fr` reads H1; test added |
| B2 | R514's frozen candle rule credits pre-order trades (R544, L088); its PASS was mapped to "the cost falls" | Yes (registry R546 notes) | PASS text says R546 decides; addendum 12-09 §2 |
| B3 | R512's PREREG:68 earns a stake plan; the backup said "no stake", the decision page grouped it with the full looks | Yes | Addendum 12-09 §1: stricter rule kept and written down; text fixed |
| M1 | R510's "NO EARLY PASS" at look 2 printed "wait for the second look" | Yes | Own text: R509's looks decide |
| M2 | R523/R527 readers apply a kill after a PASS; PREREGs say a verdict is final | Yes (frozen readers, not edited) | Addendum 12-09 §3: the later FAIL prevails; said on the page |
| M3 | R510's PASS text lacked the access precondition (PREREG:49) | Yes | Added |
| M4 | R512's FAIL text blamed R509 | Yes | Fixed |
| M5 | R523/R527 "not yet" text | Yes | "NOT YET" waits for the 30-day look; "NO EARLY PASS" has its own text |
| M6 | R514 looks daily from 30 to 60 at t ≥ 2.0 | Yes (literal reading of the PREREG) | Named in R514's PASS text |
| M7 | Readers can stall silently on a schema break | Yes | Not changed (frozen readers); a stall shows as "en attente de jours" |
| M8 | One failing read stopped the rest of the day | Yes | Each read in its own try; the page shows "erreur"; the job commits, then fails visibly |
| M9 | The workflow stopped at the end of January; the full looks were not covered | Yes | R509, R520 and R524 added (90 and 180 scored days), daily runs to the end of July 2027 |

## Not checked by the auditor
R524's PREREG and fee table; R509's full PREREG text; `lab/anytime.py` and `newey_west_t`; the forward tick scripts'
journal columns; the readers' own tests.
