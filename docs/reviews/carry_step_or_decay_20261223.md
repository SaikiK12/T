# Step or decay: did Kraken's June 2026 funding rule change shrink the Kraken/Hyperliquid carry? (R923, x_stepdecay_v1), 2026-12-23

## Résumé pour le propriétaire
- **La question.** Le carry Kraken/Hyperliquid (CARRY_KHL) gagne l'écart de funding entre les deux plateformes. Cet
  écart a baissé pendant toute l'année 2026. Le 2 juin 2026, Kraken a changé sa formule : le funding horaire vaut
  désormais la prime du perp divisée par 8 au lieu de 24. Il est donc environ trois fois plus sensible à la prime.
  L'idée testée : la baisse viendrait surtout de ce changement, d'un coup, le 2 juin. Le gain pourrait alors tenir
  au niveau d'aujourd'hui au lieu de continuer à fondre.
- **La réponse, en une phrase.** Non : le carry n'a pas rétréci à cause du changement de règle de juin 2026 ; il
  fond régulièrement, avec une demi-vie d'environ 5 à 6 mois, et il faut prévoir qu'il continue à baisser.
- **Ce qui a bien changé le 2 juin.** La sensibilité du funding de Kraken à la prime a été multipliée par 2,7 du
  jour au lendemain (0,8 à 0,9 jusqu'au 1er juin, puis 2,0 à 2,7). La prime des perps de Kraken par rapport à
  l'indice a baissé de 3,8 points de base (environ 30 à 40 %). Seules 5 des 170 autres dates testées montrent une
  baisse aussi forte. Hyperliquid, qui n'a rien changé, ne bouge pas ce jour-là.
- **Ce qui n'a pas changé.** L'écart de funding durable, celui que le carry encaisse (moyenne sur 14 jours), n'a pas
  baissé le 2 juin (+0,7 pb/jour, non significatif). Il était stable de janvier à mai (7,7 à 9,3 pb/jour), puis il
  a glissé vers 6,2 en septembre. Les deux effets se compensent : la prime a baissé, mais chaque point de prime
  coûte presque trois fois plus.
- **L'argent.** Avec des frais de 14 pb par jambe, le carry a rapporté 6,79 pb/jour du capital avant le 2 juin et
  4,31 après. La baisse a commencé en avril-mai, avant le changement de règle. Ces chiffres sont simulés sur des
  données passées.
- **Ce que ça change pour vous.** Rien sur l'argent réel : tout reste en cash. Pour la suite, il ne faut pas
  supposer que le gain restera à son niveau actuel. Le test décisif se fera sur les données futures, lues le 30 juin
  2027. Le carry « tient » s'il rapporte au moins 3,23 pb/jour d'octobre 2026 à juin 2027. S'il continue de fondre
  comme avant, on attend plutôt 2,1.

## Question and hypothesis
CARRY_KHL earns D, Kraken minus Hyperliquid funding. The gap compressed through 2026. R895 P4 measured the
cross-coin SD of D on the `only_k` coins falling from 28.0 to 10.7 bp/day; R894 measured the flow-term SD falling
from 32.5 to 11.7. SEGMENT (R883) fitted a 6.1-month half-life to R508's monthly net, and the allocator reads that
as a smooth decay. KRAKENHIST (R920, frozen PREREG on `kiro/w12-krakenhist` @ bd4188751, Step 1) dated a formula
change: Kraken's PF_ rate is the hour's average premium / n, capped, with n = 24 and cap 0.25%/h before
2026-06-02 and n = 8 and cap 0.5%/h from it. H-STEP says the compression is mainly a level shift at that date.

## Design (frozen PREREG 6aee8f3f, commit ca6d839e7, before any statistic split at the event)
- Break model (M1307, `lab/stepdecay.py`): y = a + b tau + c P + d (tau - tau_E) P on daily series, with a 13-day
  donut for trailing windows. Errors are calibrated by Monte Carlo: on these persistent series, Newey-West t <= -2
  occurs in 10-23% of no-break draws instead of 2.3% (`power.json`). Placebo at every date 30 or more days from
  the event.
- "Mainly a step" requires four conditions: c < 0 with t <= -2; the step exceeds the pre-trend extrapolated from
  January 15 to September 15; the slope change has t > -2; the placebo p is <= 0.10.
- Series:
  - S1 (decisive): the persistent gap, mean over pairs of |trailing 14-day mean D|.
  - S2 (decisive, mechanism): the premium dispersion, mean over pairs of |daily mean ln(OHLC4 mark / OHLC4
    index)|, from INDEXGAP's candles.
  - S3 (control): S1 built from HL's own funding.
  - S1b (label): the daily |D|.
- Power: the MDE80 of c is 3.84 bp/day on S1, about the whole fall of that statistic. T1 can therefore see a step
  only if nearly all of the fall happened at the event.

## Results (gate 0, seen rows < 2026-10-01)
| series | c at 2026-06-02 | calibrated t | placebo rank | class |
|---|---|---|---|---|
| S1 persistent gap (bp/day) | +0.71 | 0.53 | 148 of 148 | NONE |
| S2 premium dispersion (bp) | -3.81 | -2.83 | 6 of 171 (p 0.035) | STEP |
| S3 HL control (bp/day) | -1.25 | -0.97 | 86 of 149 | NONE |
| S1b daily abs D (bp/day) | +4.92 | 3.06 | 170 of 170 | STEP_UP |

- **T1 = NOT_STEP.** The persistent gap was flat until June (pre-slope -0.03 per 30 days) and declined afterwards
  (-0.68 per 30 days; slope change calibrated t -1.25). The fitted January-to-September fall of 1.80 bp/day comes
  from the post-event slope (+2.25), not from the step (-0.71).
- The premium stepped down at the event: 79% of its fitted fall, and HL shows no break. The daily |D| stepped up,
  because Kraken's rate now passes three times more of each hour's premium.
- Post hoc, on the top 20 pairs' persistent gap (SEGMENT P5's statistic): c +2.79 (t 0.46), placebo rank 108 of 148.
  The pre-trend accounts for the whole fall, 31.2 (Jan) to 18.9 (Sep).
- **T3:** the slope of 24 x Kraken's rate on the premium moved from 0.80-0.88 (2026-05-26..06-01) to 1.54 (06-02)
  and 2.05-2.68 (06-03..06-09). The 30-day ratio is 2.67, which replicates R920.
- **T2 at gate 0 (labels):** R275's book on R508's 111 pairs, K 20, 273 days, 176 trades. Net per capital-day
  before and after the event:

| cost | before | after | after minus before |
|---|---|---|---|
| 1x | 7.21 | 4.80 | -2.41 (t -1.49) |
| 2x | 6.79 | 4.31 | -2.48 (t -1.51) |
| 3x | 6.37 | 3.82 | -2.55 (t -1.53) |

  The break model on the book's daily net gives c +2.98 (t 1.02) and a pre-slope of -1.21 per 30 days. The monthly
  2x net was 10.31 (Jan), 2.97 (Apr), 6.50 (Jun) and 2.43 (Sep). Post hoc on the full months, the half-life is 5.1
  months (95% range 3.1-13.8).
- Every cell is above cash (1.13 bp/day) and the stake bar (1.52) in sample.

## Forward test (T2, decisive; M1308)
The same book runs on decisions from 2026-10-01 to 2027-06-29, read once on or after 2027-06-30T01:00Z with
`scripts/run_x_stepdecay.py forward --root <root>`. The data comes from R509's forward root (Actions cache of
`claude-carry-paper.yml`) or from a public-API rebuild between 2027-06-30 and 2027-09-30.

The rule compares two forecasts made from N_post = 4.311 bp/day at 14 bp:
- the step forecast, 4.31;
- the forecast from SEGMENT's 6.1-month half-life, 0.49599 x 4.311 = 2.14.

The book passes if it nets at least the midpoint, **3.225 bp/day**. Under either model, the rule classifies
correctly about 78-80% of the time at this N_post (`power.json`).

Disclosure (orchestrator, after the freeze): the lab had already seen 2026-11-20..2026-12-19 of this window through
R510's look 1 on 2026-12-19 (all-coin R275 book: 3.97 bp/day at 1x measured costs, 2.91 with costs doubled). At the
read, T2 is also reported as a label on 2026-12-20..2027-06-29, the days unseen at the freeze, with
`scripts/x_stepdecay_forward_label.py`.

## What it changes
- The allocator keeps the decay model for CARRY_KHL, with a half-life of 5-6 months. The post-change level is not a
  flat forward expectation.
- Kraken's formula change moved the premium, not the price of the imbalance that the carry earns.
- No money decision follows from this lane. It adds 19 trials against 9,787,464 in the program.
- Forecasts: F916 (T1 STEP_FORMULA, p 0.07) resolves 0, F917 (S1 STEP, 0.12) resolves 0, F918 (S2 STEP, 0.30)
  resolves 1. F919 (T2 PASS, 0.35) waits for the forward read.

## Not checked
- The impact-mid premium itself: the mark is R920's proxy.
- Whether the new caps ever bound.
- AR(1) adequacy of the Monte Carlo errors. The placebo ranks do not rely on it.
- Sources: `experiments/x_stepdecay_v1/FINDINGS.md`, `results/summary.json`, `results/posthoc.json`.
