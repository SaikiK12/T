import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import record_kraken_stock_books as K


def test_costs_by_hand():
    r = K.row(5, "PF_X", {"bids": [[98, 100], [99, 2]], "asks": [[103, 10], [101, 5]]})
    assert r[:4] == [5, "PF_X", 99, 101]                             # mid 100: 200 dollars bought at 101, 198 of them sold at 99 and 2 at 98
    assert r[4] == pytest.approx(100) and r[5] == pytest.approx(1e4 * (1 - 200 / (2 + 2 / 98) / 100), abs=.01)
    assert r[6] == pytest.approx(1e4 * (1000 / (5 + 495 / 103) / 100 - 1), abs=.01)
    assert r[8] == "" and r[9] != ""                                # 1,535 dollars offered, 9,998 asked for
    assert K.row(5, "PF_X", {"bids": [], "asks": [[1, 1]]}) is None


def test_which_contracts():
    x = [{"symbol": "PF_B", "tradeable": True, "category": "xStocks"}, {"symbol": "PF_A", "tradeable": True, "category": "Equities"}, {"symbol": "PF_C", "tradeable": False, "category": "Equities"}, {"symbol": "PF_XBTUSD", "tradeable": True, "category": "Layer 1"}]
    assert K.symbols(x) == ["PF_A", "PF_B"]
