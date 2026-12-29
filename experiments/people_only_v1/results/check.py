"""After the read: the page says the resale's average is weighted by bitcoins, the frozen program weights it by dollars. The read by the page's words. python experiments/people_only_v1/results/check.py"""
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_people_only as r  # noqa: E402

old = r.resale


def resale(t, p, u, cu, cp, at, need, s, q, worst=False):
    px, end = old(t, p, u, cu, cp, at, need, s, q, worst); i, e = np.searchsorted(t, at), np.searchsorted(cu, cu[min(np.searchsorted(t, at), len(t))] + need - 1e-9)
    return (u[i:e].sum() / (u[i:e] / p[i:e]).sum(), end) if not worst and i < e <= np.searchsorted(t, at + r.LIMIT) else (px, end)


r.resale = resale; text, word = r.report("2026-09-01", *r.WINDOW, tail=r.TAIL); print("\n".join(text.split("\n")[:3])); print("WORD:", word)
