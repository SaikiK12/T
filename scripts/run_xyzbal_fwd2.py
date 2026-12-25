"""R1416: R530's week-end rule on trade.xyz's stock contracts, registered again after the platform changed the hours of some of them (11 December 2026).
Protocol: experiments/xyzbal_fwd2/PREREG.md. The trades are those that R530's robot goes on writing; nothing is fetched here.

usage: python scripts/run_xyzbal_fwd2.py design   the calendar and the power, from week-ends already read
       python scripts/run_xyzbal_fwd2.py check    how many week-ends are scored, no result
       python scripts/run_xyzbal_fwd2.py look     the word at 15, 20 or 30 week-ends, once each
       python scripts/run_xyzbal_fwd2.py guard    second reading of the guard at 30, only after a PASS at 20 left it UNSURE"""
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_weekend_size as size                                                  # noqa: E402
import run_xyzbal_fwd as r530                                                    # noqa: E402

LANE, JOURNAL = ROOT / "experiments/xyzbal_fwd2", ROOT / "experiments/xyzbal_fwd/journal"
FIRST, LOOKS, LEAST, LEVEL = "2026-12-11", (15, 20, 30), 8, .10
CHANGED = {"KORU", "PURRDAT", "QNT", "SOXL", "USAR", "LYTE", "TWST"}             # R530's contracts named in trade.xyz's entry of 11 December


def guard(net):
    """net: bp a week-end (R530's number), week-ends since the public can trade shares at week-ends."""
    if len(net) < LEAST:
        return "UNSURE"
    if np.mean(net) <= 0:
        return "GONE"
    return "STILL" if size.tstat(net) >= student.ppf(1 - LEVEL, len(net) - 1) else "UNSURE"


def scored(journal):
    w = pd.read_csv(Path(journal) / "weekends.csv")
    w["friday"] = w.friday.astype(str).str[:10]
    return w[w.friday >= FIRST].sort_values("friday")


def opening(lane):
    """The first Friday from which the public can trade, from opening.csv (friday, url, quote, read_on); None while nobody has written it."""
    p = Path(lane) / "opening.csv"
    return str(pd.read_csv(p).friday.iloc[0])[:10] if p.exists() else None


def missing(w):
    """Fridays the frozen calendar holds, up to the last one scored, that the journal lacks (a failed fetch is tried again later)."""
    last = pd.Timestamp(w.friday.iloc[-1], tz="UTC") + pd.Timedelta(days=5)
    due = [str(x["F"])[:10] for x in r530.base.due_weekends(int(last.timestamp() * 1000), first=date.fromisoformat(FIRST))]
    return [f for f in due if f not in set(w.friday)]


def since(ok, first):
    return ok[ok.friday >= first].net_1x.astype(float).to_numpy()


def line(net, first):
    s = f"guard: {guard(net)}, {len(net)} week-ends since {first}"
    return s + (f", mean {np.mean(net):+.1f} bp" + (f", t {size.tstat(net):.1f}" if len(net) > 1 else "") if len(net) else "")


def look(journal, lane):
    w, out = scored(journal), Path(lane) / "results"
    st, ok = r530.decision(w), w[w.status == "ok"]
    n = next((k for k in reversed(LOOKS) if len(ok) >= k), 0)
    if not n:
        sys.exit(f"{len(ok)} week-ends traded, the first look is at {LOOKS[0]}")
    if missing(w):
        sys.exit(f"week-ends not scored yet: {missing(w)}")
    if (out / "word.txt").exists() or (out / f"look_{n}.txt").exists():
        sys.exit("already read")
    if st["state"] == "PENDING":
        text = [f"word at {n}: CONTINUE"]
    else:
        n = 15 if st["reason"].startswith("futility") else 20 if "at 20 " in st["reason"] else 30
        ok = ok[:n]
        t = pd.read_csv(Path(journal) / "trades.csv")
        t["friday"] = t.friday.astype(str).str[:10]
        t = t[t.friday.isin(ok.friday)].rename(columns={"net_1x": "net"})
        s = size.weekends(t)
        if list(s.index) != list(ok.friday) or not np.allclose(s["equal"], ok.net_1x.astype(float), rtol=0, atol=1e-6):
            sys.exit("the trades do not give back the net of each week-end")
        text = [f"word at {n}: {st['state']} ({st['reason']})"]
        first = opening(lane)
        text.append("guard: NONE, no public opening written down" if first is None or first > ok.friday.iloc[-1] else line(since(ok, first), first))
        text += ["amounts by size, " + size.report(s)[0], *size.report(s)[1:]]
        left = size.weekends(t[~t.coin.str.split(":").str[-1].isin(CHANGED)])
        text.append(f"without the seven contracts whose hours changed: equal {left['equal'].mean():+.1f} bp on {len(left)} week-ends")
        text.append("each week-end: " + ", ".join(f"{f} {v:+.0f}" for f, v in zip(ok.friday, ok.net_1x.astype(float))))
    out.mkdir(parents=True, exist_ok=True)
    (out / ("look_15.txt" if text == ["word at 15: CONTINUE"] else "look_20.txt" if text == ["word at 20: CONTINUE"] else "word.txt")).write_text("\n".join(text) + "\n")
    print("\n".join(text))
    return text


def second_guard(journal, lane):
    out, ok = Path(lane) / "results", scored(journal)
    ok, first = ok[ok.status == "ok"][:LOOKS[-1]], opening(lane)
    text = (out / "word.txt").read_text() if (out / "word.txt").exists() else ""
    if "word at 20: PASS" not in text or not ("guard: UNSURE" in text or "guard: NONE" in text):
        sys.exit("only after a PASS at 20 whose guard was UNSURE or NONE")
    if (out / "guard.txt").exists():
        sys.exit("already read")
    if len(ok) < LOOKS[-1] or first is None:
        sys.exit(f"{len(ok)} week-ends of {LOOKS[-1]}, opening {first}")
    s = line(since(ok, first), first)
    (out / "guard.txt").write_text(s + "\n")
    print(s)
    return s


def design():
    far = int(pd.Timestamp("2027-12-31", tz="UTC").timestamp() * 1000)
    f = [str(w["F"])[:10] for w in r530.base.due_weekends(far, first=date.fromisoformat(FIRST))]
    print("Fridays of the looks: " + ", ".join(f"{n}th {f[n - 1]}" for n in LOOKS), "; first ones", f[:3])
    x, rng = pd.concat([size.weekends(t) for t in size.seen().values()])["equal"].to_numpy(), np.random.default_rng(1416)
    print(f"seen, {len(x)} week-ends: mean {x.mean():+.1f} bp, deviation {x.std(ddof=1):.0f}")
    for part in (1, .5, .25, 0):
        y = x - (1 - part) * x.mean()
        words = []
        for _ in range(1500):
            v = rng.choice(y, 30)
            st = r530.decision(pd.DataFrame({"friday": f[:30], "status": "ok", "net_1x": v, "net_2x": v - size.COST}))
            words.append("stop at 15" if st.get("reason", "").startswith("futility") else st["state"] + st["reason"][6:9] * (st["state"] == "PASS"))
        c = pd.Series(words).value_counts(normalize=True)
        g = {n: pd.Series([guard(rng.choice(y, n)) for _ in range(4000)]).value_counts(normalize=True) for n in (8, 12, 17)}
        print(f"{part:.0%} of the gain is left: " + ", ".join(f"{k} {v:.0%}" for k, v in c.items()) + "; guard " + "; ".join(f"{n} week-ends " + ", ".join(f"{k} {v.get(k, 0):.0%}" for k in ("STILL", "UNSURE", "GONE")) for n, v in g.items()))


def frozen():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["design"]:
        design()
    elif a == ["check"]:
        k = scored(JOURNAL)
        print(f"{len(k)} week-ends scored since {FIRST}, {int((k.status == 'ok').sum())} traded; opening to the public: {opening(LANE)}")
    elif a == ["look"]:
        frozen()
        look(JOURNAL, LANE)
    elif a == ["guard"]:
        frozen()
        second_guard(JOURNAL, LANE)
    else:
        print(__doc__)
