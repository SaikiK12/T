"""Which registered rounds could have read a window on given venues? (L071: the "seen" section is searched, not
remembered.)

For every round in `registry/rounds.csv` registered on or after the window's start (an earlier round cannot have read
it), the title, notes and PREREG.md are searched for the venue names. A round is listed when it names at least one
venue; it is marked OVERLAP when its PREREG names a date range `YYYY-MM-DD..YYYY-MM-DD` that meets the window. The
list is a set of candidates to check on each round's page, not a verdict. Reads PREREGs only, never a journal.

With `--pages a,b,c` it also lists the lab's written pages (every `docs/**/*.md`, each round's PREREG and FINDINGS,
and the same files on the remote branches of the other agents, marked with their branch: L131, R573 repeated R800)
that name every one of those terms, ranked by how often: reflections and decompositions are not rounds, and the
R533 design missed `reflection_20261125_decay.md` that way (self-review 5).

usage: python scripts/seen_rounds.py --venues kraken,hyperliquid --start 2026-10-01 --end 2026-11-17 [--all]
       python scripts/seen_rounds.py --pages kraken hyperliquid dispersion [--top 15]
"""
import argparse
import csv
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RANGE = re.compile(r"(20\d\d-\d\d-\d\d)\s*(?:\.\.|to|→|–|-)\s*(20\d\d-\d\d-\d\d)")
VENUE = {  # names that are also lab words get a stricter pattern ("gate 0", "gate 1" are not Gate.io)
    "gate": r"gate\.io|gateio|gate_hist|gate_usdt|_usdt\b|\bgate\s*\+|\+\s*gate\b|\bgate\s+(?:perp|leg|book|funding|contract)",
}


def venue_re(v):
    return re.compile(VENUE.get(v.lower(), rf"\b{re.escape(v)}\b"), re.I)


def ranges(text):
    return [(a, b) for a, b in RANGE.findall(text) if a <= b]


def scan(rows, venues, start, end, root=ROOT):
    out = []
    for r in rows:
        if r["date"] and r["date"] < start:
            continue
        p = root / r["path"] / "PREREG.md" if r["path"] else None
        text = r["title"] + " " + r["notes"] + " " + (p.read_text(errors="ignore") if p and p.exists() else "")
        hit = [v for v in venues if venue_re(v).search(text)]
        if not hit:
            continue
        over = [f"{a}..{b}" for a, b in ranges(text) if a <= end and b > start]  # an end on the start day is usually exclusive
        out.append({"id": r["id"], "date": r["date"], "lane": r["lane"], "verdict": r["verdict"], "venues": hit,
                    "overlap": sorted(set(over))})
    return sorted(out, key=lambda x: (not x["overlap"], -len(x["venues"]), x["id"]))


def pages(terms, root=ROOT, top=15):
    """Written pages naming every term, ranked by total mentions: [(path, count)]."""
    files = [f for g in ("docs/**/*.md", "experiments/*/PREREG.md", "experiments/*/FINDINGS.md") for f in root.glob(g)]  # every written page (docs subfolders other than reviews/strategies were missed until 2026-12-14)
    out = []
    for f in sorted(set(files)):
        text = f.read_text(errors="ignore")
        counts = [len(venue_re(t).findall(text)) for t in terms]
        if all(counts):
            out.append((str(f.relative_to(root)), sum(counts)))
    return sorted(out + elsewhere(terms, root), key=lambda x: -x[1])[:top]


def elsewhere(terms, root=ROOT):
    """The same on every remote branch, for pages this checkout does not have: [(branch:path, count)]. A page on several branches is given once."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True).stdout.splitlines()  # noqa: E731
    here = {f.name for f in root.glob("docs/**/*.md")}         # a page that only moved is not another page
    seen, out = set(), []
    for ref in git("for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/remotes/origin"):
        hits = [dict(line.removeprefix(f"{ref}:").rsplit(":", 1) for line in
                     git("grep", "-c", "-i", "-P", venue_re(t).pattern, ref, "--", "docs/*.md", "experiments/*/PREREG.md", "experiments/*/FINDINGS.md")) for t in terms]
        for path in set.intersection(*map(set, hits)) if hits else ():
            if path not in seen and not (root / path).exists() and not (path.startswith("docs/") and Path(path).name in here):
                seen.add(path)
                out.append((f"{ref}:{path}", sum(int(h[path]) for h in hits)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--venues")
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--pages", nargs="+", help="terms a written page must all name, separated by commas or spaces")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--all", action="store_true", help="also list rounds with no overlapping date range")
    a = ap.parse_args()
    if a.pages:
        terms = [w for x in a.pages for w in x.split(",") if w]
        found = pages(terms, top=a.top)
        if not found:
            print(f"no page names all of {terms}: try fewer terms, or their other names (bitcoin / BTC, trend / momentum)")
        for path, n in found:
            print(f"{n:4d}  {path}")
        if not a.venues:
            return
    elif not a.venues:
        ap.error("give --venues, --pages or both")
    with open(ROOT / "registry" / "rounds.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    for x in scan(rows, a.venues.split(","), a.start, a.end):
        if x["overlap"] or a.all:
            print(f"{x['id']} {x['date']} {x['lane']} [{x['verdict']}] venues={','.join(x['venues'])} "
                  f"{'OVERLAP ' + ' '.join(x['overlap'][:4]) if x['overlap'] else ''}")


if __name__ == "__main__":
    main()
