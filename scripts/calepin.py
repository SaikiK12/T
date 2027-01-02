"""The owner's notebook: the few methods that gained, their months, their state now and the day they are checked next (owner, 2026-12-31).

usage: python scripts/calepin.py            writes docs/CALEPIN.md, the front of README.md and the data of docs/calepin.html from registry/calepin.csv
       python scripts/calepin.py --check    fails when one of the three is stale
registry/calepin.csv is made by experiments/companion_v1/results/months.py. The state is a rule, not a feeling: see state()."""
import calendar
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAYS = {("weekend", "2025-12"): 27, ("weekend", "2026-11"): 9, ("people", "2026-12"): 27, ("carry", "2026-11"): 15, ("carry", "2026-12"): 30, ("volunteer", "2026-12"): 27, ("push", "2026-12"): 20} | {(w, m): d for w in ("trend", "insurance", "fear") for m, d in (("2025-12", 24), ("2026-09", 27))}      # days covered in the cut months
WEEKENDS = {"2025-12": 4, "2026-01": 5, "2026-02": 4, "2026-03": 4, "2026-04": 4, "2026-05": 5, "2026-06": 4, "2026-07": 5, "2026-08": 4, "2026-09": 4, "2026-10": 5, "2026-11": 1}  # Fridays 2025-12-05..2026-11-06, the 49 of served.txt
YEAR_WEEKENDS = 45                                                               # run_resting_weekend.YEAR: euros a day = mean a week-end * 45/365 * 0.2
BEFORE = {"push": [(12, -159, "2025-11")]}                                         # months known before the table begins: not drawn, but counted (days, euros, month)
# Headline, rest and red months share one basis. People stay in dollars: FINDINGS prints $.
SHOWN = {"people": "1,91 $", "push": "1,91", "trend": "0,44–0,55"}
# people: winter months of read.txt:6, rest = FINDINGS without October (FINDINGS.md:12)
# push: 82-day book months (FINDINGS.md:12); rest drops November, 52 days left of 82
# trend: FINDINGS.md:17, 0.5 bp a day without June 2026 = 0,10 € on 2,000; month count of 2025-26 is not on the page
BASIS = {
    "people": {"rest": "1,19 $", "red": "1 sur 6", "rest_v": 1.19, "head_v": 1.91},
    "push": {"rest": "−0,83 €", "red": "1 sur 4", "rest_v": -0.83, "head_v": 1.91},
    "trend": {"rest": "0,10 €", "red": "—", "rest_v": 0.10, "head_v": 0.44},
}
LEVERAGE = ("Aucun de ces chiffres n'est encore ramené à levier 1. Le week-end, règle figée de R1425, place 30 % du capital par fill, isolé, à 5 fois, jusqu'à 14 fills "
            "(`experiments/resting_fwd/PREREG.md:13`, `scripts/run_resting_fwd.py:25`). Le rejeu à 700 dollars compte 244 fills sur 49 week-ends "
            "(`experiments/far_still_v1/results/served.txt:4`), soit environ 149 % du capital en notionnel cumulé par week-end, pas une exposition simultanée. "
            "Le compte préparé passe chaque ligne à 8x (`experiments/account_v1/PREREG.md:22`).")
COMMON, CASH = 10, 0.24                                                          # December 2025 to September 2026: months that all the methods to mix have; the bill, euros a day on 2,000
SHORT = "JFMAMJJASOND"
NAMES = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
START, END = "<!-- calepin:start (scripts/calepin.py) -->", "<!-- calepin:end -->"

# id, name, who pays, chance in 100 of passing its next check and of being above zero that day (rows of registry/forecasts.csv, a test compares them), day of that check, what stops it, page
METHODS = [
    ("weekend", "Attendre le week-end", "Quand la Bourse est fermée, des gens pressés paient cher. On laisse des ordres loin du prix et on attend. Le rejeu servi à 700 dollars imprime 4,32 € par jour sur 45 week-ends l'an (served.txt) ; 5,05 venait de diviser les mêmes euros par les jours civils des mois coupés.", ("F881", 43), ("F882", 84), "8 juin 2027", "la plateforme se ferme aux Français, ou la Bourse ouvre pour de bon le week-end", "experiments/far_still_v1/FINDINGS.md"),
    ("people", "L'ordre réservé aux humains", "Sur Paradex, certains ordres ne peuvent être pris que par des gens, pas par des robots. On laisse un ordre pour eux ; dès qu'ils le prennent, on fait l'inverse sur une autre plateforme pour ne rien risquer sur le prix. La lecture figée de R1439 donne 1,91 $ par jour, t 3,02 (prix vieux de 0 à 1 s) ; sans octobre 2025, 1,19 $. Décembre 2025 à mars 2026 viennent de cette lecture (mars −14). D'avril à décembre 2026, faute de lecture figée des deux monnaies, les mois restent le rejeu à 300 ms.", ("F1168", 30), ("F1218", 70), "16 février 2027", "notre robot met plus d'une demi-seconde, ou la plateforme se vide", "experiments/people_patient_v1/FINDINGS.md"),
    ("carry", "Le loyer entre deux plateformes", "Une même monnaie, achetée d'un côté et vendue de l'autre : on encaisse la différence de loyer entre Kraken et Hyperliquid.", ("F1060", 19), ("F1219", 85), "17 février 2027", "le loyer passe sous 0,35 € par jour, ou une plateforme tombe", "experiments/xfund_eea_v1/FINDINGS.md"),
    ("push", "Attraper la secousse", "Sur Hyperliquid, une petite monnaie bouge de 3 % dans l'heure. Un robot pose alors un ordre plus loin, à 8 %, et ressort quatre heures après. Du 30 septembre au 20 décembre 2026, 82 jours jamais regardés : encore 1,91 € par jour, t 0,73, sortie comptée dans les vrais carnets d'ordres. Les mois de ces 82 jours sont +7, +3, +200, −53 : sans novembre, −0,83 € par jour. Sans les cinq meilleurs jours, −0,39. La même règle sur Binance de 2021 à 2025 : +2,79 € par jour en moyenne, mais −1,90 € sur la dernière année.", ("F1230", 27), ("F1231", 90), "2 avril 2027", "les secousses ne reviennent plus, ou la plateforme se ferme aux Français", "experiments/catch_push_v1/FINDINGS.md"),
    ("trend", "Suivre la grande tendance", "Bitcoin et Ether : on suit doucement le mouvement des dernières semaines. Petites pertes, rares gros gains. Depuis 2025 la page des résultats dit 0,44 à 0,55 € par jour, et 0,5 bp (0,10 €) sans juin 2026. 1,11 est la moyenne des seuls mois dessinés ici.", ("F579", 5), ("F578", 50), "2 avril 2027", "le papier de 2027 finit sous zéro ; un mauvais mois ne suffit pas", "experiments/big_trend_v1/FINDINGS.md"),
    ("insurance", "Vendre l'assurance d'une semaine", "Des gens paient pour être protégés d'un gros mouvement des cryptos. On leur vend cette protection quand elle est trop chère. Les mois viennent du livre à quatre monnaies de R592/R593, pas de vrpsell_v2 (NULL). Demande environ 4 000 € pour tenir avec les autres. Les 25 dernières semaines lues : presque rien.", ("F754", 24), ("F756", 67), "5 juillet 2027", "un krach, ou une protection qui coûte trop cher à tenir", "experiments/vol_sale_v1/FINDINGS.md"),
    ("fear", "Acheter la peur du week-end", "Un contrat qui monte quand le marché s'agite, acheté samedi et revendu lundi. Un seul gros mois a fait tout le gain.", ("F778", 25), ("F1220", 50), "5 juillet 2027", "l'aller-retour coûte presque 1 %, ou le contrat est retiré", "experiments/vol_weekend_v1/PREREG.md"),
    ("volunteer", "Reprendre les positions liquidées", "Chez Kraken, des volontaires reçoivent avec un rabais les positions des clients qui n'ont plus assez d'argent pour les tenir. On les revend en quelques secondes.", ("F1117", 24), ("F1221", 60), "2 avril 2027", "moins de 25 grosses positions de ce genre dans le mois : elle dort", "experiments/assignee_fwd/PREREG.md"),
]
ON = {"weekend", "people", "carry", "trend"}                                     # ticked when the page is first opened: the four that 2,000 can hold together in small lots
RULES = ["Garde-en plusieurs à la fois. Sur des dizaines d'années de stratégies publiées, quatre tenues ensemble finissent devant la meilleure du passé 63 fois sur 100.",
         "Ne saute pas chaque mois sur celle qui vient de gagner : sur les mêmes années, ça fait un peu moins bien que de tout garder.",
         "Un mois rouge ne ferme rien. Une méthode sort quand celui qui la payait n'est plus là, quand elle touche sa limite de perte, ou quand son contrôle dit non.",
         "L'argent réel entre après un contrôle réussi sur des jours jamais vus, et par petites sommes."]
BENCH = ["Les ordres du week-end sur les indices, les métaux et les monnaies : 1,18 € par jour sur 20 week-ends jamais lus, 0,38 € sans les trois meilleurs. Contrôle le 8 juin 2027.",
         "Les ordres du week-end sur huit actions d'Asie : la page figée sert un ordre après 1 000 dollars ; ce rejeu donne 0,85 € par jour, t 0,94, sous la barre. 1,38 € est le seuil de 700 dollars choisi après la lecture. On n'y revient que si les actions américaines paient en juin.",
         "Le pari du dimanche soir sur les actions : 0,8 à 1,9 € par jour sur le passé, presque rien depuis mi-septembre. Contrôle le 23 avril 2027. Mêmes week-ends que la première méthode, donc il n'amortit rien.",
         "Le cuivre le dimanche : environ 1 € par jour sur le passé, indécis sur des semaines neuves. Contrôle vers mars 2027.",
         "Vendre une monnaie juste avant que ses créateurs en reçoivent un gros paquet : 0,6 à 1,2 € par jour sur le passé, par grands coups. Contrôle au printemps 2027 au plus tôt.",
         "Un fonds qui double les mouvements d'une action, contre cette action, le week-end : 0,35 € par jour sur le passé. Contrôle le 9 février 2027."]
DEAD = ["Suivre les gros ordres annoncés sur Hyperliquid : gagnait, puis plus rien depuis juillet 2026.",
        "Les mêmes ordres en attente sur les actions d'Asie la nuit : perdants.",
        "Les figures des chartistes : 2 idées sur 23 ont passé un contrôle.",
        "Les ventes publiques de jetons, l'or contre l'or numérique, les actions numériques de Robinhood le week-end : rien à gagner."]


def read(root=ROOT):
    rows = list(csv.DictReader(open(root / "registry/calepin.csv", encoding="utf-8")))
    return [r["month"] for r in rows], {k[0]: [int(r[k[0]]) if r[k[0]] else None for r in rows] for k in METHODS}


def days(month, who=None):
    y, m = map(int, month.split("-"))
    if who == "weekend":
        return WEEKENDS[month]
    return DAYS.get((who, month), calendar.monthrange(y, m)[1])


def state(months, eur, who=None):
    """The last three known months against the whole: (word, tone, euros a day lately, in all, without the best month, first and last of the three months)."""
    known = BEFORE.get(who, []) + [(days(m, who), v, m) for m, v in zip(months, eur) if v is not None]
    scale = YEAR_WEEKENDS / 365 if who == "weekend" else 1                       # same euros-a-day rule as served.txt
    rate = lambda k: scale * sum(x[1] for x in k) / sum(x[0] for x in k)         # noqa: E731
    last, every, best = rate(known[-3:]), rate(known), max(known, key=lambda x: x[1])
    rest, red = rate([x for x in known if x is not best]), sum(x[1] < 0 for x in known)
    when = " à ".join(NAMES[int(known[z][2][5:]) - 1] for z in (-3, -1))
    if last <= CASH:
        word, tone = "En panne.", "bad"
    elif red >= .4 * len(known) or rest <= 0:
        word, tone = "Par à-coups.", ""
    elif len(known) > 3 and last < every / 2:
        word, tone = "S'essouffle.", "bad"
    else:
        word, tone = "En forme.", "good"
    return word, tone, last, every, rest, when


def number(v, d=2):
    return f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def data(root=ROOT):
    months, eur = read(root)
    out = []
    for i, name, who, (_, ok), (_, up), when, kills, page in METHODS:
        word, tone, last, every, rest, span = state(months, eur[i], i)
        known = [v for _, v, _ in BEFORE.get(i, [])] + [v for v in eur[i] if v is not None]
        red, mix = sum(v < 0 for v in known), i != "volunteer"
        headline = SHOWN.get(i, number(every))
        basis = BASIS.get(i)
        shown_rest = basis["rest"] if basis else number(rest) + " €"
        shown_red = basis["red"] if basis else f"{red} sur {len(known)}"
        if i == "push" and basis:
            word, tone = "Par à-coups.", ""
        if shown_red == "—":
            read_txt = "mois rouges : la page donne les années, pas le compte des mois de 2025-2026"
        elif basis:
            nred = int(shown_red.split()[0])
            read_txt = shown_red.replace(" sur ", " mois rouge sur " if nred < 2 else " mois rouges sur ")
        else:
            read_txt = f"{red} {'mois rouge' if red < 2 else 'mois rouges'} sur {len(known)}" + ("" if mix else ". Trop jeune pour être mélangée aux autres.")
        unit = "" if i == "people" else "€ "
        out.append(dict(id=i, name=name, who=who, eur=eur[i], state=word, tone=tone, mix=mix, on=i in ON, kills=kills, page=page, last=last, every=every, rest=rest, red=red, known=len(known), ok=ok, up=up, when=when, shown=headline, shown_rest=shown_rest, shown_red=shown_red,
                        now=f"{headline} {unit}par jour sur le passé, {shown_rest} sans son meilleur mois, {number(last)} € {"d'" if span[0] in "ao" else "de "}{span}.",
                        next=f"Contrôle le {when} : {ok} chances sur 100 de le réussir, {up} d'être au moins en gain.",
                        read=read_txt))
    return dict(months=months, letters=[SHORT[int(m[5:]) - 1] for m in months], common=COMMON, days=sum(calendar.monthrange(*map(int, m.split("-")))[1] for m in months[:COMMON]), methods=out, rules=RULES, bench=BENCH, dead=DEAD,
                top="Aujourd'hui, rien n'est misé : aucune méthode n'a encore passé la règle d'argent. Voici celles qui ont gagné sur le passé, et comment elles vont.",
                foot="Gains recalculés sur d'anciens prix, frais comptés, sans ordre réel ; euros et dollars comptés pareil. Presque tous ces mois ont servi à choisir les règles, donc attends-toi à moins. En forme : les trois derniers mois connus gagnent au moins la moitié de l'habitude. S'essouffle : moins que ça. Par à-coups : quatre mois rouges sur dix, ou tout le gain dans un seul mois. En panne : pas mieux que l'argent qui dort. Réussir un contrôle demande plus qu'être en gain : le gain doit être trop grand pour venir du hasard.")


HOW = ("**Comment lire.** Ce sont des calculs sur d'anciens prix, frais comptés, sans ordre réel. Presque tous ces mois ont servi à choisir les règles : attends-toi à moins. Le week-end compte comme le rejeu : euros d'un week-end × 45/365. "
       "*En forme* : les trois derniers mois connus gagnent au moins la moitié de l'habitude ; *s'essouffle* : moins que ça ; *par à-coups* : beaucoup de mois rouges, ou un seul mois fait tout. *Chances* : l'estimation, écrite d'avance, que le prochain contrôle, sur des "
       "jours que personne n'a encore vus, dise oui.")


def table(d, link):
    rows = ["| Méthode | € par jour, passé | Sans son meilleur mois | Mois rouges | État | Prochain contrôle | Chances de le réussir |", "|---|---|---|---|---|---|---|"]
    for m in d["methods"]:
        rows.append(f"| [{m['name']}]({link}{m['page']}) | {m['shown']} | {m['shown_rest']} | {m['shown_red']} | {m['state'].rstrip('.')} | {m['when']} | {m['ok']} sur 100 |")
    return "\n".join(rows)


def pages(root=ROOT):
    """{path: whole text it should have}"""
    d = data(root)
    months = ["| Mois | " + " | ".join(m["name"] for m in d["methods"]) + " |", "|---|" + "---|" * len(d["methods"])]
    months += [f"| {k} | " + " | ".join("" if m["eur"][i] is None else str(m["eur"][i]).replace("-", "−") for m in d["methods"]) + " |" for i, k in enumerate(d["months"])]
    bullets = lambda x: "\n".join(f"- {t}" for t in x)                           # noqa: E731
    note = "\n\n".join(["# Le calepin : les méthodes qui ont gagné", d["top"] + " Sur 2 000 €, l'argent qui dort donne 0,24 € par jour.", LEVERAGE, table(d, "../"), HOW, "## Mois par mois, en euros sur 2 000 €", "\n".join(months), "## Ce que fait chacune",
                        bullets(f"**{m['name']}.** {m['who']} Ce qui l'arrête : {m['kills']}." for m in d["methods"]), "## Comment choisir", bullets(RULES), "## En réserve", bullets(BENCH), "## Déjà essayées, à ne pas refaire", bullets(DEAD),
                        d["foot"] + " Page générée par `python scripts/calepin.py` ; la version à cocher est `docs/calepin.html`."]) + "\n"
    front, html = (root / "README.md").read_text(encoding="utf-8"), (root / "docs/calepin.html").read_text(encoding="utf-8")
    short = f"{START}\n{d['top']} Sur 2 000 €, l'argent qui dort donne 0,24 € par jour.\n\n{LEVERAGE}\n\n{table(d, '')}\n\n{HOW}\n\n[Le calepin entier : mois par mois, comment choisir, ce qui est en réserve](docs/CALEPIN.md)\n{END}"
    front = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _: short, front, flags=re.S)
    keep = {k: v for k, v in d.items()} | {"methods": [{k: v for k, v in m.items() if k not in ("last", "every", "rest", "red", "known", "ok", "up", "when", "page", "shown", "shown_rest", "shown_red")} for m in d["methods"]]}
    html = re.sub(r"/\*data\*/.*?/\*end\*/", lambda _: "/*data*/" + json.dumps(keep, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "/*end*/", html, flags=re.S)
    return {"docs/CALEPIN.md": note, "README.md": front, "docs/calepin.html": html}


if __name__ == "__main__":
    want = pages()
    stale = [p for p, t in want.items() if not (ROOT / p).exists() or (ROOT / p).read_text(encoding="utf-8") != t]
    if "--check" in sys.argv:
        sys.exit(f"stale: {stale}; run python scripts/calepin.py" if stale else 0)
    for p in stale:
        (ROOT / p).write_text(want[p], encoding="utf-8", newline="\n")
    print("written:", stale or "nothing, already up to date")
