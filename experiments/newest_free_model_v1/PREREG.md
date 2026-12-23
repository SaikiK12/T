# R579 `newest_free_model_v1`: is the first to copy the newest free model paid by those who are slow to change?

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-23. Code: `scripts/run_newest_free.py`, tests `tests/test_skill_pay.py`. Method M606. A Sonnet critic read it before the freeze: eleven points, all applied (section 10).

## 0. What is already known
- **Here.** `seen_rounds.py --pages`: `numerai`, `meta-model`: one scout's note, "no primary data found" (`docs/reviews/room_20261201/quants_small.md:90-92,124`); `crowdsourced`, `originality`, `forecasting tournament`: no page. M604 (2026-12-23) measured what all stakers
  earned together. "Arriving early" was tested on new coins and new venues (EARLY1, R570), not here.
- **At the source.** Numerai gives its own models' forecasts away with each version of its data "so that anyone can easily submit them and stake on them if they want" ([models](https://docs.numer.ai/numerai-tournament/models)), and tells the late: "you'd be better off
  staking on one of the newer benchmark models until you have time to catch back up" ([post of 2023-10-28](https://forum.numer.ai/t/benchmark-models/6754)). It pays being right (CORR) and adding to the crowd (MMC, "meta model contribution"; paid "for rounds starting on or
  after January 2nd, 2024", [post](https://forum.numer.ai/t/mmc-staking-starts-jan-2-2024/6827)).
- **What January 2027 pays** ([staking](https://docs.numer.ai/numerai-tournament/staking)): 16 x NBMC + 32 x NMMC, loss at most the stake, gain at most twice the stake. NBMC is what a forecast adds to the free model itself: an exact copy of the one free model gets zero there,
  as long as the site keeps that model as the reference; a blend gets something else. Only NMMC is left to a copier.
- **The step that cannot be checked today.** NMMC is the same idea as MMC, but measured after both sides are neutralized, on a new target, over sixty days. The site never publishes both for the same round (tables 1000 to 1400 looked at). Twenty-day and sixty-day MMC of the same
  models agree only half-way (correlation 0.5 to 0.8 in four rounds, −0.1 in a fifth). **So every word below speaks of the old MMC, not of January's pay.**
- **Names.** Richard Craib (the founder: pay the change in the crowd's score), "Murky" and "Mike" (its formulas). In the academic field: David Budescu, Eva Chen, 2015, weight people by what they add to the crowd ([paper](https://pages.stern.nyu.edu/~eyoon/seminar/dbudescu/Paper.pdf), summary).
- **Seen data.** Tables of 14 rounds (1000 to 1400): on twelve of them the free models of Faith, Faith II and Quantum trained on sixty days were above zero almost every time. Eight rounds of the newest one (Unity) in progress: NMMC above zero in all eight. **No score of any free
  model was read for the rounds before 1000.** Two files on disk hold some of them unread (`bench.json`, rounds 965 on; `newest_free.json`): only dates and counts were printed.

## 1. Question, mechanism, worth
- **Question:** in the time between the day a version's free models can be copied and the day of the next version, is the mean MMC of an equal share of these models above zero?
- **Who pays, and why:** by construction MMC is about zero on average over the stakes (measured on twelve rounds: −0.0001 to +0.0003). A stake left on an old model keeps the crowd's forecast old, and that is what makes the new one "original". The money comes from the fund's
  treasury in new coins; the slow stakers set the price.
- **Barrier: none.** Everybody can copy; one line uploaded once runs on the site's own machines. So the gain should shrink as the crowd copies.
- **Worth** (assumed, if NMMC pays what MMC did): 0.004 is 32 x 0.004 = 13% of the stake a round, four rounds a year: about +50% a year in a coin whose own yearly swing is about 90%. On 300 € of coin, some 150 € a year, give or take 270 €.

## 2. Data
The site's public interface, no account: for each of 31 free models, its scores in each resolved round (sha256 in `inputs.json`). Kept: rounds opened from 2024-01-02 where the model had a submission. The site also fills in past scores for rounds before a model's release: they
are dropped by the dates below.

| Version | Copied from | Its free models | Named on that day |
|---|---|---|---|
| Rain (v4.2) | 2023-10-29 | example, ensemble | the file, not the models |
| Teager targets | 2023-11-30 | six models | one, teager20 |
| Midnight (v4.3) | 2024-01-14 | five | "several" |
| Atlas (v5.0) | 2024-09-28 | four; every stake had to change that day | the example |
| Faith (v5.1) | 2025-11-01 | four | the example's recipe |
| Faith II (v5.2) | 2025-12-16 | eight | one, ender20 |
| Quantum (v5.3) | 2026-07-16 | two | both |

Dates: the day after each announcement ([list](https://forum.numer.ai/c/announcements/8)); for Atlas the day after the announced change of all scores. **Assumed:** a version's models were all there from its first day. If one was added later, its filled-in past enters with
hindsight; the site does not publish the day a model was made to people without an account.

## 3. Rule, measure and words
- Each round: the plain mean of the MMC of the newest version's free models, over the horizon that was paid (twenty days before round 1343, sixty after). No model is chosen.
- **The read: rounds opened from 2024-01-02 and numbered under 1000** (about 345 rounds, 16 months, never looked at). They hold **two versions, Midnight and Atlas**, and nine rounds of a third: the word speaks of those. Error: averages of consecutive blocks of 40 rounds (twice the
  length of a score).
- **EARLY PAYS:** the mean is more than 2.5 errors above zero. **NOT WORTH COPYING:** a mean of 0.0015 (5% of the stake a round) is more than 2.5 errors above it. **OPEN:** neither.

## 4. How often each word comes out (made-up scores, same code, 4,000 each)
| True mean | overlap only, spread of a score 0.006 / 0.010 | half of the swings drift slowly, 0.006 / 0.010 |
|---|---|---|
| 0 | EARLY PAYS 3% / 2%; NOT WORTH 16% / 8% | 7% / 8%; 23% / 15% |
| 0.002 | 26% / 11%; 1% / 2% | 28% / 19%; 6% / 7% |
| 0.004 | 70% / 34%; 0% | 57% / 33%; 1% / 2% |
| 0.006 | 95% / 62%; 0% | 84% / 51%; 0% / 1% |

The two spreads are assumed (over all models of a round it is 0.009 to 0.013). A mean of 0.001 to 0.003, worth 13 to 40% a year in coins, will most often be OPEN. Two versions are two draws of "how good is a new version": no limit protects against that.

## 5. Read beside it, deciding nothing
Rounds 1000 to 1362 (partly seen); by version, with the number of models and of rounds without a score; each model alone; by age (first 90 days, 90 to 180, later); by fifth of the read, with the largest fifth's share and the mean without it; sixty-day MMC where it exists; and the
**newest version less the one before it in the same rounds**, which is the mechanism without the market's mood.

## 6. It failed because (written before)
1. In 2024 the free models were what beginners staked on: copies were already in the crowd from the first week, so MMC was zero or less.
2. Sixteen months hold about eight separate blocks: OPEN is the likely word.
3. The twenty-day score of 2024 is not the sixty-day neutral one of 2027.
4. Atlas forced everybody to change the same day, as Unity did on 2026-11-06: no slow crowd was left there, and that is the case nearest to now.
5. A coin that loses half its value eats any such gain: this test says nothing about the coin.

## 7. Forecasts (`registry/forecasts.csv`)
- EARLY PAYS: 0.22. NOT WORTH COPYING: 0.12. (No family here has a pass share for this; carry-like payers pass 49%, but the power is 0.3 to 0.6.)
- In the same rounds, the newest version's MMC is above that of the version before, over all rounds where both exist: 0.75.
- Rounds from 1000 on: mean above zero with t over 2: 0.70 (the seen part says yes).

## 8. What each answer changes
- **EARLY PAYS:** a paper lane on Unity's free model is frozen: its scores are public, so no account and no coin are needed. First read when rounds 1393 to 1432 are all scored (about 2027-04-05), second under January's rule (about 2027-07-05). A stake may be proposed after the second.
- **OPEN:** the same free lane, and no stake before both reads say yes at 2.5 errors.
- **NOT WORTH COPYING:** no lane; the site's own public scores of Unity's model are looked at once, on 2027-07-05, because the partly seen part (Faith to Quantum) points the other way.
- Whatever the word: **no order, no coin bought, no account opened by the lab.**

## 9. What it does not measure
January offers one free model after a forced change, paid by another formula; this reads two to six older ones under the old formula. A yes says that being first was paid once, not that it will be.

## 10. The critic's points
MMC is not NMMC (now said in 0, 3, 9); originality was not paid before 2024-01-02 (the read starts there); the word covers two versions (named); shares and counts promised but not computed (now in the code); lists and dates partly without a source (labelled); power without slow noise
(added, limit raised from 1.9 to 2.5); "zero on average" softened; exact copy only; transfer to January limited; the word changed nothing (section 8 now differs); a file on disk with unread scores (said). Checked and right: versions, dates of five posts, horizons, blocks, the 16/32 rule.
