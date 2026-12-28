"""What the lab's positive results have in common: rates by the codes of research/portfolio/trame_codes.csv.

type: C a payment written in a formula or premium, G two claims on the same thing that something closes, F a forced or
scheduled event, P predicting direction from past data, L liquidity provision. freq: H daily or intraday, L weekly or
slower. niche: 1 new, small or restricted market. outcome: Y positive on data not used to choose, y positive on seen
data only, w undecided or faded, N null. Codes were set from each round's question, then matched to its FINDINGS.
"""
import csv
from pathlib import Path

CODES = Path(__file__).resolve().parents[1] / "research" / "portfolio" / "trame_codes.csv"
FIELDS = {"type": "CGFPL", "freq": "HL", "niche": "01", "outcome": "YywN"}


def rows(path: Path = CODES) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        data = list(csv.DictReader(f))
    for r in data:
        for k, allowed in FIELDS.items():
            if r[k] not in allowed or len(r[k]) != 1:
                raise ValueError(f"{r['round']}: bad {k} {r[k]!r}")
    return data


def in_trame(r: dict) -> bool:
    return r["type"] in "CG" and r["freq"] == "L" and r["niche"] == "1"


def rate(sel: list[dict]) -> tuple[int, float, float]:
    """(number, share positive on unseen data, share positive at all)."""
    n = len(sel)
    if not n:
        return 0, 0.0, 0.0
    return n, sum(r["outcome"] == "Y" for r in sel) / n, sum(r["outcome"] in "Yy" for r in sel) / n


def table(data: list[dict]) -> list[tuple[str, int, float, float]]:
    groups = [("all", lambda r: True), ("in the trame", in_trame), ("predict direction", lambda r: r["type"] == "P"),
              ("daily or intraday", lambda r: r["freq"] == "H"), ("written payment", lambda r: r["type"] == "C"),
              ("same thing, two prices", lambda r: r["type"] == "G"), ("niche", lambda r: r["niche"] == "1"),
              ("large market", lambda r: r["niche"] == "0")]
    return [(name, *rate([r for r in data if keep(r)])) for name, keep in groups]


if __name__ == "__main__":
    print(f"{'group':24s} {'n':>4s} {'unseen':>7s} {'any':>5s}")
    for name, n, unseen, any_ in table(rows()):
        print(f"{name:24s} {n:4d} {100 * unseen:6.0f}% {100 * any_:4.0f}%")
