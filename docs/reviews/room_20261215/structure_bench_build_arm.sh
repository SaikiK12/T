#!/bin/bash
# usage: build_arm.sh <arm_name>   -> $S/arms/<arm>/T : tracked files of HEAD, minus data, journals, results, caches,
# paper_ledger and sealed review pages. No .git (every arm alike).
set -e
S=/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/structure
D=$S/arms/$1/T
rm -rf "$S/arms/$1"; mkdir -p "$D"
cd /home/user/T
git ls-files -z | python3 -c '
import sys, re
keep = []
for p in sys.stdin.read().split("\0"):
    if not p: continue
    if p.startswith(("data/", "paper_ledger/")): continue
    if re.search(r"^experiments/[^/]+/(journal|results|cache|data)/", p): continue
    if re.search(r"(best_edge|proprietary_edge)", p): continue
    if re.search(r"^docs/reviews/.*proof", p) and not p.startswith("docs/reviews/proofs_20261214/"): continue
    if p.endswith((".parquet", ".csv.gz", ".zst", ".png", ".jpg", ".mp4", ".pdf")): continue
    keep.append(p)
sys.stdout.write("\0".join(keep))
' | tar --null -T - -cf - | tar -xf - -C "$D"
du -sh "$D" | cut -f1; find "$D" -type f | wc -l
