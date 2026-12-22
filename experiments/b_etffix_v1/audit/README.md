# Pre-freeze counts-only audit for R651 b_etffix_v1

`flows_etf_audit.py` ran at 19:04 UTC on 2026-12-21, before the PREREG froze (commit 59d54ae7a, 19:06 UTC). The PREREG
cites it at `/projects/sandbox/.uv/flows_etf_audit.py`, which was untracked sandbox space. It was copied here after
review v1. For each coin, market and day set it counts the days on which every price a cell needs is present. It
computes no return.

| File | sha256 of the as-run script | Log |
|---|---|---|
| `flows_etf_audit.py` | c98c2257fba933032194dc6ee75b59b576962e2e286b9be05158e4d37d5476ec | `flows_etf_audit.log` |

The log is the original output, unchanged. The script differs from the as-run copy in one line: `sys.path` now
points at the repository root found from the file's own path instead of a sandbox path.

Rerun from the repository root, with the Binance 1m klines in `data/binance_1m/`:

```
.venv/bin/python experiments/b_etffix_v1/audit/flows_etf_audit.py
```

Rerun result (2026-12-21): byte-identical log.
