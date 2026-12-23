# Hyperliquid's class for the carry leg: the C3 base rate from DefiLlama TVL histories and hacks (2026-12-23)

## Résumé pour le propriétaire
- **La question.** La perte « 1 année sur 100 » de l'allocation papier (environ 16 % de la mise) vient d'une seule
  entrée : la faillite d'Hyperliquid, classée jusqu'ici dans les « petits DEX » (environ 5 % par an), faute de données
  sur les gros DEX anciens. Cette revue construit cette classe (C3 : un DEX de plus de 2 ans avec plus de 1 milliard $
  déposés) à partir des historiques publics de DefiLlama (627 plateformes vérifiées, données arrêtées au 2026-09-30).
- **Hyperliquid est bien en C3** : son pont garde plus de 1 milliard $ depuis le 2025-06-09, deux ans après ses
  débuts (2023-06-09). Pic avant la coupure : 7,4 milliards $.
- **Mais C3 n'est pas plus sûr pour une plateforme de perpétuels.** Les DEX de perpétuels et les ponts en C3 cumulent
  28,1 années de plateforme, avec **une faillite** : Drift, le 2026-04-01 (prise de contrôle de l'administration, 95 %
  des dépôts perdus au final). Drift avait dépassé 1 milliard $ à plus de 3 ans d'âge. Taux : 3,6 % par an (intervalle
  90 % : 0,2 à 16,9 %) ; l'allocateur tire en moyenne 5,3 % par an, contre 5,2 % pour l'ancienne classe.
- **Les grosses plateformes de swap et de prêt** (Uniswap, Aave, Curve, Lido, Maker…) ont 72,8 années en C3 : 12
  piratages ont coûté de l'argent aux déposants, mais tous partiels (perte moyenne 3,2 %, au plus 18 %, Kelp en
  2026-04). Aucune faillite. Leurs risques (bugs de contrat) ne sont pas ceux d'Hyperliquid (pont signé par ses
  validateurs, oracle, liquidations) : elles servent de contrôle, pas d'entrée.
- **Ce que ça change pour vous : presque rien.** À 10 000 €, carry 42 % à 2x, +218 € par an au-dessus de l'échelle
  Livret A (contre +228 €), perte 1 année sur 100 de 15,7 % (1 566 €) au lieu de 16,2 %. La poche « barbell » reste à
  3,3-3,9 %. La règle ne change pas : ne mettez sur Hyperliquid que ce que vous accepteriez de perdre d'un coup.

| Mise | Poids, levier | Gain sur l'échelle | Perte 1 an sur 20 | Perte 1 an sur 100 | P(battre l'échelle) | Barbell : poche, gain |
|---|---|---|---|---|---|---|
| 2 000 € | carry 41 % @2x | +39 € | 2,3 % (46 €) | 15,5 % (311 €) | 79 % | 3,3 %, −2 € |
| 10 000 € | carry 42 % @2x | +218 € | 2,2 % (215 €) | 15,7 % (1 566 €) | 81 % | 3,8 %, +9 € |
| 50 000 € | carry 41 % @2x | +1 038 € | 2,2 % (1 114 €) | 15,6 % (7 783 €) | 80 % | 3,8 %, +63 € |

## Method (`scripts/venue_hazard_classes.py c3-fetch`, `c3`)
- **Data.** `data/venue_hazard_c3_20261223` (provenance `docs/provenance/venue_hazard_c3_20261223.json`, linked in the
  pool).
  - `https://api.llama.fi/hacks`, fetched 2026-12-23T05:15:21Z, sha256 `3dbc1638477e4521...`, 1,437 rows; the 139
    rows dated on or after 2026-10-01 were dropped in memory and never written.
  - `https://api.llama.fi/protocol/<slug>` for 305 protocols or parents, 05:15-05:27Z, at most 2 requests a second.
    Each URL, time, sha256 and kept/dropped count is in `fetch_log.json`.
  - The API has no end-date parameter. Each body was parsed in memory and cut before anything was written or
    computed: no point at or after 2026-10-01 is stored.
  - Ten parent slugs answered HTTP 400; their main child was fetched instead (Maker -> `sky-lending`, Venus ->
    `venus-core-pool`, and so on; `C3_FALLBACK`).
  - Second source: the new cut series equal VAULTHAZARD's copies (same API, fetched 2026-12-22) on every shared day:
    Jupiter perps 976 days, Drift 1,760 and HLP 669, with 0 relative difference.
- **Venues** (627 series, one row per DefiLlama parent, as `hazard.csv:8` counted "max per parent"):
  - a named list of large venues (`C3_NAMED`, public record [K]);
  - every derivatives series of `data/vault_hazard_20261222`, for perp completeness;
  - every venue on the hack list with at least $1M stolen, so that no C3 event is missed.

  Exchanges (CEX) are left to the CEX classes. Survivorship runs the safe way here: qualifying venues missing from the
  list only add venue-years.
- **Hyperliquid** is one venue: the USDC in its bridge holds all traders' collateral, HLP included. Its age runs from
  the first point of any Hyperliquid product (2023-06-09). Its HLP and parent rows are not counted again.
- **C3 entry** (`c3_entry`): the first day a venue holds at least $1B at least two years after its first TVL point.
  - **Absorbing definition (the brief's):** from entry through 2026-09-30, or the end of its history, or its failure.
  - **Strict definition (ALLOCATOR3's):** only the days at or above $1B.
- **Events:** hack rows at a venue while it was in C3. Each row is read by hand in `C3_READING`.
  - `deposits` (traders' collateral, LPs, lenders) are counted.
  - `house` (only an LP or house vault or an insurance fund) is reported apart.
  - `users` (front-end hijacks, approvals), `treasury` (Compound's 2021-09 COMP over-payment) and `covered` (Aave
    2026-03, returned in full) are listed but not counted.
- **Severity:** (amount − returnedFunds) / the hit system's TVL the day before. Compensation is not in the hack list,
  so severities are upper bounds except where a final share is cited.
- **Failure:** at least 20% of deposits lost at the event, as C4 was built (the venue line of
  `vault_hazard_20261222`). Garwood (exact Poisson) 90% intervals; the allocator draws Gamma(events + 0.5,
  venue-years).

## Results (`docs/reviews/venue_hazard_c3_20261223/classes.csv`, `venues.csv`, `events.csv`, `summary.json`)

| Family (absorbing) | Venues | Venue-years | Depositor-loss events | Failures >= 20% | Failure rate | Garwood 90% (failures) | Jeffreys mean |
|---|---|---|---|---|---|---|---|
| Perp DEXs | 4 | 8.32 | 1 | 1 (Drift 2026-04) | 12.0% | 0.62-57.0% | 18.0% |
| Bridges | 9 | 19.82 | 1 (SolvBTC, 0.4%) | 0 | 0 | 0-15.1% | 2.5% |
| **Perp DEXs + bridges (Hyperliquid's input)** | 13 | **28.14** | 2 | **1** | **3.55%** | **0.18-16.9%** | **5.33%** |
| Spot AMMs, lenders, CDPs, LSTs | 25 | 72.78 | 12 (mean 3.2%, max 18.4%) | 0 | 0 | 0-4.1% | 0.69% |
| All C3 | 38 | 100.91 | 14 | 1 | 0.99% | 0.05-4.70% | 1.49% |

- **Strict definition.** Perp DEXs have 2.03 venue-years, perp DEXs and bridges 17.94, and all C3 venues 74.59, all
  with 0 failures. Drift had fallen to $307M before it failed, so on this definition it is a C4 event.
- **The perp C3 venues.**
  - Synthetix: 5.14 venue-years from 2021-08.
  - Drift: from 2025-01-19 to its failure on 2026-04-01.
  - Hyperliquid: 1.31 venue-years from 2025-06-09.
  - Jupiter perps: 0.67 venue-years from 2026-01-29.
  - dYdX v3 held $1.12B only before it was two years old. GMX never reached $1B.
- **Bridges in C3:** WBTC, Polygon PoS, Portal (Wormhole), SolvBTC, Stargate, Axelar, and the Arbitrum, Base and
  Optimism bridges.
  - Ronin's series starts in 2024-04, after its 2022 hack.
  - **Multichain** held $1.3B before its 2023-07-07 MPC-key drain. On DefiLlama's history, which starts 2021-09-25,
    it was 1.8 years old, so not C3.
  - Aged from Anyswap's 2020-07 launch [K], it enters C3 on 2022-07-21. Perp DEXs and bridges then hold 2 failures in
    29.1 venue-years (Jeffreys 8.6%/yr). This robustness row is in `summary.json` and was not run in the allocator.
- **Depositor-loss events in C3 (spot).**
  - Curve 2023-07 (Vyper, 1.9%).
  - Venus 2025-03 and 2026-03 (donation attacks, 0.05% and 0.3%).
  - Balancer v2 2025-11 (16.5%), Balancer v1 2026-08 and 2026-09 (0.4% each), Balancer 2023-08 (0.1%).
  - Kelp 2026-04-18 (rsETH cross-chain message spoofing, $293M, 18.4%).
  - Curve LlamaLend, Fluid, Raydium, Venus 2023-12: all at or below 0.2%.

  They are frequent (16.5 per 100 venue-years) and partial. None reached 20%.
- **House-only events.** None in C3. JELLY (2025-03-26: HLP took the short, users were refunded) came before
  Hyperliquid's C3 entry. Hyperliquid's 2023-06 row on the hack list ($37k, risk-parameter abuse) also predates it.
  The one C3 perp event, Drift, hit traders' collateral.

## Hyperliquid's class for the carry leg
- **On the data, Hyperliquid is C3.** Its bridge has held at least $1B since 2025-06-09, the day it turned two.
- **Which C3 families share its failure modes.** For the carry leg the risks are:
  - the bridge and the validator signatures that release withdrawals (`bridge2`: "handled entirely by validators");
  - the validator-published oracle;
  - liquidation socialisation and ADL.

  Perp DEXs (oracle, liquidations, admin keys: Drift's failure) and bridges (validator or MPC keys: Multichain, AFX)
  share them. Spot AMMs and lenders fail by contract bugs that cost a part of the deposits.
- **The input** (`summary.json` `allocator_inputs.hyperliquid`, `scripts/allocate.py --venue-inputs review`, the new
  default):
  - hazard: 1 failure in 28.14 venue-years, 3.55% a year (Garwood 90% 0.18-16.9%), Jeffreys mean 5.33%;
  - severity: the final shares of every DEX venue failure since 2021, [0, 0, 0.95, 1.0] (mean 49%). C3 has one
    failure, Drift's 95%, which is one of them.
- **Sensitivity rows:**
  - `c4`: ALLOCATOR3's C4 input, 4 / 86.1.
  - `c3all`: all C3 families pooled, 1 / 100.9, Jeffreys 1.49%.

  The hazard low/high runs use the new Garwood bounds.
- **Verdict.** The C3 rate is not much lower. The perp-and-bridge part of C3 is small and holds one failure, so its
  posterior mean (5.3%) matches C4's (5.2%). The rate falls only if one assumes Hyperliquid fails like Uniswap or Aave.

## Allocator rerun (`scripts/allocate.py run`, `run --lep`, `run --barbell`, `run --barbell --lep`)

| Stake | Weights | Over ladder | 1-in-20 loss | 1-in-100 loss | P(beat ladder) | With LEP: over ladder, 1-in-100 | Barbell sleeve, gain (LEP) |
|---|---|---|---|---|---|---|---|
| 2k | CARRY_KHL 41% @2x | +39 | 2.3% | 15.5% | 79% | +34, 15.8% | 3.3%, −2 (5.0%, −2) |
| 10k | 42% @2x | +218 | 2.2% | 15.7% | 81% | +191, 15.9% | 3.8%, +9 (5.5%, +10) |
| 25k | 42% @2x | +543 | 2.2% | 15.7% | 81% | +551, 15.6% | 3.9%, +29 (4.6%, +35) |
| 50k | 41% @2x | +1,038 | 2.2% | 15.6% | 80% | +1,037, 15.6% | 3.8%, +63 (4.2%, +70) |

- **Case b** (all owner checks pass, gated): it picks 3x. At 10k: 39%, +322, 1-in-20 4.4%, 1-in-100 13.4%.
- **10k sensitivity** (`research/allocator/2026-12-23.md`):

  | Case | Weights | Over ladder | 1-in-20 loss | 1-in-100 loss | P(beat ladder) |
  |---|---|---|---|---|---|
  | Hyperliquid C4 (ALLOCATOR3) | 43% @2x | +228 | 2.0% | 16.2% | 81% |
  | Hyperliquid C3 pooled | 71% @2x | +427 | 2.9% | 17.2% | 82% |
  | Hazard low (HL 0.18%, Kraken 0) | 100% @2x | +671 | 3.5% | 10.1% | 84% |
  | Hazard high (HL 16.9%, Kraken 5.8%) | 25% @2x | +48 | 8.1% | 10.8% | 75% |

- **Decay rows (orchestrator's request).** The new row uses a 6.1-month half-life, R508's two-direction book at 2x
  (SEGMENT, PR #142, `experiments/x_segment_v1/results/posthoc.json`; that file is not in this branch's base, so it is
  cited, not read). It gives 35% @2x, +36, 1-in-20 3.3%, P(beat) 64%. The 3.9-month row is now labelled "Kraken-long
  part" and goes to cash. The default applies no decay.
- **Exactness.**
  - `run --legacy` equals BASE da534a3a8: 686 JSON leaves, 0 differences, the same markdown after its date line.
  - `run --tail evt --venue-inputs v2` equals BASE: 1,253 leaves, 0 differences. The only new keys are the three new
    sensitivity rows, plus the decay row's new label.

## Not checked
- Compensation after the hack-list rows (treasury or insurance refunds) is not applied, so the spot severities are
  upper bounds. Balancer's 2025-11 and Kelp's 2026-04 recoveries were not read.
- The named list is the public record [K]. Large venues that were never hacked and are missing from it would only
  lower the rates.
- Multichain's launch date [K] and its final share for depositors are not re-fetched.
- ADL of the winning Hyperliquid leg and validator settlement votes are not modelled, as in ALLOCATOR3.
- DefiLlama's TVL counts what its adapters see. For Hyperliquid this is the USDC in the Arbitrum bridge.
