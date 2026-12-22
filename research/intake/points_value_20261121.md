# What venue points programs paid, per dollar of volume: read by Claude, 2026-11-21 (Bet 3 of the breakthrough review)

> **Corrected 2026-12-22: the division below is wrong by a factor of about eight.** 1.2 billion over 500 billion is 24 bp, not 3; 675 million over about 0.6 thousand billion is 11 bp, not "1 bp or less". The conclusion
> ("noise for a carry book") does not stand. Reopened as POINTS1 in [the register](../../docs/reviews/open_questions.md).

- **Question.** Can a hedged book capture venue incentives (points, then tokens) for a return that matters?
  - The lab's rule: never count points at a hoped-for price. Measure realized value per unit of what earns points.
- **Sources.** Search summaries of news and data pages, listed below. No page was read in full. The numerators are
  well reported; the volume denominators are approximate. **Order of magnitude only.**

## Realized value at the token launch
| Program | Distributed | Value at launch | Eligible window | Volume in the window (approx.) | Value per volume |
|---|---|---|---|---|---|
| Hyperliquid (genesis, 2024-11-29) | 310M HYPE (31% of supply), about 94k users | "over $1.2 billion" (The Block) | points 2023-11..2024-05, then L1 phase to 2024-11 | cumulative perps volume passed $500B by 2024-12-13 (CoinDesk, DefiLlama) | about 3 bp at the launch price |
| Lighter (2025-12-30) | 25% of supply for Seasons 1-2 (about 12M points) | about $675M on the first day (Bubblemaps, via HTX) | S1 private beta to 2025-09-30; S2 public mainnet to December | about $165B (Sep), $193B (Oct), $232B (Dec) a month | 1 bp or less (S2 alone is about $0.6T) |

Notes:
- Hyperliquid's tokens rose several-fold after the launch, so holders earned far more. That return is token price
  risk, not points.
- Lighter removed Sybil, self-trade and wash points before the launch.

## Programs running in 2026 (search summaries, terms to read at the source before any use)
- RISEx "Ignite" S1: 200k points a week, 2026-07-20 to no later than 2027 Q2.
- Paradex S3: 4M XP a week.
- Pacifica: 10M points a week.
- Extended: up to 600k a week, before its token launch.
- GRVT S1: rewards trading, liquidity and open interest.
- AFX and ADEN: seasons.
- Ended: Aster's trading points (2026-03-29). Hyperliquid runs no later season (eco.com summary).

## What it means
- **Points pay per unit of volume:** about 1-3 bp of volume at launch prices on the two largest programs.
- **For a carry book they are noise.** $10k of capital turns over about $20k a month, worth a few dollars of points.
- **For a strategy that trades real volume, they are a rebate.** On a zero-fee venue, 1-3 bp of volume can turn a
  break-even make-and-hedge book positive.
  - So Bet 3 joins Bet 2: run the make-and-hedge book on a zero-fee venue with points, and count the points at zero in
    every decision. Report them as an option on top.
- **Kill.** Wash and self-trade filters remove volume that is not real risk-taking, so points never justify volume
  that loses before them.

## Sources
- The Block, "Hyperliquid airdrops over $1.2 billion worth of tokens…":
  https://www.theblock.co/amp/post/328769/hyperliquid-airdrops-over-1-2-billion-worth-of-tokens-to-users-as-hype-crosses-4-billion-fdv
- CoinDesk (2024-12-13), cumulative Hyperliquid volume past $500B:
  https://hotfix.coindesk.com/markets/2024/12/13/ether-volume-overshadows-bitcoin-on-hyper-liquid-as-platform-activity-hits-500-b
- HTX news, Lighter airdrop of $675M: https://www.htx.com/news/airdrop-of-675-million-sparks-distribution-controversy-light-zSlwK3Oy/
- The Block, Lighter LIT launch: https://www.theblock.co/news/ecosystems/2025-12-30-lighter-native-token-lit-383940
- CryptoSlate / The Block, perp DEX monthly volumes in 2025:
  https://www.theblock.co/post/373210/perp-dex-monthly-trading-volume-1-trillion-usd-hyperliquid-aster-lighter
- Decrypt, RISEx Ignite S1: https://decrypt.co/374238
- eco.com on Hyperliquid's seasons: https://eco.com/support/en/articles/15039718

## POINTS1, measured on 2026-12-22 (M595; replaces the table above)
**Result: since late 2025 a dollar traded in a points programme has earned about 1.7 bp, five programmes pooled, for a
cost of 2 to 9.** Over the 13 programmes not seen before registration the median is 4.6 bp, so the registered kill (under 5) is met, by less than the error of
the inputs. The five recent launches, and the share of venues that never issue a token, are what closes the lead.

v = tokens to traders × close of the first day ÷ (sides × volume of the programme). Sides is 2 on an order book, since
both the buyer and the seller earn, and 1 where a pool is the other side. That both sides earn is read for RISEx only and
assumed elsewhere. The cost is per dollar traded on the paying venue, its fee and half-spread plus the hedge's.

| Venue | First day | Tokens (M) × price | Volume ($bn) | Sides | v (bp) | Tokens / volume read from |
|---|---|---|---|---|---|---|
| dYdX, epoch 0 | 2021-09 | 3.84 × 13.03 | 13.8 | 2 | 18.1 | page / press |
| Vertex | 2023-11 | 100 × 0.26 | 12 | 2 | 10.8 | snippet / press |
| Aevo | 2024-03 | 30 × 3.25 | 25.5 | 2 | 19.1 | page / undated page, may be later than the launch |
| Drift | 2024-05 | 120 × 0.278 | 20 | 2 | 8.3 | page / press, "more than", since the venue opened |
| Orderly | 2024-08 | 92 × 0.206 | 21 | 2 | 4.5 | page / fees of April to August at 3 bp, **assumed** |
| Hyperliquid (seen before) | 2024-11 | 310 × 6.25 | 404 | 2 | 24.0 | page / the lab's candles |
| SynFutures | 2024-12 | 750 × 0.104 | 210 | 1 | 3.7 | snippet / press |
| Bluefin | 2024-12 | 131.9 × 0.26 | 37 | 2 | 4.6 | page / page, spot included on both sides |
| Avantis | 2025-09 | 125 × 0.21 | 18 | 1 | 14.6 | snippet / undated newsletter |
| Aster, stage 1 | 2025-09 | 704 × 0.402 | 86 | 2 | 16.5 | page / venue candles; close of 2025-09-17 on Aster's own spot market (0.883 two days later); all volume since 2023, and 33 bp on stage 1's own window |
| Lighter (seen before) | 2025-12 | 250 × 2.67 | 1,313 | 2 | 2.5 | page / venue candles |
| Paradex | 2026-03 | 250 × 0.072 | 250 | 2 | 0.4 | press / press |
| Backpack | 2026-03 | 250 × 0.229 | 345 | 2 | 0.8 | snippet / venue candles, spot left out |
| edgeX | 2026-03 | 250 × 0.658 | 565 | 2 | 1.5 | snippet / fees at 5.3 bp, a floor on volume, so v is a ceiling |
| GRVT | 2026-07 | 280 × 0.244 | 381 | 2 | 0.9 | press, whole community share, so v is a ceiling / venue candles |

- **The kill line.** Median 4.6 bp: met as written. MYX is left out, because no volume before its launch was found; with
  it the median is between 4.5 and 6.5. **If only one side of each trade earned, the median would be 9.3 and the line
  would not be met.** At a cost of 2 it is not met either. The mean is 8.0 bp, 5 with eight programmes that never paid;
  those were not counted, so F588 is void.
- **Later launches paid less.** Before October 2025, 10 programmes, median 12.7 bp (10.8 without Hyperliquid); since then
  5, median 0.9, the largest 2.5; with one side only, still 0.7 to 2.9 for four of them and 5.1 for Lighter. This cut was
  chosen after seeing the table. It fits volumes of hundreds of billions for pots of 18 to 170 million dollars (Lighter 666).
- **The first weeks.** With a fixed number of points a week, a week's dollar earns v × (mean week ÷ that week).
  Lighter: 25 bp in its third month, 1.0 in November 2025. Hyperliquid: 50 bp in January 2024, 16 in March. GRVT and
  edgeX traded about 20 times more in a mean month than in their first two, but Backpack 1.8 times, and Paradex,
  SynFutures and Orderly less than once: at those four the first weeks paid little or nothing more. Fixed weekly points come
  from search summaries for Hyperliquid and Lighter, and are assumed for the others. The ratios are of fees where volume was not found. Lighter's first months were a private beta.
- **How often a token comes at all.** DefiLlama's open-interest list keeps dead venues. Of the 20 that first appear on it
  between October 2024 and December 2025 without a token, 5 have issued one by 2026-12-22 (Paradex, GRVT, edgeX, Lighter,
  Aster) and 15 have not (Extended, Ostium, Pacifica, Hibachi, Reya, Satori, defx, Vest, Ethereal, Astros, Nado, Monday,
  Capybara, Denaria, satoshi-perps). Some of the 15 may still do it. Whether each ran a points programme was not checked,
  and a date on the list is not always the opening day.
- **So arriving early does not pay either, on what can be measured.** In their programme's first two months, edgeX paid
  30 bp, GRVT 16, Backpack 1.5, Paradex 0.3 (fixed weekly points assumed): mean 12. Times one chance in four of a token, 3 bp
  expected (6 if one side only earns) for a cost of about 5 that is paid for sure. To break even at one in four, a dollar must be worth 20 bp if the token comes.
- **RISEx, the one programme read at its own page.** 200,000 points a week from 2026-07-20 to the second quarter of
  2027 at the latest, about 49 weeks; volume 0.54 to 1.17 billion a week with no growth since October. If the token
  comes at the 200 million valuation of its 2025 sale with 25% for points (both assumed), v is about 6 to 7 bp; times one in
  four, under 2, for a cost of 5 (it charges 3 bp to take, 1 to make, plus the hedge). Closed.
- **Variational** forbids "resource-farming" in its terms. Not considered.

**What could be wrong.** The registration was written before the other programmes were read, but committed after
(6e91af11a, 17:06 UTC), so the order rests on this page's word. ApeX, Zeta, RabbitX, Gains, Level, Kwenta, Derive and
others were not covered. dYdX counts its first epoch only, not the 50 million tokens given to past users. Volumes from press are "more than" or undated; token counts from snippets were not read on
the venues' pages; several pots also paid holders, pools or referrals, which overstates v; the first-day close is not
what a small account could sell at; accounts removed as farmers got zero.

**Status: closed, as a trade made for the points.** Points stay what the first page called them, a rebate on trades a book
makes anyway, counted at zero in every decision. What would reopen it: a venue where a hedged dollar costs under 1 bp
and whose terms allow it, or a token already announced with its share for traders and its date.
Kiro's scan carries the old "1 to 3 bp": right for the last year, for another reason.
