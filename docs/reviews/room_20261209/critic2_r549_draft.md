# Second critic of the R549 draft (Haiku room, 2026-12-09), with my verification

The critic read draft 2 of `experiments/pendle_pt_v1/DRAFT.md`, `scripts/run_pendle_pt.py`, its tests and
`power_sim.py`. It wrote nothing under the repo and read nothing after the freeze line. Its report is below, condensed
to its findings; the line numbers are those of draft 2 and the runner before draft 3.

## My verification (each item read on the code)

| Item | Verified | What changed in draft 3 |
|---|---|---|
| B1 index fallback | Yes. `idx = max(x for x in (er, st) if x is not None)` took one read alone | Both reads or "no index" (v1 0); v2 takes I = exchangeRate; test `test_index_needs_both_reads` |
| B2 markets leave the book | Yes. A non-200 or short history gave no entry and no count; 4xx were cached | Unread history takes the bound and is counted; only 200 cached; rows = total checked on 3 markets outside the universe; tests added |
| B3 split issuers | Yes (syrupUSDC under maple and syrup.fi; USDS under sky and spark; USDe under ethena and zircuit; Flux USDC under fluid and flux by `name()`) | `merge_shared` by shared yield token or asset; two aliases from `name()`; test added |
| B4 q0 > 1 | Yes. `decide` tested y2 < bar where the draft said Y_promised | Null refits with s = 1; CLOSED (promise) on Y_promised; tests added |
| B5 LP in the book | Yes. No asset-type filter on the book | Book = type 0; non-dollar names listed in the draft |
| M1 reports missing | Yes | Exit-status counts, a0 missing, stale-mark check added |
| M2 name | Yes | Renamed `positions_readings_differ`, plus `positions_v2_at_par` |
| M3 capital days | Yes | Days to the exit read |
| M4 price window | Yes | Named in the draft as accepted |
| M5 write order | Yes | markets.csv written after the par substitution, with `v2_par` |
| M6 forecast bins | Yes | Forecast recomputed at bin midpoints |
| M7 universe power | Already in draft 2 (the critic read an earlier copy) | Re-run on the draft-3 universe and null |
| M8 citation | Yes, `prove_best_edge.py:44-45` | Fixed |
| M9 hash table | The freeze helper writes the table | No change |
| M10 census flag | Yes | Named |
| M11 snapshot | Yes | Already named; kept |
| M12 non-USD list | No such asset in the universe | No change |
| M13 power sim's model | Yes | Named; a sparse-hit column added (HIT 0.1) |

## The critic's report (condensed, its words)

**What it ran.** 15 unit tests pass. `power_sim.py 250 60 400` reproduces the N250 column exactly. The six
selectors match a scratch keccak (the tests' fake chain uses the same constants, so the tests never checked them).
The universe counts reproduce the draft table exactly.

**B1 (favours edge).** Exit index falls back silently. If pyIndexStored reverts, I = exchangeRate, the rule the
draft rejected. SY rate 0.8 and true index 1.2 give v1 0.833; with pyIndexStored reverting, v1 1.25, above par
after a 20% fall. The check "I / exchangeRate ≥ 1" is tautological.

**B2 (favours edge).** A non-200 history returns no rows; only census-flagged markets get the bound, so an
unflagged market with a 5xx, or a 404 the census did not see, leaves the book with no count. Nothing compares rows
with `total`. 4xx responses are cached, so a transient 403 or 404 is never asked again.

**B3 (size).** Unmerged issuer labels make the null too narrow: syrupUSDC (maple, syrup.fi), USDS (sky protocol,
spark), MC_PTs vs mMEV, ctStable vs ctDefiUSDT, TermMax vs tmvUSDC.

**B4 (verdict branch).** `null_draws` returns None for q0 > 1, reachable with a sparse-hit book (one hit in a
40-position issuer gives s 0.025). `decide` then tested the realised y2 against the bar, not Y_promised, and
PROMISING could not fire. The power simulation never makes such a book.

**B5 (population).** LP and vault tokens enter the book: the six type-1 markets, and assets with no dollar in their
name, classed by the list's "stables" category.

**Minor.** M1 draft items not in the code (exit-status counts, the +7 d price check, the a0 count). M2 a
misnamed count. M3 capital days to expiry, not to the redemption. M4 DefiLlama's 12 h window can look ahead. M5
markets.csv written before the par substitution. M6 forecast bins at lower edges, a floor. M7 universe power
pending. M8 citation lines. M9 hash table form. M10 the census flag is a 12-09 state. M11 the snapshot entry and
TVL. M12 the non-USD list. M13 the power sim's truth and null are the same model.

**On the null.** Under independence its size is nominal (0.02 at the bar). Under a wave of correlated failures the
upper tail is exceeded more than 5% of the time, and the trims do not protect. The draft's "larger than shown" is
the right direction; the simulation cannot size it.

**Not checked by the critic.** `lab.prereg.verify`; SYBase's pause rule; the timing of Pendle's snapshot and of
DefiLlama's nearest price; whether vault tokens are dollars.
