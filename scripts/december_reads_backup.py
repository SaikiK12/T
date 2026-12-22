"""Backup runner of the December forward reads (audit plan P0-6), so that a read happens on time even if the session
that holds the scheduled check-ins is gone. Run daily by .github/workflows/claude-december-reads.yml.

For each read below whose start date has come, it first counts the lane's scored days with the read's own `series`
(the count only; nothing else is printed or written). It runs the read only once that count reaches the read's first
look, so a read never shows interim statistics before its PREREG allows. The read's JSON goes to
docs/reviews/december_reads/<RID>_<UTC date>.json, and only when its verdict differs from the last one written for that
read, so a file marks a look reached or a verdict changed. A short status of every read (dates and counts, no
statistic) goes to docs/reviews/december_reads/status.json.

Reads covered (dates from the scheduled check-ins and docs/archive/repo_audit_plan_20261208.md, P0-6):
- R523 scripts/read_combined_gap_fast.py   (prints the count and the verdict only)    from 2026-12-13, 20 common days
- R527 scripts/read_combined_gap3_fast.py  (prints the count and the verdict only)    from 2026-12-15, 20 common days
- R527-30 scripts/read_gap3_fast_30d.py  (R527's 30-day look, addendum 2026-12-15)     from 2026-12-25, 30 common days
R523, R527 and R527-30 have no count gate: their scripts print only the count and the verdict, and stay RUNNING
(never written) until their look is reached.
- R510 scripts/read_xfund_eea_fast.py --look 1|2  (R509's scored days)                 from 2026-12-19, 30 then 45
- R512 scripts/read_xfund_eea3_fwd.py      (its daily monitor decides from day 30)     from 2026-12-19, 30
- R514 scripts/forward_passive_kraken.py --read  (days of H = 1 h evaluations)        from 2026-12-19, 30
- R521 scripts/read_xfund_dhl_fast.py      (R520's scored days)                        from 2026-12-21, 30
- R509 scripts/read_xfund_eea_fwd.py --look 1|2  (its scored days)                     from 2027-02-01, 90 then 180
- R520 scripts/read_xfund_dhl_fwd.py       (its scored days; looks 90 and 180 inside)  from 2027-02-01, 90
- R524 scripts/read_xfund_bfx_fwd.py       (its scored days; looks 90 and 180 inside)  from 2027-02-01, 90
R546 (frozen 117df815) is not run here: it runs by hand right after R514's read, by its own runner.
The full looks (R509, R520, R524) were added on 2026-12-09, after a room audit, so that they run without a session;
the workflow runs daily to the end of July 2027.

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


def _count_r509():
    from scripts import read_xfund_eea_fwd as m
    return len(m.series())


def _count_r524():
    from scripts import read_xfund_bfx_fwd as m
    return len(m.r520.r512.series(m.LANE, "A"))


# rid, start date, counter (None: no gate), looks [(need, argv)], final verdict words
READS = [
    ("R523", date(2026, 12, 13), _count_r523, [(0, ["scripts/read_combined_gap_fast.py"])]),
    ("R527", date(2026, 12, 15), _count_r523, [(0, ["scripts/read_combined_gap3_fast.py"])]),
    ("R527-30", date(2026, 12, 25), _count_r523, [(0, ["scripts/read_gap3_fast_30d.py"])]),
    ("R510", date(2026, 12, 19), _count_r510, [(30, ["scripts/read_xfund_eea_fast.py", "--look", "1"]),
                                               (45, ["scripts/read_xfund_eea_fast.py", "--look", "2"])]),
    ("R512", date(2026, 12, 19), _count_r512, [(30, ["scripts/read_xfund_eea3_fwd.py"])]),
    ("R514", date(2026, 12, 19), _count_r514, [(30, ["scripts/forward_passive_kraken.py", "--read"])]),
    ("R521", date(2026, 12, 21), _count_r521, [(30, ["scripts/read_xfund_dhl_fast.py"])]),
    ("R509", date(2027, 2, 1), _count_r509, [(90, ["scripts/read_xfund_eea_fwd.py", "--look", "1"]),
                                             (180, ["scripts/read_xfund_eea_fwd.py", "--look", "2"])]),
    ("R520", date(2027, 2, 1), _count_r521, [(90, ["scripts/read_xfund_dhl_fwd.py"])]),
    ("R524", date(2027, 2, 1), _count_r524, [(90, ["scripts/read_xfund_bfx_fwd.py"])]),
]
SILENT = ("RUNNING", "NOT DUE")      # verdicts that mean "no look reached yet": never written
SCALE = ("Décision d'échelle au seuil du §1 : aller au-delà de la mise 1 demande un gain mesuré d'au moins environ "
         "5 % par an après décroissance. Un PASS seul ne suffit pas.")

# What each verdict means, in French for the owner, copied from the fixed mapping of
# docs/archive/december_decision_20261125.md §2 (written before any read). Keys: the rule, then PASS, FAIL, other.
MAPPING_FR = {
    "R523": ("Kraken+HL et Deribit+HL combinés ; règle : NW t ≥ 3,0 et net cumulé > 0",
             "Proposer une mise sur Kraken + Hyperliquid seulement (pas de jambe Deribit).",
             "Pas de mise sur cette lecture ; R510 décide encore la partie Kraken.",
             "Pas encore décidé : attendre le regard à 30 jours communs."),
    "R527": ("Trois plateformes sans plancher combinées ; règle : NW t ≥ 3,0 et net cumulé > 0",
             "Comme R523 : Kraken + Hyperliquid seulement, sans Bitfinex ni Deribit.",
             "Comme R523 : pas de mise sur cette lecture.",
             "Pas encore décidé : attendre le regard à 30 jours communs."),
    "R527-30": ("R527, regard à 30 jours communs (addendum du 15-12) ; règle : NW t ≥ 3,0 et net cumulé > 0 sur les 30 "
                "premiers jours ; coupe-circuit d'une jambe sur toute la série",
                "Mise 1 sur Kraken + Hyperliquid seulement, comme R510, si R510 ne l'a pas déjà libérée : au plus "
                "le plus petit de 2 000 $ (plafond des PREREG) et 2 000 € ; Kraken 1x (1,5x seulement à la "
                "maintenance EEA de 5 %), Hyperliquid ≤ 1,5x, marge croisée ; arrêts du §3 (−25 % de la mise, "
                "coupe-circuit de R509, net réalisé sous +0,5 % par mois deux mois de suite).",
                "Pas de mise sur R527 ; un coupe-circuit arrête aussi une mise en cours.",
                "Pas encore : le regard attend son 30e jour commun."),
    "R510": ("Kraken+HL rapide ; règle : NW t ≥ 2,5 et net cumulé > 0 ; échec si moyenne ≤ 0 ou coupe-circuit de R509",
             "Mise 1 : au plus le plus petit de 2 000 $ (plafond des PREREG) et 2 000 €, sur Kraken + Hyperliquid "
             "(Kraken 1x, 1,5x seulement à la maintenance EEA de 5 % ; Hyperliquid ≤ 1,5x ; marge croisée ; arrêts "
             "du §3 de la page de décision : −25 % de la mise, coupe-circuit de R509, net sous +0,5 % par mois deux "
             "mois de suite), une fois que tu as confirmé ton accès aux dérivés Kraken EEA (PREREG de "
             "R510, l. 49).",
             "Pas de mise Kraken. Le cas d'argent attend le regard à 90 jours de R509 (vers février 2027).",
             "Pas encore : attendre le second regard (45 jours)."),
    "R512": ("Kraken + Hyperliquid + Aster (trois plateformes) ; son moniteur décide chaque jour, du jour 30 au jour 180",
             "Son PREREG (l. 68) prévoit un plan de petite mise gelé, après confirmation de tes accès Kraken EEA et "
             "Aster. La table du 25-11 ne prévoyait de décision d'échelle qu'aux regards complets ; la règle la plus "
             "stricte s'applique : pas de mise sur ce seul verdict, la mise 1 reste celle de R510.",
             "R512 échoue : pas de mise à trois plateformes. La mise Kraken + Hyperliquid dépend de R510 et de R509.",
             "Rien ne change."),
    "R514": ("Ordres passifs (maker) sur Kraken : mesure d'exécution (verdict à H = 1 h)",
             "Pas une preuve d'économie : la règle de R514 compte des bougies qui commencent avant l'ordre (R544), et "
             "elle est relue chaque jour de 30 à 60. R546 (à la main, juste après) décide ; la mise ne change pas.",
             "Le maker n'économise rien : on reste au coût taker mesuré.",
             "Rien ne change."),
    "R521": ("Deribit+HL rapide, financement seul ; règle : NW t ≥ 2,5 et net cumulé > 0",
             "Pas de mise sur ce seul résultat : le financement seul exclut les jambes de prix, qui ont ramené le net "
             "2026 vers 0. Attendre le regard à 90 jours de R520.",
             "Rien ne change.",
             "Rien ne change."),
    "R509": ("Kraken + Hyperliquid, regards complets (90 puis 180 jours) ; règle : NW t ≥ 2,5 et net cumulé > 0",
             SCALE, "Fin de toute mise Kraken (règle fixe de la page de décision).",
             "Pas encore : le regard à 180 jours décide."),
    "R520": ("Deribit + Hyperliquid, regards complets (90 puis 180 jours) ; règle : NW t ≥ 2,5 au premier, ≥ 2,0 au "
             "second", SCALE + " Pas de mise Deribit automatique.", "Pas de mise Deribit.",
             "Pas encore : le regard à 180 jours décide."),
    "R524": ("Binance + Bitfinex, regards complets (90 puis 180 jours) ; règle : NW t ≥ 2,5 et net cumulé > 0",
             SCALE + " Pas de mise Bitfinex automatique.", "Pas de mise Bitfinex.",
             "Pas encore : le regard à 180 jours décide."),
}
# Verdict words with their own text (the audit of 2026-12-09): a word that is neither PASS nor FAIL.
OTHER_FR = {
    ("R527-30", "NOT CONFIRMED"): "Pas de mise sur R527 ; R510 et les regards de R509 décident la partie Kraken.",
    ("R527", "PASS"): "Pas de mise sur ce regard à 20 jours : la règle du 26-11 (Harvey) en fait une seconde période. "
                      "Le regard à 30 jours (R527-30, vers le 25-12) ou R510 décide la mise 1.",
    ("R510", "NO EARLY PASS"): "Pas de mise rapide : les regards de R509 (90 jours, vers février 2027) décident.",
    ("R523", "NO EARLY PASS"): "Pas de mise sur cette lecture ; R510 décide encore la partie Kraken.",
    ("R527", "NO EARLY PASS"): "Pas de mise sur cette lecture ; R510 décide encore la partie Kraken.",
}


def action_fr(rid, verdict):
    """The fixed action for a verdict word. R514's JSON nests two horizons: H = 1 h decides (its PREREG)."""
    rule, ok, ko, other = MAPPING_FR[rid]
    v = (verdict or "").upper()
    if rid == "R514" and "H1:" in v:
        v = v.split("H1:", 1)[1].split("|", 1)[0]
    for (r, word), text in OTHER_FR.items():
        if r == rid and v.startswith(word):
            return text
    return ok if v.startswith("PASS") else ko if v.startswith("FAIL") else other


def lisezmoi(status, out=OUT):
    """A French page for the owner: each read's state, its last verdict word and what the fixed mapping says."""
    starts = {rid: start for rid, start, _, _ in READS}
    lines = ["# Lectures de décembre : où en est chaque lecture (page écrite par le robot, en français)", "",
             f"Mise à jour : {status['utc']} (UTC). Cette page est réécrite à chaque passage du robot "
             "(`.github/workflows/claude-december-reads.yml`, chaque jour à 09:47 UTC du 13-12-2026 à fin juillet "
             "2027 ; les regards complets de R509, R520 et R524 commencent en février).", "",
             "- **Ce que dit un verdict.** La règle de chaque lecture et l'action sont fixées depuis le 25-11 "
             "(`docs/archive/december_decision_20261125.md`, §2). Rien ici n'est un ordre : les ordres et l'argent "
             "restent à toi.",
             "- **La mise 1 est une calibration, pas un revenu.** Un regard de 30 jours ne fixe pas le niveau : son "
             "erreur type est d'environ 9,5 points par an (addendum 12-03b).",
             "- **N'y mets que de l'argent dont tu acceptes de perdre la moitié d'un coup** : la faillite d'une "
             "plateforme prend son dépôt, environ la moitié de la mise.",
             "- **Un FAIL qui suit un PASS l'emporte.** Les lecteurs de R523 et R527 appliquent le coupe-circuit "
             "d'une jambe même après un PASS, alors que leur PREREG dit qu'un verdict est final. Le plus prudent "
             "s'applique : la page montre le dernier verdict, et un coupe-circuit arrête la mise (décidé le 09-12, "
             "avant toute lecture).",
             "- **Si une lecture plante,** son état est « erreur » ici, les autres lectures continuent, et le robot "
             "finit en échec pour que l'erreur se voie dans GitHub Actions.", "",
             "| Lecture | Début | État | Jours comptés | Dernier verdict | Règle | Ce que dit la table |",
             "|---|---|---|---|---|---|---|"]
    for rid, rd in status["reads"].items():
        v = rd.get("verdict") or last_written(rid, out) or ""
        state = {"before start": "pas commencée", "gated": "en attente de jours", "run": "lue",
                 "error": "erreur"}.get(rd["state"], rd["state"])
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
    status, written, errors = {"utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "today": str(today),
                               "reads": {}}, [], []
    for rid, state, n, cmd in plan(today, counters):
        status["reads"][rid] = {"state": state, "scored_days": n}
        if a.dry_run or state != "run":
            continue
        try:
            rep = runner(cmd)
        except Exception as e:          # one read's failure must not stop the others (audit 2026-12-09, M8)
            status["reads"][rid].update(state="error", error=str(e)[-300:])
            errors.append(rid)
            continue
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
    if errors:
        print(f"reads that failed: {', '.join(errors)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
