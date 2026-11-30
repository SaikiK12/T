"""Haircut of the lab's live claims (plan step 5; playbook item 6): each claim's t against Harvey, Liu and Zhu's
t > 3.0 bar and against a Bonferroni bar for the number of trials the lab has run in that claim's family
(`registry/rounds.csv` trials summed through `registry/lane_families.csv`). Bonferroni over correlated trials is
conservative; t > 3 is the field's bar for a new factor. Claims: `registry/live_claims.csv`.

usage: python scripts/registry_haircut.py
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.formulas import bonferroni_t, hlz_pass  # noqa: E402


def family_trials(rounds, families):
    out = {}
    for r in rounds:
        f = families.get(r["lane"], "?")
        out[f] = out.get(f, 0) + int(r["trials"] or 0)
    return out


def main():
    fam = {r["lane"]: r["family"] for r in csv.DictReader(open(ROOT / "registry" / "lane_families.csv"))}
    trials = family_trials(csv.DictReader(open(ROOT / "registry" / "rounds.csv")), fam)
    print("| Claim | Card | Family | t | Family trials | Bonferroni bar (5%, two-sided) | t > 3 (HLZ) | Clears Bonferroni |")
    print("|---|---|---|---|---|---|---|---|")
    for c in csv.DictReader(open(ROOT / "registry" / "live_claims.csv")):
        t, n = float(c["t"]), trials.get(c["family"], 1)
        bar = bonferroni_t(max(n, 1))
        print(f"| {c['claim']} | {c['card']} | {c['family']} | {t:.2f} | {n} | {bar:.2f} | "
              f"{'yes' if hlz_pass(t) else 'no'} | {'yes' if t > bar else 'no'} |")


if __name__ == "__main__":
    main()
