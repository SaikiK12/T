"""Score navigator runs of the repo-structure benchmark (PREREG.md beside this file).

usage: python3 structure_bench_score.py structure_bench_runs.json [--orig-keys] [--keep-void] [--rep 1|2]
(the navigators' transcripts it counts calls from live in the session store, not in the repo;
structure_bench_scores.csv is its output of 2026-12-15)
runs.json: [{"arm": "A0", "batch": 1, "agent": "<agentId>", "answers": [{"id": ..., "answer": ..., "path": ..., "line": ...}],
             "root": "<arm root>"}]
Calls per task are counted from the navigator's transcript (subagents/agent-<id>.jsonl) between its
`echo '=== TASK <id>'` markers, the marker call excluded, capped at 15. A failed task counts 15.
Writes scores.csv and prints the paired comparison of each arm with A0.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
SUB = Path("/root/.claude/projects/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/subagents")
CAP = 15
VOID_DROP = "--keep-void" not in sys.argv
ORIG = "--orig-keys" in sys.argv
REP = int(sys.argv[sys.argv.index("--rep") + 1]) if "--rep" in sys.argv else None     # one replicate only
MARK = re.compile(r"=== TASK ([A-Za-z0-9_-]+)")


def calls_by_task(agent, root):
    """{task id: calls}, and the list of paths outside the arm root that the navigator touched."""
    per, cur, outside = {}, None, []
    for line in open(SUB / f"agent-{agent}.jsonl"):
        d = json.loads(line)
        c = (d.get("message") or {}).get("content")
        if d.get("type") != "assistant" or not isinstance(c, list):
            continue
        for b in c:
            if b.get("type") != "tool_use" or b.get("name") == "SubagentHandback":   # the hand-back is no search call
                continue
            inp = b.get("input") or {}
            text = json.dumps(inp)
            m = MARK.search(inp.get("command", "")) if b["name"] == "Bash" else None
            if m:
                cur = m.group(1)
                per.setdefault(cur, 0)
                continue
            if "/home/user/T" in text.replace(root, ""):
                outside.append(text[:160])
            if cur is not None:
                per[cur] += 1
    return per, outside


def main():
    runs = json.loads(Path(sys.argv[1]).read_text())
    tasks = {t["id"]: t for t in json.loads((HERE / "structure_bench_tasks.json").read_text())}
    rows, totals = [], {}
    for r in runs:
        if REP is not None and r.get("rep", 1) != REP:
            continue
        moves = r.get("moves", {})
        per, outside = calls_by_task(r["agent"], r["root"])
        totals[(r["arm"], r.get("rep", 1), r["batch"])] = sum(per.values())
        if outside:
            print(f"VOID? {r['arm']} batch {r['batch']}: {len(outside)} calls outside the root, e.g. {outside[0]}")
        ans = {a["id"]: a for a in r["answers"]}
        order = list(per)                      # marked tasks, in transcript order
        absorbed = set()
        for k, tid in enumerate(r["task_ids"]):
            if tid not in per:
                prev = [t for t in r["task_ids"][:k] if t in per]
                if prev:
                    absorbed.add(prev[-1])
        for tid in r["task_ids"]:
            t, a = tasks[tid], ans.get(tid, {})
            if t.get("dropped") and not ORIG:
                continue
            accept = t.get("accept_orig", t["accept"]) if ORIG else t["accept"]
            want = Path(moves.get(t["answer_path"], t["answer_path"])).name
            got = Path(str(a.get("path") or "")).name
            text = str(a.get("answer") or "") + " " + str(a.get("path") or "")
            hit = any(s.lower() in text.lower() for s in accept)
            ok = hit if (t["kind"] == "C" or (t.get("any_path") and not ORIG)) else (got == want and hit)      # C: naming the script is the answer
            # deviation, written 2026-12-15 after the runs and before this rescoring: a task with no marker in the
            # transcript has no measured calls (A0 batch 2 stopped marking after its second task). It is void, and
            # dropped from every arm's pairing, instead of counting 15. Marker-free batch totals are printed too.
            # The calls of an unmarked task fall into the marked task before it, so that task is void too.
            void = tid not in per or tid in absorbed
            n = min(per.get(tid, CAP), CAP)
            # deviation, written before scoring: a fact stated in several pages is also found when the cited line
            # (within 3 lines) holds an accept string in the arm's tree. Reported beside the strict score.
            sup = ok
            if hit and not ok:
                try:
                    L = (Path(r["root"]) / str(a.get("path") or "")).read_text(errors="replace").splitlines()
                    k = int(a.get("line") or 0)
                    win = " ".join(L[max(0, k - 4):k + 3]).lower()
                    sup = any(s.lower() in win for s in accept)
                except (OSError, ValueError, IsADirectoryError):
                    sup = False
            rows.append({"arm": r["arm"], "batch": r["batch"], "rep": r.get("rep", 1), "task": tid, "kind": t["kind"], "ok": int(ok),
                         "calls": n if ok else CAP, "ok_sup": int(sup), "calls_sup": n if sup else CAP,
                         "raw_calls": per.get(tid, -1), "void": int(void)})
    import csv
    with open(HERE / "structure_bench_scores.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {}
    for x in rows:
        by.setdefault(x["arm"], {})[(x["rep"], x["task"])] = x
    base = by.get("A0", {})
    for key, okk in (("calls", "ok"), ("calls_sup", "ok_sup")):
      print(f"--- scoring: {key}")
      for arm, d in sorted(by.items()):
          voids = {i for a in by.values() for i, x in a.items() if x["void"]} if VOID_DROP else set()
          ids = sorted((set(d) & set(base)) - voids)
          c = np.array([d[i][key] for i in ids], float)
          ok = sum(d[i][okk] for i in ids)
          line = f"{arm}: tasks {len(ids)}, success {ok}, mean calls {c.mean():.2f}, median {np.median(c):.1f}"
          if arm != "A0" and ids:
              b = np.array([base[i][key] for i in ids], float)
              diff = c - b
              nz = diff[diff != 0]
              sign_p = stats.binomtest(int((nz < 0).sum()), len(nz), 0.5, alternative="greater").pvalue if len(nz) else 1.0
              wil_p = stats.wilcoxon(c, b, alternative="less").pvalue if len(nz) else 1.0
              sd = diff.std(ddof=1)
              need = (2.49 * sd / (0.15 * b.mean())) ** 2 if b.mean() else float("nan")   # one-sided 10%, power 80%
              line += (f" | vs A0: mean diff {diff.mean():+.2f} ({diff.mean() / b.mean():+.0%}), sign p {sign_p:.3f}, "
                       f"Wilcoxon p {wil_p:.3f}, SD of diff {sd:.2f}, n for 15% at 80% power ~{need:.0f}")
          print(line)
    print("--- run totals of search calls (marker and handback excluded), by (rep, batch)")
    cells = sorted({(k[1], k[2]) for k in totals})
    for arm in sorted({k[0] for k in totals}):
        v = [totals.get((arm,) + c) for c in cells]
        line = f"{arm}: " + " ".join(f"r{c[0]}b{c[1]}={x}" for c, x in zip(cells, v)) + f" | total {sum(x or 0 for x in v)}"
        if arm != "A0":
            b = [totals.get(("A0",) + c) for c in cells]
            pairs = [(x, y) for x, y in zip(v, b) if x is not None and y is not None]
            line += (f" | vs A0 {sum(x for x, _ in pairs) / sum(y for _, y in pairs) - 1:+.0%},"
                     f" lower in {sum(x < y for x, y in pairs)} of {len(pairs)} cells")
        print(line)


if __name__ == "__main__":
    main()
