# Registry labels that overstate, and what supersedes them (2026-11-25; the registry rows stay as written)

The registry is append-only, so its rows are not edited. When a verdict label reads stronger than the evidence,
it is listed here.

| Round | Label | What it really is | Evidence |
|---|---|---|---|
| R197 flow72_v2 | CONFIRMED | in-sample pass; its single holdout R198 is NULL (t 1.22) | registry notes of R197 and R198 |
| R185 atlas_v1 | CONFIRMED | "In-sample, gross" | registry notes |
| R192 atlas_ctx, R195 atlas_mtf | CONFIRMED | replication-rate signals in sample (SIGNAL vs placebo), not tradable net results | registry notes |
| R304 mlrank_v2 | PARTIAL | superseded by R332 (NULL): the pick nets −16.5 bp/day on complete metrics; a metrics-presence rule alone earns +50.3 | `experiments/mlrank_v3/FINDINGS.md:1-5` |
| R299 mlrank_v1 | PARTIAL | "INVALIDATED BY AUDIT" in its own notes | registry notes |
| R462, R468, R349 | PARTIAL | gate-0 PASSes recorded as PARTIAL by convention | each FINDINGS |
| R528 closing_momentum_v1 | RUNNING / PENDING | **done: NULL** (both rules FAIL), read once 2026-11-24 | `experiments/closing_momentum_v1/FINDINGS.md:1-3` |
| R529 roll_frontrun_v1 | RUNNING / PENDING | **done: FAIL (NULL)** | `experiments/roll_frontrun_v1/FINDINGS.md:1-3` |
| R531 carry_meta_v1 | prereg_sha empty | the row was appended before the freeze; the digest is `1dbea2232ef1f7b1dcc6eee3f440caad0efb4dfe6f0d61d4b58c5f94e3a4fcdb` (`experiments/carry_meta_v1/PREREG.sha256`, commit fd85d439) | integrity warning REGISTRY_SHA_MISSING |
| R531 carry_meta_v1 | REGISTERED / PENDING | **done: FAIL (NULL)**, run once 2026-11-26 | `experiments/carry_meta_v1/FINDINGS.md:1-3` |
| R532 closeclock_v2 | REGISTERED / PENDING | **done: NULL**, run once 2026-11-30 | `experiments/closeclock_v2/FINDINGS.md:1-3` |
| R533 mechanism_placebo_v1 | REGISTERED / PENDING | **done: NULL**, run once 2026-11-30 | `experiments/mechanism_placebo_v1/FINDINGS.md:1-3` |
| R534 hft_ofi_v1 | REGISTERED / PENDING | **done: BELOW_TAKER_COST**, run once 2026-11-30 | `experiments/hft_ofi_v1/FINDINGS.md:1-3` |

- **From now on, every FINDINGS states which of these it is:** in sample, out of sample (with the holdout id),
  measurement, or null.
