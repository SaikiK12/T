"""Write docs/guides/PORTEFEUILLE.fr.md from research/portfolio/board.csv. `--check`: fail if the page is stale."""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "research" / "portfolio" / "board.csv"
PAGE = ROOT / "docs" / "guides" / "PORTEFEUILLE.fr.md"
GROUPS = [("actif", "Les paris en lice"), ("sans-risque", "Gagner sans hasard"), ("detenir", "Détenir, sans trader"),
          ("en-perte", "En perte sur du neuf"), ("mort", "Sortis du portefeuille")]

HEAD = """# Le portefeuille vivant : les paris, leurs gains, quand les changer

[Accueil](../../README.md) · [Fiches](../STRATEGY_BOOK.md) · [Statut](../STATUS.md) · [Découverte](DECOUVERTE.fr.md)

Page générée par `python scripts/portfolio_board.py` depuis [board.csv](../../research/portfolio/board.csv). On la
met à jour aux dates de lecture prévues, pas tous les jours : regarder chaque jour pousse à courir après la chance.
Les gains sont par jour sur 2 000 €, sur papier. Le cash rapporte environ 0,24 € par jour (bons du Trésor américain).

## En bref
- **Argent réel : rien sur les paris.** Aucun n'a assez de preuve en avant.
- **Le seul gain sans hasard :** les primes de bienvenue, la première année.
- **Les deux meilleurs en lice, le carry et le retour du week-end, faiblissent tous les deux.** C'est pour ça
  que la recherche continue à en chercher d'autres.
"""

RULES = """## Les règles du portefeuille
1. **Entrer :** un pari reçoit de l'argent seulement après une lecture en avant réussie, au montant que dit
   l'allocateur.
2. **Cumuler** les familles différentes : leurs mauvais mois ne tombent pas ensemble.
3. **Échanger** seulement dans la même famille, et lentement : passer à la meilleure des 3 derniers mois si son avance
   paie le changement. Sur les mois passés du carry : 0,59 € par jour contre 0,39 à parts égales ; courir après la
   meilleure semaine, 0,21 ([règle mesurée](../methods/decision_rules.md), ligne 8).
4. **Changer en quatre fois,** une tranche par semaine : le jour choisi peut à lui seul faire paraître un pari
   meilleur qu'un autre ([« timing luck »](https://www.thinknewfound.com/rebalance-timing-luck)).
5. **Sortir sur la cause,** pas sur un mauvais mois : la règle qui paie a changé, le payeur est parti, ou la règle
   d'arrêt écrite d'avance se déclenche.
6. **Ne pas courir après ce qui vient de marcher.** En vrai, le gain de la technique « acheter les gagnants » est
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


def render(data: list[dict]) -> str:
    out = [HEAD]
    unknown = {r["etat"] for r in data} - {g for g, _ in GROUPS}
    if unknown:
        raise ValueError(f"unknown state(s): {sorted(unknown)}")
    for state, title in GROUPS:
        part = [r for r in data if r["etat"] == state]
        if not part:
            continue
        out.append(f"## {title}\n")
        out.append("| Pari | € par jour sur 2 000 € | Preuve | Tendance | Ce qui le tue | Prochaine lecture | Voir |")
        out.append("|---|---|---|---|---|---|---|")
        for r in part:
            out.append("| " + " | ".join([f"**{cell(r['pari'])}** ({cell(r['famille'])})", cell(r["eur_jour_2000"]),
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
