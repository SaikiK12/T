"""Mutation check of run.py: each formula line is changed once on a copy in a temporary folder, and test_run.py must
fail on every copy (CLAUDE.md step 4, L116). run.py itself is never written.

usage: python mutation_check.py      (prints one line a mutation and the count killed)
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
src = (HERE / "run.py").read_text()
M = [
 ('"end": bars.index + pd.Timedelta(minutes=1)', '"end": bars.index'),
 ('bad = (m["T"] - m["end"]) > STALE', 'bad = (m["T"] - m["end"]) > STALE * 2'),
 ('r[px.iid != px.iid.shift(1)] = np.nan', 'pass'),
 ('w = idx[k - window:k]', 'w = idx[k - window + 1:k + 1]'),
 ('q = np.quantile(res, pct, method="linear")', 'q = np.quantile(res, pct, method="nearest")'),
 ('gap = y[t] - X[t] @ b', 'gap = y[t] + X[t] @ b'),
 ('return k * (SPREAD_PT[leg] + FEE_PT[tier][leg]) / price * BP', 'return k * (FEE_PT[tier][leg]) / price * BP'),
 ('"NQ": 1.206 / 2, "ES": 1.206 / 5,', '"NQ": 1.206 / 2, "ES": 1.206 / 2,'),
 ('SPREAD_PT = {"NQ": 0.745, "ES": 0.25, "ZN": 1 / 64}', 'SPREAD_PT = {"NQ": 0.745, "ES": 0.25, "ZN": 1 / 32}'),
 ('sig = S[S.gap.abs() >= S.q].copy()', 'sig = S[S.gap.abs() > 0].copy()'),
 ('(hm >= RTH[0]) & (hm <= RTH[1])', '(hm >= RTH[0]) & (hm < RTH[1])'),
 ('t0 = sig.index + pd.Timedelta(minutes=lag)', 't0 = sig.index + pd.Timedelta(minutes=lag + 1)'),
 ('d = -np.sign(sig.gap.values)', 'd = np.sign(sig.gap.values)'),
 ('gross = d * (r["NQ"] - sig.b_es.values * r["ES"])', 'gross = d * (r["NQ"] + sig.b_es.values * r["ES"])'),
 ('gross3 = gross - d * sig.b_zn.values * r["ZN"]', 'gross3 = gross + d * sig.b_zn.values * r["ZN"]'),
 ('np.abs(sig.b_es.values) * leg_cost_bp(pe', '0 * leg_cost_bp(pe'),
 ('np.abs(sig.b_zn.values) * leg_cost_bp(pz', '0 * leg_cost_bp(pz'),
 ('ok &= a[f"{leg}_iid"].values == b[f"{leg}_iid"].values', 'pass'),
 ('for leg in ("NQ", "ES", "ZN"):\n        ok &=', 'for leg in ("NQ", "ES"):\n        ok &='),
 ('np.sqrt(G / (G - 1))', 'np.sqrt(1.0)'),
 ('pos >= int(np.ceil(0.6 * len(by_m)))', 'pos >= 0'),
 ('and best < 0.4', 'and best < 4.0'),
 ('and t3 >= 1.0', 'and t3 >= -10.0'),
 ('_, _, tg, _ = cluster_t(T.gross, T.week)', '_, _, tg, _ = cluster_t(T.gross, range(len(T)))'),
 ('m1, _, t1, _ = cluster_t(T.net1, T.week)\n    _, _, t3', 'm1, _, t1, _ = cluster_t(T.net1, range(len(T)))\n    _, _, t3'),
 ('if tg >= t_bar and m1 > 0:', 'if tg >= t_bar and m1 > 10:'),
 ('return "CONTINUATION"                # the gap', 'return "NULL"                # the gap'),
 ('and m2 > 0 and', 'and'),
 ('keep = (hm >= span[0]) & (hm <= span[1])', 'keep = (hm >= span[0]) & (hm <= "23:59")'),
 ('(loc.dayofweek < 5)\n    out = R.copy()', '(loc.dayofweek < 7)\n    out = R.copy()'),
 ('bad |= (hm >= a) & (hm <= b)', 'bad |= (hm > a) & (hm <= b)'),
 ('bad |= fomc & (hm >= EXCL_FOMC[0])', 'bad |= ~fomc & (hm >= EXCL_FOMC[0])'),
 ('sig = sig[~excluded(sig.index)]', 'pass'),
 ('out["week"] = loc.strftime("%G-W%V")', 'out["week"] = loc.strftime("%Y-%m")'),
 ('signs = 1 - 2 * ((np.arange(2 ** J)[:, None] >> np.arange(J)) & 1)', 'signs = np.ones((2 ** J, J))'),
 ('stat = (signs * m).mean(axis=1)', 'stat = (signs * m).sum(axis=1)'),
 ('np.mean(np.abs(stat) >= abs(m.mean()) - 1e-12)', 'np.mean(stat >= abs(m.mean()) - 1e-12)'),
 ('.groupby(np.asarray(list(month))).mean()', '.groupby(np.asarray(list(month))).sum()'),
 ('if abs(tg) < t_bar or month_flip_p(T.gross, T.month) > p_bar:', 'if abs(tg) < t_bar:'),
]
surv = []
tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copy(HERE / "test_run.py", tmp / "test_run.py")
env = dict(os.environ, PYTHONPATH=str(HERE.parent.parent))     # run.py imports lab.sessions from the repo


def tests_fail(code):
    (tmp / "run.py").write_text(code)
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "test_run.py"],
                          capture_output=True, cwd=tmp, env=env).returncode != 0


assert not tests_fail(src), "the unmutated copy fails: a kill below would mean nothing"
for old, new in M:
    assert src.count(old) == 1, old
    rc = tests_fail(src.replace(old, new))
    print("killed " if rc else "SURVIVED", old[:70].replace("\n", " "))
    if not rc: surv.append(old)
print(len(M) - len(surv), "of", len(M), "killed")
shutil.rmtree(tmp)
