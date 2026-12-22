"""Venue-documented liquidation arithmetic (Binance USD-M, Hyperliquid), for checking the lab's leverage code.

Sources, read 2026-12-22 (docs/reviews/bughunt_money_20261222.md section 4):
- Binance, "How to Calculate Liquidation Price of USD-M Futures Contracts" (FAQ b3c689c1f50a44cabb3a84e663b81d93,
  read through https://www.binance.com/bapi/composite/v1/public/cms/article/detail/query?articleCode=...). One-way mode:
  LP = (WB - TMM1 + UPNL1 + cumB - Side1 x Position1 x EP1) / (Position1 x MMR - Side1 x Position1), with
  maintenance margin = notional x MMR - maintenance amount (cum). Isolated: WB is the isolated wallet, TMM1 = UPNL1 = 0.
  Worked example on that page: ETHUSDT liquidates at 1,153.26 and BTCUSDT at 26,316.89.
- Hyperliquid, docs/trading/liquidations: liq_price = price - side x margin_available / position_size / (1 - l x side),
  l = 1 / MAINTENANCE_LEVERAGE, margin_available = account (or isolated) value - maintenance margin required;
  docs/trading/margin-tiers: maintenance rate = initial margin rate at max leverage / 2 (1.25% at 40x, 16.7% at 3x),
  maintenance margin = notional x rate - deduction.

Both venues charge maintenance on the notional at the liquidation price, so for one isolated leg holding margin m (a
fraction of its notional at the current price) the adverse move that liquidates it is (m - mm) / (1 - mm) for a long
and (m - mm) / (1 + mm) for a short (`iso_liq_move`). lab/margin.py's liq_move agrees with this. lab/levcarry.py
(lines 114 and 124) and scripts/run_a_levbook.py (line 114) charge maintenance on the notional before the move,
so they use m - mm for both sides (`flat_liq_move`). Pure functions; no venue call.
"""


def binance_maintenance(notional, mmr, cum=0.0):
    """Binance maintenance margin: notional at mark x MMR - maintenance amount (cum) of the notional's tier."""
    return abs(notional) * mmr - cum


def binance_liq_price(wb, side, qty, entry, mmr, cum=0.0, tmm_other=0.0, upnl_other=0.0):
    """One-way mode liquidation price of contract 1 (Binance's formula). side +1 long, -1 short; qty > 0 in base units.
    Isolated: wb = the isolated wallet balance, tmm_other = upnl_other = 0."""
    num = wb - tmm_other + upnl_other + cum - side * qty * entry
    den = qty * mmr - side * qty
    return num / den


def hl_maintenance_rate(max_leverage):
    """Hyperliquid maintenance margin rate: half the initial margin rate at the asset's (tier's) max leverage."""
    return 1.0 / (2.0 * max_leverage)


def hl_liq_price(price, side, margin_available, size, maintenance_rate):
    """Hyperliquid's liquidation price; margin_available = account (or isolated) value - maintenance required."""
    return price - side * margin_available / size / (1.0 - maintenance_rate * side)


def iso_liq_move(margin_frac, mm, side):
    """Adverse move (fraction of the current price) that liquidates one isolated leg with margin_frac of its notional,
    maintenance charged at the liquidation price, as both venues document; 0 if already at or below maintenance."""
    if margin_frac <= mm:
        return 0.0
    return (margin_frac - mm) / (1.0 - mm * side)


def flat_liq_move(margin_frac, mm):
    """The lab's leverage-code threshold (levcarry, R602): maintenance on the notional before the move."""
    return max(0.0, margin_frac - mm)
