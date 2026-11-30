import importlib.util
import math
from datetime import date
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location("rc", Path(__file__).resolve().parent.parent / "scripts" / "run_closeclock.py")
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


def test_ols_hc1_recovers_slope():
    rng = np.random.default_rng(0)
    x = rng.normal(size=2000)
    y = 0.5 + 2.0 * x + rng.normal(scale=0.1, size=2000)
    b, se = rc.ols_hc1(y, x[:, None])
    assert abs(b[1] - 2.0) < 0.02 and se[1] < 0.01


def test_build_uses_consecutive_full_close_days():
    d1, d2 = date(2025, 3, 3), date(2025, 3, 4)
    opens = {(d1, 16): 100.0, (d2, 14): 101.0, (d2, 15): 102.0, (d2, 16): 103.0, (date(2025, 3, 5), 9): 101.0}
    df = rc.build(opens, {d1: 0.0, d2: 0.001})
    assert len(df) == 1
    r = df.iloc[0]
    assert math.isclose(r.r_day, math.log(102 / 100)) and math.isclose(r.r_close, math.log(103 / 102))
    assert math.isclose(r.r_after, math.log(101 / 103)) and r.es_close == 0.001
