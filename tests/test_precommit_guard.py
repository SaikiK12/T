import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("pg", Path(__file__).resolve().parent.parent / "scripts" / "precommit_guard.py")
pg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pg)


def test_shrunk_flags_truncation_only():
    head = {"README.md": 19954, "a.md": 500, "tiny.txt": 50}
    now = {"README.md": 2, "a.md": 400, "tiny.txt": 1}
    bad = pg.shrunk(list(head), head, now.get)
    assert [b[0] for b in bad] == ["README.md"]


def test_root_untracked_ignores_folders():
    lines = ["?? acquire_cde_bar_edges.py", "?? docs/reviews/new.md", " M README.md", "?? newdir/"]
    assert pg.root_untracked(lines) == ["acquire_cde_bar_edges.py", "newdir/"]


def test_a_merge_answers_only_for_what_it_changes_itself():
    changed = ["journal/status.json", "README.md", "a.md"]
    assert pg.brought_by_merge(changed, differs_from_other=["README.md"], unstaged=["a.md"]) == {"journal/status.json"}


def test_a_lane_without_a_family_is_named():
    rounds = ["id,lane\n", "R1,a_v1\n", "R2,b_v1\n", "R3,b_v1\n"]
    assert pg.without_family(rounds, ["lane,family\n", "a_v1,carry\n"]) == ["b_v1"]
    assert pg.without_family(rounds, ["lane,family\n", "a_v1,carry\n", "b_v1,flow\n"]) == []
