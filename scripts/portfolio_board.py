"""Write docs/guides/PORTEFEUILLE.fr.md from research/portfolio/board.csv. `--check`: fail if the page is stale."""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import run_x_conviction as conviction  # noqa: E402

BOARD = ROOT / "research" / "portfolio" / "board.csv"
PAGE = ROOT / "docs" / "guides" / "PORTEFEUILLE.fr.md"
GROUPS = [("actif", "Les paris en lice"), ("sans-risque", "Gagner sans hasard"), ("detenir", "Détenir, sans trader"),
          ("en-perte", "En perte sur du neuf"), ("mort", "Sortis du portefeuille")]

HEAD = """# Le portefeuille vivant : les paris, leurs gains, quand les changer

[Accueil](../../README.md) · [Fiches](../STRATEGY_BOOK.md) · [Statut](../STATUS.md) · [Découverte](DECOUVERTE.fr.md)

Page générée par `python scripts/portfolio_board.py` depuis [board.csv](../../research/portfolio/board.csv). On la
met à jour aux dates de lecture prévues, pas tous les jours : regarder chaque jour pousse à courir après la chance.
Les gains sont par jour sur 2 000 €, sur papier. Le cash rapporte environ 0,24 € par jour (bons du Trésor américain).
**Confiance :** la chance écrite que la prochaine lecture du pari dise oui. Les barres diffèrent : pour la tendance,
« oui » veut seulement dire au-dessus de zéro.
Pour le carry et la nuit de Séoul, elle est recalculée chaque lundi à partir des données publiées
([règle](../../scripts/update_conviction.py)) ; les autres paris attendent encore leurs premières données.

## En bref
- **Argent réel : rien sur les paris.** Aucun n'a assez de preuve en avant.
- **Le seul gain sans hasard :** les primes de bienvenue, la première année.
- **Les deux meilleurs en lice, le carry et le retour du week-end, faiblissent tous les deux.** C'est pour ça
  que la recherche continue à en chercher d'autres.
"""

RULES = """## Les règles du portefeuille
1. **Entrer :** un pari reçoit de l'argent seulement après une lecture en avant réussie et la
   [règle d'argent](../../lab/money.py) (moyenne à 2 erreurs types au-dessus de zéro, pire perte imaginée
   ajoutée), au montant que dit l'allocateur.
2. **Cumuler** les familles différentes : leurs mauvais mois ne tombent pas ensemble.
3. **Échanger** seulement dans la même famille, et lentement : passer à la meilleure des 3 derniers mois si son avance
   paie le changement. Sur les mois passés du carry : 0,59 € par jour contre 0,39 à parts égales ; courir après la
   meilleure semaine, 0,21 ([règle mesurée](../methods/decision_rules.md), ligne 8).
4. **Changer en quatre fois,** une tranche par semaine : le jour choisi peut à lui seul faire paraître un pari
   meilleur qu'un autre ([« timing luck »](https://www.thinknewfound.com/rebalance-timing-luck)).
5. **Miser selon la confiance :** la mise est la part de la mise maximale de la fiche égale à la confiance écrite
   (la chance que la prochaine lecture dise oui), mise à jour à chaque information ; jamais de x3 fixe, et zéro si les
   coûts mangent l'espérance. Sur papier, comparé à des mises égales
   ([R945](../../experiments/x_conviction_v1/PREREG.md)).
6. **Sortir sur la cause,** pas sur un mauvais mois : la règle qui paie a changé, le payeur est parti, ou la règle
   d'arrêt écrite d'avance se déclenche.
7. **Ne pas courir après ce qui vient de marcher.** En vrai, le gain de la technique « acheter les gagnants » est
   presque nul ([Arnott et al.](https://quantpedia.com/autumn-readings-about-factor-investing/)), et choisir les paris
   les moins suivis n'a pas fait mieux ([Lee 2025](https://arxiv.org/html/2512.11913v1)).
"""


def rows() -> list[dict]:
    with BOARD.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def cell(text: str) -> str:
    return text.replace("|", "/")


def links(source: str) -> str:
    return " ".join(f"[{i}](../../{p})" for i, p in enumerate(source.split(";"), 1))


def confidence() -> dict:
    """{bet: latest written probability} for R945's bets (the frozen row, or its latest R945-<bet> update)."""
    bets = conviction.read_csv(conviction.LANE / "bets.csv")
    forecasts = conviction.read_csv(ROOT / "registry" / "forecasts.csv")
    return {k: p1 for k, (_, p1) in conviction.probabilities(bets, forecasts, {}).items()}


def render(data: list[dict]) -> str:
    conf = confidence()
    out = [HEAD]
    unknown = {r["etat"] for r in data} - {g for g, _ in GROUPS}
    if unknown:
        raise ValueError(f"unknown state(s): {sorted(unknown)}")
    for state, title in GROUPS:
        part = [r for r in data if r["etat"] == state]
        if not part:
            continue
        out.append(f"## {title}\n")
        out.append("| Pari | € par jour sur 2 000 € | Confiance | Preuve | Tendance | Ce qui le tue | Prochaine lecture | Voir |")
        out.append("|---|---|---|---|---|---|---|---|")
        for r in part:
            out.append("| " + " | ".join([f"**{cell(r['pari'])}** ({cell(r['famille'])})", cell(r["eur_jour_2000"]),
                                          f"{100 * conf[r['pari_suivi']]:.0f} %" if r["pari_suivi"] in conf else "-",
                                          cell(r["preuve"]), cell(r["tendance"]), cell(r["ce_qui_le_tue"]),
                                          cell(r["prochaine_lecture"]), links(r["source"])]) + " |")
        out.append("")
    out.append("## Qui paie chaque pari\n")
    out += [f"- **{r['pari']} :** {r['qui_paie']}." for r in data if r["etat"] in ("actif", "sans-risque", "detenir")]
    out.append("")
    out.append(RULES)
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    page = render(rows())
    if a.check:
        ok = PAGE.exists() and PAGE.read_text(encoding="utf-8") == page
        print("Portfolio page matches board.csv." if ok else "Portfolio page is stale: run scripts/portfolio_board.py")
        return 0 if ok else 1
    PAGE.write_text(page, encoding="utf-8")
    print(f"wrote {PAGE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
