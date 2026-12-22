# Kraken's funding rule, read from its own prints (2026-12-08, descriptive, 0 trials)

**Why.** The lab's design-gap books rest on one reading: Kraken's perpetual funding has no interest term, so it does
not pin at a floor the way Binance's does (`docs/methods/carry.md:18-20`). That reading came from the absence of the
word on Kraken's page (`docs/reviews/room_20261207/reader_stockperp_funding.md:24`, "my reading of the page's
absence"). The brief for the Gemini agent listed it as the weakest link of card A1 (E3.5). The held prints can settle
it without a page.

**Data.** `data/kraken_hist/open/funding/` (provenance `docs/provenance/kraken_hist.json`): 178 PF_ contracts, hourly,
2025-11-17 09:00 .. 2026-11-18 02:00 UTC, 1,430,533 prints of the relative rate per hour. Nothing after 11-18 (the
sealed window) and nothing from `reserved/`. Script: `scripts/check_kraken_funding_rule.py` (prints only).

## Numbers
**1. No pin at an interest rate.** A venue that computes premium + clamp(interest − premium) prints exactly its
interest rate whenever the premium is small. At 0.01% per 8 hours, an hourly print would sit at 1.25e-5.

| Check | Kraken |
|---|---|
| Prints within 1e-9 of 1.25e-5 | 0.002% |
| Prints within 1e-7 of 1.25e-5 | 0.15% |
| Prints exactly 0 | 0.017% |
| Counts per 1e-6 bin, 0 to 3e-5 (all contracts) | 14,974, 14,769, … 10,914, **10,465** (the bin holding 1.25e-5), 9,985, … 5,257: a smooth decline |
| BTC, share within 1e-7 of centres 0.85e-5 .. 1.65e-5 | 0.75, 0.88, 0.76, 0.51, **0.57**, 0.46, 0.46, 0.33, 0.26% |
| ETH, same | 0.93, 0.65, 0.80, 0.49, **0.60**, 0.31, 0.42, 0.26, 0.28% |
| Median hourly rate, BTC / ETH | 3.50e-6 / 3.98e-6 |

**2. The cap moved from ±0.25% to ±0.5% an hour on 2026-06-02.**

| Month | Prints | At ±0.25%/h | At ±0.5%/h |
|---|---|---|---|
| 2025-11 (from 17th) | 50,951 | 283 | 0 |
| 2025-12 | 116,600 | 1,721 | 13 |
| 2026-01 | 117,609 | 2,539 | 5 |
| 2026-02 | 106,586 | 1,885 | 3 |
| 2026-03 | 119,654 | 2,801 | 0 |
| 2026-04 | 115,920 | 2,512 | 2 |
| 2026-05 | 119,782 | 2,209 | 24 |
| 2026-06 | 115,920 | 82 | 1,843 |
| 2026-07 | 119,988 | 0 | 593 |
| 2026-08 | 121,607 | 0 | 421 |
| 2026-09 | 122,532 | 0 | 187 |
| 2026-10 | 130,226 | 0 | 240 |
| 2026-11 (to 18th) | 73,158 | 0 | 78 |

The last ±0.25% print is at 2026-06-02 06:00 UTC. The first ±0.5% print on another contract follows at 07:00 (NEIRO,
SYN and ZBT switch in that hour). This is a regime change for the 90 contracts that had printed at ±0.25%, not a
switch on each one that day:
- 86 of the 90 print at ±0.5% after June, but only 10 do so first on 06-02. The latest first print is 2026-10-29.
- AXS, JASMY, SAND and XPL never print at ±0.5% after June.

Before 06-02, the 47 earlier ±0.5% prints are all PF_MELANIAUSD. MELANIA also has 42 prints strictly between 0.25% and
0.5% (2025-12-18 to 2026-05-16), so its cap was wider. Caps are per contract.

**70 prints exceed ±0.5%** (critic, 2026-12-09; re-run by me on the same files):
- PF_DEXEUSD 59, up to 2.00% an hour, in a run from 2026-07-21 to 08-03;
- PF_ACEUSD 6, up to 1.22%;
- KAIA 2, KAITO 2, LPT 1 (0.71% in 2025-11).

So ±0.5% is not every contract's cap. The prints at a cap concentrate in small coins: PF_MOGUSD 2,497, PF_NEIROUSD 2,017,
PF_OPENUSD 716 (each total adds the ±0.25% and ±0.5% counts). 116 contracts printed at ±0.5%, some of them not meme
coins (AGLD, SOON, KAVA, RAY).

## Reading
- **No pin at Binance's interest level (1.25e-5 an hour) on Kraken.** The density of prints passes through that level
  without a step, for all contracts and for BTC and ETH alone. Binance's prints pin there for a large share of hours
  (the clamp binds in 36-45% of hours in He et al.'s sample, `carry.md:16`).
  - The test sees an exact pin at that one value. It cannot see a pin at another value, or a partial pin with spread.
  - The critic found two such concentrations (OPN, SOON). So on 2026-12-09 I searched every value, not one: any
    value other than 0 and the caps that holds ≥ 2% of a contract's prints (`mass_points` in the script).
  - There are 15 such values, on 7 small contracts (MON, OPN, ZBT, CFG, OPEN, SOON, XPL). None is within 2e-6 of
    ±1.25e-5, and most are negative.
  - **Each one sits in 1 to 3 long spells of consecutive hours** (a missing hour breaks a spell; second critic,
    2026-12-09). MON holds −1.33e-4 in 2 spells, the longest 977 h; OPN holds −7.8e-5 in one spell of 838 h. That
    looks like a frozen feed or a halted contract. A formula's floor would come back in many short spells, each time
    the premium fell below it.
  - **The threshold decides what is seen.** At 0.5% of a contract's prints and 20 prints, 43 values on 13 contracts
    qualify, and none is within 2e-6 of ±1.25e-5. Two of them do recur: PF_USDCUSD at −4e-6 (37 spells, longest 4 h)
    and −3e-6 (34 spells, longest 8 h). On a dollar stablecoin's perp the premium sits near zero, so small values
    repeat. That is not an interest level.
  - So no contract recurs at Binance's interest level at either threshold. The asymmetry the design-gap books trade
    holds on Kraken's side, as far as hourly prints can show it. The formula itself is still read only on the spec
    page. R533 still holds: it does not prove that the asymmetry is why the books pay.
- **A rule change the lab had not recorded.** The cap doubled on 2026-06-02. The lab's only note on Kraken's cap is a
  secondary ±0.25% from a Kraken page for another product (`room_20261130/scout_funding_caps.md:34`). Every carry
  history that spans June 2026 (R525's window to 2026-09-30, R535's to 11-18) mixes two regimes on the capped coins.
  The forward lanes (R509 and after) are all in the ±0.5% regime.
- **What the cap change can move.** A cap binds only in squeezes, mostly on small coins here. At ±0.25% an hour a
  capped leg pays 6% a day; at ±0.5% it pays 12%. DEXE's 2% an hour is 48% a day, 8 times the old cap. So a small-coin
  leg can pay or receive far more than the June change alone suggests. That is a tail to size per contract, not a
  mean to re-estimate.

## The page, read the same day
The room's reader (`docs/reviews/room_20261208/reader_funding_formulas.md`) fetched Kraken's linear perpetual
specification (support.kraken.com/gb/articles/4844359082772): the rate is the averaged premium times a multiplier,
with "Permissible range per 1 hours: [-0.5%, +0.5%]" and "no 'dampening' of rates", paid "Every 1 hour at the
end of the hour". There is no interest term in the formula paragraph. The page's range matches the regime most
capped contracts moved to after June. It is not every contract's cap: MELANIA was wider earlier, and DEXE and ACE
printed above 0.5%.

## Not checked
- Kraken's announcement of the cap change (its date is measured above, its wording is not read).
- Whether the "relative" rate in the held files is per hour for every contract (the step between prints is one hour).
- The premium itself: without the premium series, the check shows no pin at 1.25e-5, not the formula's exact form.
- Why the 15 frozen runs froze (no trades, a halt, or the feed), and DEXE's 2% prints (a per-contract cap, or a data
  error in the held files).
- Critic: `docs/reviews/room_20261208/critic_kraken_pendle.md`. Its BLOCKING findings 1-3 are applied above.
