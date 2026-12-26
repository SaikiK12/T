"""R945 x_conviction_v1: success rates of equal, frozen-confidence and updated-confidence stakes (PREREG)."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

LANE = ROOT / "experiments" / "x_conviction_v1"


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def probabilities(bets: list[dict], forecasts: list[dict], reads: dict[str, str]) -> dict:
    """{bet: (frozen p, updated p)}. Updates are `R945-<bet>` rows written before the bet's read was opened."""
    by_row = {r["row_id"]: r for r in forecasts}
    out = {}
    for b in bets:
        p0 = float(by_row[b["forecast_row"]]["p"])
        cut = reads.get(b["bet"])
        updates = [r for r in forecasts if r["kind"] == "forecast" and r["forecast_id"] == f"R945-{b['bet']}"
                   and (cut is None or r["written_utc"] < cut)]
        out[b["bet"]] = (p0, float(updates[-1]["p"]) if updates else p0)
    return out


def score(pairs: list[tuple[float, float, int]]) -> dict:
    """pairs: (frozen p, updated p, yes)."""
    n = len(pairs)
    yes = [y for _, _, y in pairs]

    def weighted(i):
        total = sum(p[i] for p in pairs)
        return sum(p[i] * p[2] for p in pairs) / total if total else 0.0

    out = {"bets": n, "equal": sum(yes) / n, "static": weighted(0), "dynamic": weighted(1),
           "brier_static": sum((p0 - y) ** 2 for p0, _, y in pairs) / n,
           "brier_dynamic": sum((p1 - y) ** 2 for _, p1, y in pairs) / n}
    out["word"] = "HELPS" if out["dynamic"] > out["equal"] and out["dynamic"] >= out["static"] else "NOT"
    return out


def main() -> int:
    prereg.verify(LANE / "PREREG.md")
    bets = read_csv(LANE / "bets.csv")
    if not (LANE / "reads.csv").exists():
        print("no read yet: reads.csv is written at the bets' deciding reads")
        return 0
    reads = {r["bet"]: r for r in read_csv(LANE / "reads.csv")}
    probs = probabilities(bets, read_csv(ROOT / "registry" / "forecasts.csv"),
                          {k: v["read_utc"] for k, v in reads.items()})
    pairs = [(*probs[b["bet"]], int(reads[b["bet"]]["yes"])) for b in bets if b["bet"] in reads]
    print(json.dumps(score(pairs), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
