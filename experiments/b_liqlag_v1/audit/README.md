# Pre-freeze counts-only audit for R652 b_liqlag_v1

`flows_lag_audit.py` ran at 19:14 UTC on 2026-12-21, before the PREREG froze (commit 85eb19945, 19:19 UTC). The PREREG
cites it at `/projects/sandbox/.uv/flows_lag_audit.py`, which was untracked sandbox space. It was copied here after
review v1. It counts R650 events per venue A, late events, whether each other venue B has bars and a bar in the 60 s
before the entry, and the print-lag skew per venue and year. It reads no price and no return.

| File | sha256 of the as-run script | Log |
|---|---|---|
| `flows_lag_audit.py` | 3c2c9c060818f659323a4db8aa52ac080f4f0382cb54d09aed66b64bae5eb583 | `flows_lag_audit.log` |

The log is the original output, unchanged. The script differs from the as-run copy in one line: `sys.path` now
points at the repository root found from the file's own path instead of a sandbox path.

Rerun from the repository root, with the Tardis free data in `data/tardis_free/`:

```
.venv/bin/python experiments/b_liqlag_v1/audit/flows_lag_audit.py
```

Rerun result (2026-12-21): byte-identical log.
