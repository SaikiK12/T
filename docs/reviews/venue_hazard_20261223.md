# Venue failures by class: what the public record says for Kraken and Hyperliquid (2026-12-23)

## Résumé pour le propriétaire
- **La question.** Le carry Kraken + Hyperliquid perd surtout si une des deux plateformes fait faillite ou se fait
  pirater. Cette revue compte les faillites et piratages qui ont coûté de l'argent aux clients, de Mt. Gox (2014) à
  2026, par classe de plateforme, puis règle les entrées « faillite de plateforme » de l'allocateur.
- **Kraken (bourse régulée UE/US de plus de 10 ans) : aucune faillite connue dans sa classe.** Les plateformes
  régulées en Europe ou aux États-Unis du top 20 (Bitstamp, Coinbase, Kraken, Gemini) totalisent 51,5 années de
  plateforme depuis 2013 sans perte client (intervalle 90 % : 0 à 5,8 % par an). Les quatre pertes du top 20 (Mt. Gox,
  Bitfinex, BTC-e, FTX) sont toutes des plateformes non régulées : 4 sur 223 années, environ 1,8 % par an.
- **Pour Kraken, l'allocateur passe de 1,7 % à environ 1,0 % par an**, avec une perte « tout ou rien » (1 cas sur 4
  perd tout, comme BTC-e ; les 3 autres ont fini remboursés en valeur nominale) au lieu de 25 % fixes.
- **Hyperliquid reste dans la classe la plus risquée pour l'allocateur** (≈ 5 % par an, perte finale moyenne 49 %).
  Sur le papier, il a plus de deux ans ; mais son pont vers Arbitrum est signé par ses validateurs, et ces validateurs
  ont déjà voté pour clôturer un marché à un prix choisi (JELLY, mars 2025 : le coffre HLP a encaissé la perte, les
  utilisateurs non). Les DEX « gros et anciens » de nos données n'ont que 0,7 année de plateforme : trop peu pour
  donner un taux.
- **Ce que ça change pour vous :** presque rien sur les montants (voir `docs/reviews/allocator_v3_20261223.md`). Le
  risque qui fixe la taille reste la faillite d'Hyperliquid : ne mettez sur Hyperliquid que ce que vous accepteriez de
  perdre d'un coup.

## Method
`scripts/venue_hazard_classes.py` writes `docs/reviews/venue_hazard_20261223/classes.csv` and `summary.json`. It is
descriptive: there is no lane and no id.

- **Event:** a failure or hack that cost customers money at the event (claims frozen or cut). Hacks the venue covered
  at once (Bitstamp 2015, Binance 2019, KuCoin 2020, Bybit 2025) are listed with severity 0 and are not counted.
- **Severity:** the share of the claim lost. "Event" is the loss within the year. "Final" is the nominal loss in the
  claim's currency after recoveries.
- **CEX denominator:** the room's top-20 count, 20 venue slots per year from 2013-01 to 2026-09 (274.9 venue-years;
  `docs/reviews/room_20261203/reader_venue_failures.md`, Q2, which used 260). The four EU/US-regulated venues that
  were in the top 20 are split out: Bitstamp (customer service since 2011-08), Coinbase (2012-10), Kraken (2013-09-10)
  and Gemini (2015-10-25). C1 counts them from their 10th year. Their dates and regulators are tagged [K]: public
  record, not re-fetched in this session.
- **DEX denominator:** the derivatives venues, pools and house vaults of `docs/reviews/vault_hazard_20261222`. The
  DefiLlama TVL histories in `data/vault_hazard_20261222/tvl` are streamed and stop at the first point on or after
  2026-10-01.
  - C3 = time with TVL >= $1B and at least two years since the slug's first TVL point.
  - C4 = that review's 86.8 venue-years at TVL >= $10M (`hazard.csv:8`) minus C3.
  - The events are that review's four venue failures, each classed by the venue's state at the event.
- **Intervals:** Garwood (exact Poisson) 90% intervals. The allocator draws the rate from Gamma(events + 0.5,
  venue-years), a Jeffreys posterior, so a class with no event still gets half an event.

## Classes (`classes.csv`)

| Class | Venue-years | Events | Rate/yr | Jeffreys mean | Garwood 90% | Customers lost, at event / final |
|---|---|---|---|---|---|---|
| C1 EU/US-regulated CEX > 10 years | 13.2 | 0 | 0 | 3.8% | 0-22.8% | none |
| C1b the same venues, any age (top 20) | 51.5 | 0 | 0 | 0.97% | 0-5.8% | none |
| C2 other CEXs (top 20) | 223.5 | 4 | 1.79% | 2.0% | 0.61-4.10% | 84% / 25% |
| all top-20 CEX (allocator v2: 4 / 266.7) | 274.9 | 4 | 1.45% | 1.6% | 0.50-3.33% | 84% / 25% |
| C3 DEX > 2 years and TVL >= $1B | 0.72 | 0 | 0 | (70%) | 0-418% | none |
| C4 other DEXs (TVL >= $10M) | 86.1 | 4 | 4.65% | 5.2% | 1.59-10.63% | 99% / 49% |

- **C2 events.**
  - Mt. Gox 2014-02 lost 100% at the event; its final share is not found.
  - Bitfinex 2016-08 cut every account by 36.067%; the BFX tokens were later redeemed at $1.
  - BTC-e 2017-07 lost 100%, with about 0% recovered.
  - FTX 2022-11 lost 100% at the event; the plan pays 100% plus interest of petition-date claims.

  The sources are the reader's rows 26-28 and 35 [S], and the Mt. Gox trustee site (fetched).
  - The trustee site says repayments are still running and moves the deadline of the base, early lump-sum and
    intermediate repayments to 2027-10-31.
  - Mt. Gox's final share is set to 0, the reader's nominal view. That is an assumption.
- **Outside the top 20** (context, not in any rate): QuadrigaCX (13.1% paid), Cryptopia, Zaif and Thodex (0%).
- **C4 events.**
  - Drift 2022-05 (bad debt, made whole).
  - Mango 2022-10 (oracle manipulation, largely returned).
  - Drift 2026-04 (admin takeover, 95% final loss).
  - AFX 2026-07 (bridge validator keys, 100%).

  All four had TVL under $1B before the event; the largest was Drift at $307M.
- **C3 is empty in our data.**
  - Its 0.72 venue-years come from Synthetix v2's debt pool (0.62), Drift (0.07) and Jupiter's JLP (0.02).
  - The class's natural members (large spot AMMs and lending markets) are not in the lab's derivatives denominator.
  - A rate for C3 would be the prior's half event.

## Which class Kraken and Hyperliquid belong to, and why
**Kraken: C1.**
- It is EU/US-regulated: US FinCEN MSB and state licences, MiCA authorisation in Ireland, and EEA derivatives through
  its Cyprus investment firm (PEDSL-CY, `docs/reviews/owner_checks_20261223.md`) [K].
- It has served customers since 2013-09, so it is in C1 from 2023-09.
- C1 alone holds 13.2 venue-years. With no event, its Jeffreys mean (3.8%) would be the prior, not data. The allocator
  therefore uses C1b, the same regulated venues at any age (0 / 51.5): a superset with the same regulation and no
  customer loss.
- No C1 event exists to give a loss share, so the severity is C2's final losses [0, 0, 0, 1] (mean 0.25, the same
  mean as v2's fixed 0.25).
- The Kraken blog page on MiCA returned HTTP 404 in this session (`sources.json`), so the licence is not re-verified
  here.

**Hyperliquid: formally C3 on age, assigned C4.**
- **Age and TVL.** Trading has run since 2023 [K], so it passes the two-year test. Its TVL is the USDC in its bridge,
  and that series is not in the lab's data. HLP alone peaked at $609M (`vault_hazard_20261222/denominator.csv`). So
  the $1B test is not verified here.
- **Bridge and validator set.**
  - Hyperliquid's bridge docs: "The withdrawal from Arbitrum is handled entirely by validators" (`bridge2`, sha256
    `ef632603...`).
  - Its staking docs: "A quorum is any set of validators that has more than ⅔ of the total stake in the network" and
    "it is an essential responsibility of every staker to only delegate to trusted validators" (`staking`).
  - A bridge signed by a validator quorum fails the way AFX did in 2026-07 ("bridge validator keys", 100% lost): a C4
    event, not a C3 one.
- **JELLY, 2025-03-26** (wiki page `hyperliquid-co.gitbook.io`, sha256 `6a50e340...`; the domain is not the official
  docs domain, so the page may be community-written).
  - The attacker's liquidated short was "transferr[ed] ... to the HLP vault".
  - "the validator set convened and voted to delist JELLY perps" ("all validators approving within 2 minutes").
  - "All JELLY positions were settled at the opening price of $0.0095".
  - "JELLY long position holders refunded by Foundation at advantageous settlement price (0.037555)".

  HLP took the hit; its 14-day step was still +0.35% (`vault_hazard_20261222/events.csv`, the JELLY row). Users did
  not lose. But it shows a validator vote can settle open positions at a chosen price.
- **Liquidation socialisation** (`liquidations`, `adl`).
  - "Positions that are below 2/3 of the maintenance margin can be taken over by the liquidator vault", a part of HLP.
  - "During backstop liquidation, the maintenance margin is not returned to the user."
  - When an account goes negative, "the users on the opposite side of the position are ranked by unrealized pnl and
    leverage used" and auto-deleveraged.
  - "a user who has no open positions will not socialize any losses of the platform."

  For the carry, this means the winning HL leg can be closed by ADL in a crash. That breaks the hedge without taking
  the deposit. The allocator does not model ADL (not checked).
- **The input.** C4: Gamma(4.5, 86.1), mean 5.2% a year, final severities [0, 0, 0.95, 1.0]. This is v2's DEX value
  with C3's 0.72 venue-years removed. Lighter, Orderly and Extended (under two years or under $1B) get the same C4
  input.

## Allocator inputs (set in `scripts/allocate.py`, `--venue-inputs review`, the v3 default)

| Shock | v2 | v3 (this review) |
|---|---|---|
| kraken_failure | 4 events / 266.7 vy, severity 0.25, low/high 0.8% / 2.7% | 0 / 51.5 vy (C1b), severities [0, 0, 0, 1], Garwood 0 / 5.8% |
| hyperliquid_failure | 4 / 86.8, [0, 0, 0.95, 1.0], 1.57% / 10.5% | 4 / 86.1 (C4), same severities, 1.59% / 10.6% |
| lighter / orderly / extended | as Hyperliquid | C4, as Hyperliquid |

The old values are the sensitivity row "venue inputs: v2" in `research/allocator/2026-12-23.md`. The hazard low/high
runs use the Garwood bounds above.

## Not checked
- The CEX member list, launch dates and regulators [K], and all C2 recoveries except the Mt. Gox site, are secondary or
  from the public record. The FTX/Kroll site returned HTTP 403.
- Mt. Gox's final recovery share in claim terms was not found; it is set to 0 (the reader's nominal view).
- Hyperliquid's bridge TVL and the exact launch date. ADL and governance settlement are not modelled.
- CeFi lenders (Celsius, Voyager, BlockFi, Gemini Earn) are not exchanges and are left out. Gemini Earn would be a
  Gemini event with a final loss of 0 in kind.
- Top-20 membership by year is an assumption (20 slots a year), as in the reader. Survivorship makes C2's rate a floor.
- Spot AMMs and lending markets, the natural C3 members, are not in the lab's data.
