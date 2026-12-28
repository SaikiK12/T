"""The frozen program asks lab.prereg.verify, which wants the page (not its folder) and a bare hash (freeze_lane.py writes the name beside it): it stopped before any output. This calls the same frozen program with the same check, done here. Nothing else differs.
python experiments/busy_weekend_v1/results/run_read.py"""
import sys
sys.path[:0] = ["scripts", "."]
import run_busy_weekend as b
from lab import prereg


def check(lane):
    if prereg.sha256_file(lane / "PREREG.md") != (lane / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page changed after its freeze")


prereg.verify = check
b.main("read")
