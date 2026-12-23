#!/usr/bin/env python3
"""R579 newest_free_model_v1: is the first to copy the newest free model paid by those who are slow to change?

Numerai publishes ready-made models with every new version of its data, and pays originality: the part of a forecast that
adds to the stake-weighted crowd (MMC, zero on average over the stakes). Equal shares of the newest version's free models,
from the day they could be copied to the day of the next version; mean originality over the rounds not looked at before.

A copy earns what January 2027 pays only if this old score (MMC, twenty days) tells the new one (NMMC, sixty days): the site never
publishes both for the same round, so that step waits for the forward read.

usage: python scripts/run_newest_free.py fetch --data DIR        ids and per-round scores from the public interface
       python scripts/run_newest_free.py run --data DIR --out DIR   the frozen test (needs PREREG.sha256)
"""
import argparse
import hashlib
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

ROOT = Path(__file__).resolve().parents[1]
PREREG = ROOT / "experiments" / "newest_free_model_v1" / "PREREG.md"
API = "https://api-tournament.numer.ai"
# version: (first day its free models could be copied and were scored, the site's own models published with it)
VERSIONS = {
    "Rain": ("2023-10-29", ["v42_example_preds", "v42_rain_ensemble"]),
    "Teager": ("2023-11-30", ["v42_lgbm_teager20", "v42_lgbm_teager60", "v42_lgbm_agnes20", "v42_lgbm_claudia20",
                              "v42_lgbm_rowan20", "v42_lgbm_ct_blend"]),
    "Midnight": ("2024-01-14", ["v43_lgbm_cyrus20", "v43_lgbm_cyrus60", "v43_lgbm_teager20", "v43_lgbm_teager60",
                                "v43_lgbm_ct_blend"]),
    "Atlas": ("2024-09-28", ["v5_example_preds", "v5_lgbm_ct_blend", "v5_lgbm_cyrusd", "v5_lgbm_teager2b"]),
    "Faith": ("2025-11-01", ["v51_lgbm_cyrus20", "v51_lgbm_cyrus60", "v51_lgbm_teager20", "v51_lgbm_teager60"]),
    "Faith II": ("2025-12-16", ["v52_lgbm_cyrusd20", "v52_lgbm_cyrusd60", "v52_lgbm_teager2b20", "v52_lgbm_teager2b60",
                                "v52_lgbm_ender20", "v52_lgbm_ender60", "v52_lgbm_jasper20", "v52_lgbm_jasper60"]),
    "Quantum": ("2026-07-16", ["v53_lgbm_ender20", "v53_lgbm_ender60"]),
}
START = "2024-01-02"             # first round that paid originality
SEEN = 1000                      # rounds from here on were partly looked at: read beside, not in the verdict
SIXTY = 1343                     # from this round the pay is on sixty days, before on twenty
LAST = 1362                      # last round resolved when the protocol was written
BLOCK = 40                       # rounds averaged together before the error is taken: twice the twenty days of a score
LIMIT = 2.5                      # errors away from zero: 3% of false alarms, 9% if the score drifts slowly (worlds)
SMALL = 0.0015                   # originality under which copying is not worth it: 32 x 0.0015 = 5% of the stake a round


def ask(query):
    r = urllib.request.Request(API, json.dumps({"query": query}).encode(),
                               {"Content-Type": "application/json", "User-Agent": "research-script"})
    return json.loads(urllib.request.urlopen(r, timeout=120).read())


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    ids = {}
    for n in (610, 700, 900, 1200, 1350):
        d = ask(f"{{roundDetails(tournament:8,roundNumber:{n}){{models{{id modelName}}}}}}")["data"]["roundDetails"]["models"]
        ids.update({m["modelName"]: m["id"] for m in d})
        time.sleep(1.5)
    got = {}
    for name in sorted({m for _, ms in VERSIONS.values() for m in ms}):
        if name not in ids:
            print("no id:", name)
            continue
        q = (f'{{v2RoundModelPerformances(modelId:"{ids[name]}",tournament:8,lastNRounds:900,resolvedOnly:true)'
             "{roundNumber roundOpenTime submissionId submissionScores{displayName value}}}")
        got[name] = ask(q)["data"]["v2RoundModelPerformances"]
        r = [x["roundNumber"] for x in got[name]]
        print(name, len(r), min(r, default=None), max(r, default=None), flush=True)       # dates only, no score
        time.sleep(1.2)
    (folder / "newest_free.json").write_text(json.dumps(got))


def load(folder, score=None):
    """{model: {round: (day opened, originality as paid, or the score asked for)}}."""
    out = {}
    for name, rows in json.loads((folder / "newest_free.json").read_text()).items():
        for r in rows:
            if not r["submissionId"] or r["roundNumber"] > LAST or r["roundOpenTime"][:10] < START:
                continue
            s = {x["displayName"]: x["value"] for x in r["submissionScores"] or []}
            v = s.get(score or ("mmc60" if r["roundNumber"] >= SIXTY else "mmc"))
            if v is not None:
                out.setdefault(name, {})[r["roundNumber"]] = (r["roundOpenTime"][:10], float(v))
    return out


def newest(scores, back=0):
    """[(round, version, days since it could be copied, mean originality of its free models, how many)]; back=1: the version before it."""
    starts = [(day, v) for v, (day, _) in VERSIONS.items()]
    out = []
    for n in sorted({r for m in scores.values() for r in m}):
        day = next(m[n][0] for m in scores.values() if n in m)
        now = [v for d, v in starts if d <= day]
        if len(now) <= back:
            continue
        v = now[-1 - back]
        x = [scores[m][n][1] for m in VERSIONS[v][1] if m in scores and n in scores[m]]
        age = (np.datetime64(day) - np.datetime64(VERSIONS[v][0])).astype(int)
        out.append((n, v, int(age), float(np.mean(x)) if x else None, len(x)))
    return out


def error(x, block=BLOCK):
    """Error of the mean of an overlapping series: spread of the averages of consecutive blocks."""
    x = np.asarray(x, float)
    k = max(len(x) // block, 2)
    m = np.array([b.mean() for b in np.array_split(x, k)])
    return float(m.std(ddof=1) / math.sqrt(k))


def word(mean, se):
    if mean - LIMIT * se > 0:
        return "EARLY PAYS"
    return "NOT WORTH COPYING" if mean + LIMIT * se < SMALL else "OPEN"


def summary(rows):
    x = np.array([r[3] for r in rows if r[3] is not None])
    d = dict(rounds=len(x))
    if len(x):
        d.update(mean=round(float(x.mean()), 5), above_zero=round(100 * float((x > 0).mean())))
    if len(x) >= 2 * BLOCK:
        se = error(x)
        d.update(se=round(se, 5), t=round(float(x.mean()) / se, 2))
    return d


def cut(rows, column, edges):
    return {f"{a} to {b}": summary([r for r in rows if a <= r[column] < b]) for a, b in zip(edges, edges[1:])}


def run(folder, out):
    want = PREREG.with_suffix(".sha256").read_text().split()[0]
    if hashlib.sha256(PREREG.read_bytes()).hexdigest() != want:
        sys.exit("PREREG.md differs from its frozen hash")
    if (out / "decision.json").exists():
        sys.exit("already read once")
    rows = newest(load(folder))
    fresh, seen = [r for r in rows if r[0] < SEEN], [r for r in rows if r[0] >= SEEN]
    x = np.array([r[3] for r in fresh if r[3] is not None])
    parts = np.array_split(x, 5)
    before = {r[0]: r for r in newest(load(folder), 1)}
    gap = [(n, v, a, y - before[n][3], k) for n, v, a, y, k in rows if y is not None and n in before and before[n][3] is not None]
    d = dict(verdict=word(float(x.mean()), error(x)), fresh=summary(fresh), seen=summary(seen),
             fifths=[round(float(p.mean()), 5) for p in parts], largest_fifth_share=round(float(max(p.sum() for p in parts) / x.sum()), 2),
             without_best_fifth=round(float((x.sum() - max(p.sum() for p in parts)) / (len(x) - len(parts[0]))), 5),
             by_version={v: dict(summary([r for r in rows if r[1] == v]), without_score=sum(r[3] is None for r in rows if r[1] == v),
                                 models=sorted({r[4] for r in rows if r[1] == v and r[4]})) for v in VERSIONS},
             by_age_fresh=cut(fresh, 2, [0, 90, 180, 9999]), by_age_seen=cut(seen, 2, [0, 90, 180, 9999]),
             newest_less_the_one_before=dict(fresh=summary([g for g in gap if g[0] < SEEN]), seen=summary([g for g in gap if g[0] >= SEEN]),
                                             by_version={v: summary([g for g in gap if g[1] == v]) for v in VERSIONS}),
             sixty_days={"under 1000": summary([r for r in newest(load(folder, "mmc60")) if r[0] < SEEN]),
                         "from 1000": summary([r for r in newest(load(folder, "mmc60")) if r[0] >= SEEN])},
             each_model={v: {m: summary([(n, v, 0, y, 1) for n, (day, y) in s.items() if day >= VERSIONS[v][0]])
                             for m, s in load(folder).items() if m in VERSIONS[v][1]} for v in VERSIONS})
    out.mkdir(parents=True, exist_ok=True)
    (out / "decision.json").write_text(json.dumps(d, indent=1) + "\n")
    print(json.dumps(d, indent=1))


def worlds(n=345, sims=4000):
    """How often each word comes out, with the frozen code: scores share nineteen days in twenty; half of the swings may also drift slowly."""
    rng = np.random.default_rng(1)
    for slow in (False, True):
        for sd in (0.006, 0.010):
            for mean in (0.0, 0.002, 0.004, 0.006):
                w = {}
                for _ in range(sims):
                    x = np.convolve(rng.standard_normal(n + 19), np.ones(20) / math.sqrt(20), "valid")
                    if slow:
                        x = (x + lfilter([1], [1, -0.98], rng.standard_normal(n + 400))[400:] * math.sqrt(1 - 0.98 ** 2)) / math.sqrt(2)
                    x = mean + sd * x
                    k = word(float(x.mean()), error(x))
                    w[k] = w.get(k, 0) + 1
                print(f"{'slow drift' if slow else 'overlap only'}, spread {sd:.3f}, true mean {mean:.3f}:", {k: f"{100 * v / sims:.0f}%" for k, v in sorted(w.items())})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["fetch", "run", "worlds"])
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "numerai_202612")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.what == "fetch":
        fetch(a.data)
    elif a.what == "run":
        run(a.data, a.out)
    else:
        worlds()


if __name__ == "__main__":
    main()
