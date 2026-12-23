"""R583 `twin_memory_v1` (TWIN3, M611): the rule of R582 with a habit that never forgets, read on years nobody here had opened, 2020 to September 2026.

    python scripts/run_twin_memory.py worlds 300      # the mark: years already read, with the direction of every gap drawn at random
    python scripts/run_twin_memory.py freeze          # fingerprints of the protocol and the code, before the new files are opened
    python scripts/run_twin_memory.py run             # the one read (needs PREREG.sha256, refuses a second time)

Everything but the habit is `scripts/run_twin_brazil.py`, frozen the same day. Same units: bp of the money in a place, above the most traded share.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_brazil as B                                     # noqa: E402

LANE = B.ROOT / "experiments" / "twin_memory_v1"
SPAN = (("2020-01-02", "2026-09-30"),)
SEEN = ("2013-01-02", "2019-12-31")                              # 28 quarters already read, from which the worlds are drawn
MARK = 2.10                                                      # errors above zero: 2.5% of false alarms (`worlds`), because R582 reads the same years at its last look


def never(M: B.Market) -> np.ndarray:
    """Distance from a habit that never forgets: the gap's median of the last closes, less the mean of all the medians since the first day."""
    return B.kept(np.column_stack([B.distance(M.gap[:, j], windows=(10 ** 6,)) for j in range(M.gap.shape[1])]))


def recalls(M: B.Market) -> B.Market:
    W = copy.copy(M)
    W.dist = never(M)
    return W


def by_quarter(books: list[dict]) -> dict:
    q: dict[tuple, list[float]] = {}
    for b in books:
        for t in np.where(b["on"])[0]:
            v = q.setdefault((b["days"][t][:4], (int(b["days"][t][5:7]) - 1) // 3), [0.0, 0.0])
            v[0] += b["gain"][t]
            v[1] += b["out"][t]
    return q


def paired(a: dict, b: dict) -> dict:
    """Net a day of a whole place out, first books less second ones; error with the quarters as pieces, what the two share taken out."""
    keys = sorted(set(a) | set(b))
    x, y = (np.array([q.get(k, [0.0, 0.0]) for k in keys]) for q in (a, b))
    mx, my, n = x[:, 0].sum() / x[:, 1].sum(), y[:, 0].sum() / y[:, 1].sum(), len(keys)
    e = (x[:, 0] - mx * x[:, 1]) / x[:, 1].sum() - (y[:, 0] - my * y[:, 1]) / y[:, 1].sum()
    se = float(np.sqrt((e ** 2).sum() * n / (n - 1)))
    return dict(mean=float(mx - my), se=se, t=float((mx - my) / se), quarters=n)


def one_world(a: tuple) -> np.ndarray:
    each, seed = a
    return B.quarters([B.play(recalls(B.turned(B.HERE, np.random.default_rng(20_000 + seed), 0.0, each)), *SEEN)])[-27:]


def worlds(n: int) -> None:
    from concurrent.futures import ProcessPoolExecutor
    for each in (False, True):
        with ProcessPoolExecutor(3) as ex:
            got = list(ex.map(one_world, [(each, k) for k in range(n)], chunksize=4))
        s = [B.ratio(g) for g in got]
        c = float(np.mean([x["mean"] for x in s]))
        t = np.array([B.ratio(np.column_stack([g[:, 0] - c * g[:, 1], g[:, 1]]))["t"] for g in got])       # moved to a net gain of exactly zero
        print(f"nothing comes back, {'one draw a line' if each else 'one draw for all lines'}: {n} worlds of 27 quarters; net {c:+.2f}, spread {np.std([x['mean'] for x in s], ddof=1):.2f}, error given {np.mean([x['se'] for x in s]):.2f}; "
              f"at a net gain of zero, t under {np.percentile(t, 95):.2f} in 95% of them, under {np.percentile(t, 97.5):.2f} in 97.5%; above the mark {MARK}: {np.mean(t > MARK):.1%}", flush=True)


def opened(last: int) -> B.Market:
    """The market from 1994 to `last`, September 2026 at the latest; from then on, what is written goes to this lane's folder."""
    M = B.Market(r for r in B.rows(1994, last) if r["date"] <= SPAN[0][1])
    B.LANE = LANE
    return M


def freeze() -> None:
    if (LANE / "PREREG.sha256").exists():
        sys.exit("already frozen")
    files = [f"data/b3_twins/{y}.csv.gz" for y in range(1994, 2027)]                       # hashed, not read
    (LANE / "inputs.json").write_text(json.dumps({f: B.sha(f) for f in files}, indent=1) + "\n")
    mine = ("experiments/twin_memory_v1/PREREG.md", "scripts/run_twin_memory.py", "tests/test_twin_memory.py", "tests/test_twin_brazil.py", "scripts/run_twin_brazil.py", "scripts/run_twin_shares.py",
            "experiments/twin_brazil_v1/old_codes.csv", "experiments/twin_memory_v1/inputs.json")
    (LANE / "PREREG.sha256").write_text("".join(f"{B.sha(f)}  {f}\n" for f in mine))


def reading(M: B.Market) -> dict:
    """The word first, then all that R582 reads beside its own, then the two habits side by side."""
    W = recalls(M)
    out = B.reads(W, SPAN, MARK, "run")
    print("(above, line 3 repeats line 1: here the habit of the rule itself is the mean of all the past)")
    a, b = ([B.play(X, *q) for q in SPAN] for X in (W, M))
    out["R582's habit"], out["less R582's habit"] = B.ratio(B.quarters(b)), (gap := paired(by_quarter(a), by_quarter(b)))
    for lab, books in (("never forgets", a), ("R582's habit", b)):
        n = sum(len(x["trades"]) for x in books)
        days, gross, net = (sum(float(x[k][x["on"]].sum()) for x in books) for k in ("out", "gross", "gain"))
        print(f"6. {lab}, same years: net {B.say(B.ratio(B.quarters(books)))}; before costs {gross / days:+.2f} a day, less {(gross - net) / n:.0f} bp a call over {days / n:.0f} days; {n} calls")
    print(f"   the first less the second, net: {B.say(gap)}")
    return out


def run() -> None:
    home, B.LANE = B.LANE, LANE
    B.frozen()
    if B.done("run"):
        sys.exit("already read once")
    B.LANE = home
    M = opened(2026)
    B.told("run", lambda: B.save(reading(M), "run"))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "worlds":
        B.HERE = opened(2019)
        B.told(what, lambda: worlds(int(sys.argv[2])))
    elif what in ("freeze", "run"):
        {"freeze": freeze, "run": run}[what]()
    else:
        raise SystemExit(__doc__)
