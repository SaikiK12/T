# FINDINGS: squeeze_up_v1 (R571): KILLED

Read once on 2026-12-22, 21 seconds, after the freeze of the same day (commit 00fa25004). `results/decision.json`, `results/trades.csv.gz`.

## The answer
A coin that rose 20% in a month while its shorts pay does **not** go on rising. On coins and years where this signal had never been read, the trade loses 34 bp net
(2x costs, 4,117 trades, 270 weeks, t −0.7), 3.5 standard errors below the +125.5 bp of the first sample. On coins its finder never saw at all: −58 bp
(3,094 trades, t −1.0). Carry rounds had read these coins' prices before (R525, for example), never after this signal. Rule 18's order held: look at the
curve, guess, then test on what nobody has seen. The guess was wrong, and it cost an hour.

## By year first (net bp a trade at 2x)
| Sample | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to Sept.) |
|---|---|---|---|---|---|---|---|
| Seen: the first list (142 coins traded then), before 2025 | +150 | +270 | −36 | +204 | +13 | | |
| Unseen: other coins, 2021-2024 | | −174 | −160 | −213 | −104 | | |
| Unseen: every crypto coin since 2025 | | | | | | +48 | −42 |

## The table
| | Trades | Net at 2x | t | Median | Winners | Skew | Without its three best coins |
|---|---|---|---|---|---|---|---|
| **Both, pooled (decides)** | 4,117 | **−34** | −0.7 | | | | |
| Since 2025, all coins | 3,213 | +1 | 0.0 | −325 | 37% | +10.6 | −59 |
| — the first list | 1,023 | +38 | 0.6 | −291 | 37% | +5.4 | −48 |
| — the others | 2,190 | −16 | −0.2 | −338 | 36% | +10.5 | −105 |
| 2021-2024, other coins | 904 | −160 | −2.9 | −405 | 32% | +2.0 | −210 |

- **At 1x costs:** +29 since 2025, −132 in 2021-2024.
- **Where the money goes since 2025:** the long receives 189 bp of funding and loses 99 on the price while the other coins rise 23; 57 bp are left before 56 of costs.
  So the discount that makes the shorts pay is roughly the coming fall: the market prices it.
- **The shape is the one we look for (rule 17), and it does not pay.** One trade made +776% in three days (LSK, September 2026), another +553% (MYX, August 2025),
  both on real volume. Without its three best trades of 4,117, the pooled mean goes from −34 to −79. Big wins exist; the many small losses cost as much.
- **Ten slots:** +5.6 bp of capital a day since 2025 by the luck of which trades got a slot, −5.0 in 2021-2024. Not a result: the mean trade is zero.
- **A day late:** +7 and −119. **Dead contracts:** 7 exits; at −50% the two means become −11 and −165.
- **The two controls lose in both samples** (−44 to −81 while longs pay, −50 to −53 when not rising).

## Why the first sample shone (M585, `scripts/measure_coin_choice.py`)
- The first list, 203 coins of which 142 have prices before 2025, is what Kraken, Bitfinex or Deribit list **today** (`experiments/carry_band_v1/PREREG.md:75`).
  Nobody could pick it in 2021.
- On the same days, liquid coins of that list beat the others by 5 bp a day before 2025 (t 1.6). **Among coins up 20% in a month, by 29 bp a day (t 2.55).**
  That is about 86 bp over three days, on the long leg only. The price of the long leg parts the two samples by 383 bp, so the list explains a fifth to a quarter of
  it at most. That the bias is larger for rising coins is what the two averages suggest; the difference between them was not tested.
- The rest is the choice of one rule among 75, and chance. Which share is which is not measured.
- **Which rounds this touches:** the folder held the archive's 900 contracts until the container changed (`docs/provenance/klines_1h.json`). R565 and R567 read only the
  203, but they hold both sides of the same coin, and R568 already read R565's idea on 659 others (null). No directional round is known to have used the 203 alone;
  the runners' logs were not searched.

## What could make this wrong
- Costs (7 bp a fill, doubled for the decision: 56 bp a trade) are kind for small coins in a squeeze, so the true net is lower, not higher.
- The second sample shares its weeks, and its short basket, with what the lane had seen.
- `coins_traded` in `decision.json` counts the coins loaded (637 and 209), not those with a trade (483 and 131).
- Exits at a dead contract's last print; 7 cases.
- One horizon (72 h) and one threshold: this closes this rule, not every use of negative funding on a rising coin.

## Forecasts
F562 PASS at 0.10: no. F563 KILLED at 0.38: yes.

## What follows
- No variant of this rule. SQ1 is closed.
- **For the lab:** before a pattern found on a set of coins is believed, ask how the set was chosen. A list made today is a look into the future (L127).
