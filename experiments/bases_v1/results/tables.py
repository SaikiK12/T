"""Builds answers.csv from the two blind readers' files and outcomes.csv from the lab's own results. Prints counts, the readers' agreement and nothing on the link."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
LANE, READ = ROOT / "experiments/bases_v1", Path(sys.argv[1])
one, two = pd.read_csv(READ / "one.csv"), pd.read_csv(READ / "two.csv")
a = pd.concat([one, two]); a["page"] = a.page.str.replace(".md", "", regex=False); a.sort_values("page", kind="stable").to_csv(LANE / "answers.csv", index=False)
q = list(a.columns[1:]); both = one.set_index("page").join(two.set_index("page"), how="inner", rsuffix="_2")
h = pd.read_csv(ROOT / "registry/headline_t.csv"); h = h[(h.stage == "fresh") & h.t.notna() & h.id.isin(a.page)].drop_duplicates("id", keep="last")
r = pd.read_csv(ROOT / "registry/rounds.csv").query("date == date").drop_duplicates("id", keep="first").set_index("id")
f = pd.read_csv(ROOT / "registry/lane_families.csv").drop_duplicates("lane", keep="last").set_index("lane").family
w = pd.to_datetime(h.id.map(r.date)).dt.strftime("%G-%V"); o = pd.DataFrame({"page": h.id, "t": h.t, "group": h.id.map(r.lane).map(f).fillna("none") + " " + w}).sort_values("page")
o.to_csv(LANE / "outcomes.csv", index=False)
print(len(one), len(two), "answers;", a.page.nunique(), "pages;", len(o), "with a t,", a.page.nunique() - len(o), "live;", o.group.nunique(), "groups; missing week or family:", int(o.group.str.contains("nan|none").sum()))
print("shared pages", len(both), "agreement", {c: round(float((both[c] == both[c + "_2"]).mean()), 2) for c in q}, "all", round(float(pd.concat([both[c] == both[c + "_2"] for c in q]).mean()), 2))
print("share of yes", a.groupby("page")[q].mean().mean().round(2).to_dict()); print("pages by count", a.groupby("page")[q].mean().sum(axis=1).round().value_counts().sort_index().to_dict())
