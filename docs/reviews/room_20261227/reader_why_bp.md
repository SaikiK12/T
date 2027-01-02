# Reader: why live carry is not making more bp a day (2026-12-27)

First: `seen_rounds.py --pages cost carry` and `--pages maker kraken`. Named pages read in full. No stake.

**Yield.** R510 paper net, 20-11 to 19-12, 1x: **3.97 bp a day, 0.79 € on 2,000 €**; close charged **3.38 bp (0.68 €)** (`experiments/xfund_eea_fast/FINDINGS.md:19`, `:26`). Cash **1.21 bp, 0.24 €** (`docs/reviews/yields_20261203.md:10-11`). Expected after that read: **1.8 bp a day at 1x (0.36 €)** (`experiments/xfund_eea_fast/FINDINGS.md:87`). Live 14-day table is funding only: liquid median **0.27 pb/j** (`docs/reviews/live_carry_cause_20261227.md:48`).

## 1. Funding gap compressed
Main reason the book is off its in-sample level.

- In sample, 1x at 7 bp: **+6.65 bp/day** (`experiments/xfund_eea_v1/FINDINGS.md:19`). Nov 1-15: **0.8 bp a day at 1x** (`docs/reviews/yields_20261203.md:29`).
- R510 last ten days **2.60 bp** vs **6.55** (`experiments/xfund_eea_fast/FINDINGS.md:94`). Funding **4.72** (`:21`); last four days **2.06, 2.57, −1.73 and 1.33** (`:42`).
- Live: Kraken volume >$1M, median **0.27 pb/j**; <$100k, **1.85 pb/j** before fees (`docs/reviews/live_carry_cause_20261227.md:48-49`). HL floor: **31** names in 8-14%/yr, **34** negative (`:101-102`). A1: widest-20 |gap| **divisé par environ 3 en 2026** (`docs/STRATEGY_BOOK.md:82`).

## 2. Costs at the measured size
Paper size is **$1,000** a leg.

- R510: Kraken **18.0 bp** before fees, HL **7.6**; with fees **23 and 12 bp, against the 7 bp R508 assumed** (`experiments/xfund_eea_fast/FINDINGS.md:45-46`). PREREG: **$1,000 book walk** (`experiments/xfund_eea_fast/PREREG.md:35`).
- A1: **carnet à 1 000 $** (`docs/STRATEGY_BOOK.md:73`); **2 à 3 fois l'hypothèse 1x** (`:77`).
- R508 thin Kraken, fees out: **16.5** bp at $1,000, **25.3** at $2,500 (`experiments/xfund_eea_v1/FINDINGS.md:79`). With fees **about 15-20 bp** (`:84-85`).
- **1x → 3x costs about 1 bp a day on A1** (`docs/reviews/yields_20261203.md:81`). R510 days 1-10 cost **2.80** (`experiments/xfund_eea_fast/FINDINGS.md:38`).

## 3. Costs at ~50 USD a leg (L152)
Measured on other books. Not a Kraken + Hyperliquid net.

- L152: **at 50 dollars a leg, the size of a 2,000 € account, four venues cost 15.8 bp a side instead of 29.6** (`docs/LESSONS.md:146`; `CLAUDE.md:371`).
- Rung v: **Legs of 50 dollars: Gate 24 bp a side, MEXC 6, Hyperliquid 11, KuCoin 124** (`docs/methods/carry.md:161`). `carry_small_books.csv` has no Kraken venue (`:1`).
- R510: **20 of 20 pass, at $50 a leg** (`experiments/xfund_eea_fast/FINDINGS.md:76`) — filters, not a walk.
- Q16: **Legs of $50 / $100 / $250: 9% / 4% / 0% of 107 coins have a hedge more than 2% off** (`docs/reviews/open_questions.md:17`).
- R508 walked **$500** (thin Kraken **13.5** bp) (`experiments/xfund_eea_v1/FINDINGS.md:79`), not $50.

L152 lowers cost on the four-venue book. It is not a measured raise of this pair’s net bp.

## 4. Price identity / hedge
Not the mean drag. Tail risk remains.

- R508: **Funding share 1.04: price legs cost about 4% of gross** (`experiments/xfund_eea_v1/FINDINGS.md:27`). Ratio **0.998-0.999**; corr **0.90-0.99** (`:54-56`).
- R510 price legs **0.31** bp/day, t **0.32** (`experiments/xfund_eea_fast/FINDINGS.md:22`). Sd **12.9 bp** (`:105`).
- MM identity guard **dropped no coin-day** (`docs/reviews/thin_book_mm_20261223.md:92`). Maker **FAIL**: **on perd 25 à 33 points de base par exécution** (`:10`). Carry those days **+5,4 points de base par jour** gross (`:19`).
- MNT/PONS **identité de prix** unchecked (`docs/reviews/live_carry_cause_20261227.md:160`).

## 5. Waiting for paper proof
Keeps real money in cash. Does not set paper bp.

- **Argent réel : 100 % cash** (`docs/STATUS.md:18`). **R509, vers le 17-02-2027** (`:16`).
- **Le dernier net mesuré reste R510 : 3,97 pb par jour** (`docs/reviews/live_carry_cause_20261227.md:21`). Journals sealed (`:3`). A1: R509 **vers le 17-02 et le 18-05-2027** (`docs/STRATEGY_BOOK.md:79`).

## 6. Leverage kept at 1x
By rule. Raising it would raise bp; that is outside this question.

- **levier 1** (`docs/STRATEGY_BOOK.md:80`). **Levier de la mise 1 : 1, et non 1,5** (`docs/STATUS.md:207`).
- **×1.5 at the stake's limit, on gains and losses** (`docs/reviews/yields_20261203.md:80`). **Le levier 10 autorisé par une règle ne paie pas plus** (`docs/reviews/live_carry_cause_20261227.md:23`).

## Lever without more leverage
**SLOT1: five slots instead of twenty.**

- **Five slots minus twenty at 3x costs: +1.56 bp of capital a day**, t **5.53**; **On Kraken + Hyperliquid 8.92 against 4.39** (`docs/reviews/open_questions.md:108`). **daily deviation doubles (33 against 15 bp)** (same line). **C'est la forme d'une mise, pas un nouvel avantage** (`docs/STATUS.md:201`).
- Smaller size thins the walk (`docs/reviews/yields_20261203.md:86`; `experiments/xfund_eea_v1/FINDINGS.md:79`). $50 on this pair is unmeasured.
- Maker: **none shown on Kraken** (`docs/reviews/yields_20261203.md:85`); R865 FAIL (`docs/reviews/thin_book_mm_20261223.md:11`).

SLOT1 used seen data; R569 waits unread months (`docs/STATUS.md:211`). Weakest: no live net after R510; no Kraken walk at $50.
