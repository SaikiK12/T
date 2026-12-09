"""Backup runner of the December forward reads (audit plan P0-6), so that a read happens on time even if the session
that holds the scheduled check-ins is gone. Run daily by .github/workflows/claude-december-reads.yml.

For each read below whose start date has come, it first counts the lane's scored days with the read's own `series`
(the count only; nothing else is printed or written). It runs the read only once that count reaches the read's first
look, so a read never shows interim statistics before its PREREG allows. The read's JSON goes to
docs/reviews/december_reads/<RID>_<UTC date>.json, and only when its verdict differs from the last one written for that
read, so a file marks a look reached or a verdict changed. A short status of every read (dates and counts, no
statistic) goes to docs/reviews/december_reads/status.json.

Reads covered (dates from the scheduled check-ins and docs/reviews/repo_audit_plan_20261208.md, P0-6):
- R523 scripts/read_combined_gap_fast.py   (prints the count and the verdict only)    from 2026-12-13, 20 common days
- R527 scripts/read_combined_gap3_fast.py  (prints the count and the verdict only)    from 2026-12-15, 20 common days
- R510 scripts/read_xfund_eea_fast.py --look 1|2  (R509's scored days)                 from 2026-12-19, 30 then 45
- R512 scripts/read_xfund_eea3_fwd.py      (its daily monitor decides from day 30)     from 2026-12-19, 30
- R514 scripts/forward_passive_kraken.py --read  (days of H = 1 h evaluations)        from 2026-12-19, 30
- R521 scripts/read_xfund_dhl_fast.py      (R520's scored days)                        from 2026-12-21, 30
R546 (frozen 117df815) is not run here: it runs by hand right after R514's read, by its own runner.

usage: python scripts/december_reads_backup.py [--dry-run] [--today YYYY-MM-DD]
       --dry-run prints the status (dates and counts only) and writes nothing.
"""
import argparse
import contextlib
import io
import json
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "reviews" / "december_reads"
sys.path.insert(0, str(ROOT))


def _count_r523():
    return None          # the script prints only its count and verdict, so no gate is needed


def _count_r510():
    from scripts import read_xfund_eea_fast as m
    return len(m.series())


def _count_r512():
    from scripts import read_xfund_eea3_fwd as m
    return len(m.series())


def _count_r514():
    from scripts import forward_passive_kraken as m
    with contextlib.redirect_stdout(io.StringIO()):
        return int(m.read(h=1)["days"])


def _count_r521():
    from scripts import read_xfund_dhl_fwd as m
    return len(m.r512.series(m.LANE, "A"))


# rid, start date, counter (None: no gate), looks [(need, argv)], final verdict words
READS = [
    ("R523", date(2026, 12, 13), _count_r523, [(0, ["scripts/read_combined_gap_fast.py"])]),
    ("R527", date(2026, 12, 15), _count_r523, [(0, ["scripts/read_combined_gap3_fast.py"])]),
    ("R510", date(2026, 12, 19), _count_r510, [(30, ["scripts/read_xfund_eea_fast.py", "--look", "1"]),
                                               (45, ["scripts/read_xfund_eea_fast.py", "--look", "2"])]),
    ("R512", date(2026, 12, 19), _count_r512, [(30, ["scripts/read_xfund_eea3_fwd.py"])]),
    ("R514", date(2026, 12, 19), _count_r514, [(30, ["scripts/forward_passive_kraken.py", "--read"])]),
    ("R521", date(2026, 12, 21), _count_r521, [(30, ["scripts/read_xfund_dhl_fast.py"])]),
]
SILENT = ("RUNNING", "NOT DUE")      # verdicts that mean "no look reached yet": never written

# What each verdict means, in French for the owner, copied from the fixed mapping of
# docs/reviews/december_decision_20261125.md §2 (written before any read). Keys: the rule, then PASS, FAIL, other.
MAPPING_FR = {
    "R523": ("Kraken+HL et Deribit+HL combinés ; règle : NW t ≥ 3,0 et net cumulé > 0",
             "Proposer une mise sur Kraken + Hyperliquid seulement (pas de jambe Deribit).",
             "Pas de mise sur cette lecture ; R510 décide encore la partie Kraken.",
             "Pas encore décidé : attendre la lecture suivante."),
    "R527": ("Trois plateformes sans plancher combinées ; règle : NW t ≥ 3,0 et net cumulé > 0",
             "Comme R523 : Kraken + Hyperliquid seulement, sans Bitfinex ni Deribit.",
             "Comme R523 : pas de mise sur cette lecture.",
             "Pas encore décidé : attendre la lecture suivante."),
    "R510": ("Kraken+HL rapide ; règle : NW t ≥ 2,5 et net cumulé > 0 ; échec si moyenne ≤ 0 ou coupe-circuit de R509",
             "Mise 1 : 2 000 € sur Kraken + Hyperliquid (levier ≤ 1,5x, marge croisée, stop à −25 % de la mise ; "
             "§3 de la page de décision).",
             "Pas de mise Kraken. Le cas d'argent attend le regard à 90 jours de R509 (vers février 2027).",
             "Pas encore : attendre le second regard (45 jours)."),
    "R512": ("Kraken + Hyperliquid + Aster (trois plateformes) ; son moniteur décide à partir de 30 jours",
             "Aucune mise sur cette lecture seule ; les décisions d'échelle viennent aux regards complets (février-mai "
             "2027).",
             "Un échec de R509 ou de son coupe-circuit met fin à toute mise Kraken ; sinon rien ne change.",
             "Rien ne change."),
    "R514": ("Ordres passifs (maker) sur Kraken : mesure d'exécution",
             "Le coût d'exécution baisse ; la décision de mise ne change pas. R546 se lance à la main après.",
             "Le maker n'économise rien : on reste au coût taker mesuré.",
             "Rien ne change."),
    "R521": ("Deribit+HL rapide, financement seul ; règle : NW t ≥ 2,5 et net cumulé > 0",
             "Pas de mise sur ce seul résultat : le financement seul exclut les jambes de prix, qui ont ramené le net "
             "2026 vers 0. Attendre le regard à 90 jours de R520.",
             "Rien ne change.",
             "Rien ne change."),
}


def action_fr(rid, verdict):
    rule, ok, ko, other = MAPPING_FR[rid]
    v = (verdict or "").upper()
    return ok if v.startswith("PASS") else ko if v.startswith("FAIL") else other


def lisezmoi(status, out=OUT):
    """A French page for the owner: each read's state, its last verdict word and what the fixed mapping says."""
    starts = {rid: start for rid, start, _, _ in READS}
    lines = ["# Lectures de décembre : où en est chaque lecture (page écrite par le robot, en français)", "",
             f"Mise à jour : {status['utc']} (UTC). Cette page est réécrite à chaque passage du robot "
             "(`.github/workflows/claude-december-reads.yml`, chaque jour à 09:47 UTC du 13-12 à fin janvier).", "",
             "- **Ce que dit un verdict.** La règle de chaque lecture et l'action sont fixées depuis le 25-11 "
             "(`docs/reviews/december_decision_20261125.md`, §2). Rien ici n'est un ordre : les ordres et l'argent "
             "restent à toi.",
             "- **La mise 1 est une calibration, pas un revenu.** Un regard de 30 jours ne fixe pas le niveau : son "
             "erreur type est d'environ 9,5 points par an (addendum 12-03b).",
             "- **N'y mets que de l'argent dont tu acceptes de perdre la moitié d'un coup** : la faillite d'une "
             "plateforme prend son dépôt, environ la moitié des 2 000 €.", "",
             "| Lecture | Début | État | Jours comptés | Dernier verdict | Règle | Ce que dit la table |",
             "|---|---|---|---|---|---|---|"]
    for rid, rd in status["reads"].items():
        v = rd.get("verdict") or last_written(rid, out) or ""
        state = {"before start": "pas commencée", "gated": "en attente de jours", "run": "lue"}.get(rd["state"],
                                                                                                  rd["state"])
        act = action_fr(rid, v) if v else "Pas encore de verdict."
        lines.append(f"| {rid} | {starts[rid]:%d-%m} | {state} | {rd.get('scored_days') if rd.get('scored_days') is not None else '—'} "
                     f"| {v or '—'} | {MAPPING_FR[rid][0]} | {act} |")
    lines += ["", "Le détail de chaque verdict est dans le fichier `<lecture>_<date>.json` de ce dossier.", ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "LISEZMOI.md").write_text("\n".join(lines))


def verdict_of(rep):
    """The verdict string(s) of a read's JSON, for change detection (R514 nests two)."""
    if isinstance(rep, dict) and "verdict" in rep:
        return str(rep["verdict"])
    if isinstance(rep, dict):
        return "|".join(f"{k}:{verdict_of(v)}" for k, v in sorted(rep.items()) if isinstance(v, dict))
    return ""


def last_written(rid, out=OUT):
    files = sorted(out.glob(f"{rid}_*.json"))
    if not files:
        return None
    return json.loads(files[-1].read_text()).get("verdict")


def run_read(argv):
    r = subprocess.run([sys.executable] + argv, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(argv)} exited {r.returncode}: {r.stderr[-2000:]}")
    return json.loads(r.stdout)


def plan(today, counters=None):
    """[(rid, state, count, argv)] for today: state is 'before start', 'gated', or 'run'."""
    out = []
    for rid, start, counter, looks in READS:
        if today < start:
            out.append((rid, "before start", None, None))
            continue
        n = (counters or {}).get(rid, counter)()
        due = [argv for need, argv in looks if n is None or n >= need]
        out.append((rid, "run" if due else "gated", n, due[-1] if due else None))
    return out


def main(argv=None, runner=run_read, out=OUT, counters=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--today")
    a = ap.parse_args(argv)
    today = date.fromisoformat(a.today) if a.today else datetime.now(timezone.utc).date()
    status, written = {"utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "today": str(today),
                       "reads": {}}, []
    for rid, state, n, cmd in plan(today, counters):
        status["reads"][rid] = {"state": state, "scored_days": n}
        if a.dry_run or state != "run":
            continue
        rep = runner(cmd)
        v = verdict_of(rep)
        status["reads"][rid]["verdict"] = v          # a verdict word, never a statistic
        if any(v.startswith(s) for s in SILENT) or v == last_written(rid, out):
            continue
        out.mkdir(parents=True, exist_ok=True)
        p = out / f"{rid}_{today}.json"
        p.write_text(json.dumps({"rid": rid, "utc": status["utc"], "command": " ".join(cmd), "scored_days": n,
                                 "verdict": v, "report": rep}, indent=1) + "\n")
        written.append(p.name)
    status["written"] = written
    print(json.dumps(status, indent=1))
    if not a.dry_run:
        out.mkdir(parents=True, exist_ok=True)
        (out / "status.json").write_text(json.dumps(status, indent=1) + "\n")
        lisezmoi(status, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
