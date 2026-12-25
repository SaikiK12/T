"""Offline tests for scripts/score_forecasts.py (register Q25)."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("sf", Path(__file__).resolve().parent.parent / "scripts" / "score_forecasts.py")
sf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sf)


def row(rid, kind, fid, p="", outcome=""):
    return {"row_id": rid, "kind": kind, "forecast_id": fid, "written_utc": "", "event": "", "p": p, "source": "",
            "outcome": outcome, "note": ""}


def test_brier_and_reference():
    rows = [row("1", "forecast", "a", "0.8"), row("2", "forecast", "b", "0.2"), row("3", "resolve", "a", outcome="1"),
            row("4", "resolve", "b", outcome="1"), row("5", "forecast", "c", "0.5")]
    assert sf.check(rows) == []
    s = sf.score(sf.pairs(rows))
    assert s["n"] == 2 and abs(s["brier"] - (0.04 + 0.64) / 2) < 1e-12
    assert s["hit_rate"] == 1.0 and s["brier_base_rate"] == 0.0


def test_check_catches_bad_rows():
    rows = [row("1", "forecast", "a", "1.3"), row("1", "resolve", "z", outcome="1"), row("3", "resolve", "a", outcome="2")]
    errs = " ".join(sf.check(rows))
    assert "not in [0, 1]" in errs and "duplicate row_id" in errs and "no earlier forecast" in errs and "0 or 1" in errs


def test_a_result_may_carry_its_forecasts_row_id_once():
    pair = [row("1", "forecast", "a", "0.8"), row("1", "resolve", "a", outcome="1")]
    assert sf.check(pair) == [] and len(sf.pairs(pair)) == 1
    assert "duplicate row_id 1" in sf.check(pair + [row("1", "resolve", "a", outcome="1")])
    assert "duplicate row_id 1" in sf.check([row("1", "forecast", "a", "0.8"), row("1", "forecast", "b", "0.2")])


def test_erratum_and_void():
    rows = [row("1", "forecast", "a", "0.8"), row("2", "forecast", "b", "0.3"), row("3", "resolve", "a", outcome="0"),
            row("4", "erratum", "a"), row("5", "void", "b"), row("6", "resolve", "b", outcome="1")]
    assert sf.check(rows) == []
    assert [f for f, _, _ in sf.pairs(rows)] == ["a"]
    assert "no earlier forecast" in " ".join(sf.check([row("1", "void", "zz")]))


def test_a_rename_gives_a_second_forecast_its_own_id(tmp_path):
    f = tmp_path / "f.csv"
    f.write_text(",".join(sf.COLS) + "\nF1,forecast,A,,,0.4,,,\nF2,forecast,A,,,0.7,,,\nF3,erratum,A-gap,,rename F2,,,,\n"
                 "F4,resolve,A-gap,,,,,1,\n")
    rows = sf.load(f)
    assert sf.check(rows) == []
    assert sf.pairs(rows) == [("A-gap", 0.7, 1)]
