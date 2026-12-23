# The price of waiting on redeemable assets: stETH exit queue, LRTs, sUSDe cooldown (WAITPRICE, 2026-12-23)

## Résumé pour le propriétaire
- **La question.** Quand la file de retrait de Lido s'allonge, des détenteurs pressés vendent leur stETH sous 1 ETH.
  Un acheteur patient peut l'acheter, demander le retrait à Lido, récupérer 1 ETH par stETH et couvrir le prix de
  l'ETH par une vente à découvert sur Hyperliquid. Est-ce que ça payait plus que le Livret A ?
- **Réponse : non, pas de façon fiable.** De mai 2023 à septembre 2026, le marché a payé environ 0,1 à 1 point de base
  par jour d'attente (0,44 % par an sur le prix exécutable de Curve), moins que le Livret A. Avec des frais doublés, la
  règle figée gagne 0,04 pb/jour après impôt contre 0,466 pb/jour pour le Livret A ; avec les frais réels elle fait
  0,53 pb/jour, à peine au-dessus, et presque tout le gain vient du financement de la vente à découvert, pas de la
  décote.
- **Quand ça a payé.** Pendant la grande file de juillet à décembre 2025 (attente jusqu'à 46 jours) et en avril-mai
  2026 : +0,9 et +1,8 pb par jour de capital avec frais doublés, avant impôt. Le reste du temps, les frais mangent tout.
- **Le principal risque.** L'attente réelle : si le retrait prend 5 jours de plus que prévu, le capital reste bloqué ;
  et la plateforme de couverture (Hyperliquid) peut faire défaut.
- **À surveiller.** Fin septembre 2026, rsETH et ezETH (ETH « re-stakés ») s'échangeaient environ 50 pb sous leur
  valeur de rachat, pour une attente de 7 à 15 jours. Ce n'est pas prouvé (prix agrégés bruités) : une alarme radar
  est spécifiée ci-dessous, à vérifier avec des prix exécutables. Rien à faire en argent réel.

## What was done
Lane `experiments/x_waitprice_v1` (R885-R889), PREREG frozen (sha256 0a5bcbc8…) after a queue-only power step and
before any discount statistic. Data `data/wait_price_20261223` (provenance `docs/provenance/wait_price_20261223.json`):
validatorqueue history, archive `eth_call` at the 00:00 UTC block of each day on cloudflare-eth.com (Curve stETH pools
`get_dy`, wstETH/weETH/sUSDe/rsETH/ezETH exchange rates), DefiLlama coins for sUSDe, USDe, USDC, rsETH, ezETH, HYPE,
kHYPE, USDf, docs hashed. Every point at or after 2026-10-01 was cut in memory before writing. Funding: Hyperliquid ETH
from `panel_funding_hourly.parquet` (pyarrow filter hour < 2026-10-01). Full numbers: `experiments/x_waitprice_v1/FINDINGS.md`.

## Results
Registry row R885 (NULL, 22 trials); R886-R889 are PREREG labels inside it.

| Round | Test | Result | Verdict |
|---|---|---|---|
| R885 | T1 stETH discount on predicted wait | coingecko +0.70 bp/wait-day (t 1.26); Curve post hoc +0.12 (t 1.68) | NULL |
| R886 | T2 money test (descriptive) | 2x −1.72 bp/capital-day; book after tax 0.04 vs Livret A 0.466 bp/day | NULL |
| R887 | T3 pooled term structure | +0.65 bp/wait-day (DK t 1.15), no residual t ≥ 1.96 | NULL |
| R888 | T4 sUSDe cooldown DiD | +0.6 bp (t 0.30) | NULL |
| R889 | M1213 season ends (3 events) | ezETH 2024-04-24 56 → 307 bp | description |

Main facts:
- The equilibrium d ≈ W × r_req did not hold at long waits: the Curve discount averaged 13.9 bp for 5-20-day waits
  and 5.4 bp at 20+ days (mean 38 days). Patient capital was abundant: the discount priced a day of waiting below cash.
- In T2 the discount capture was 1.07 bp/capital-day and the funding received by the short 3.60: the trade is mostly
  the hedged carry already measured by R601/R884.
- Data lesson: coingecko daily stETH/ETH ratios have sd 190 bp (stamp mismatch) against 6.4 bp for the executable Curve
  quote. Any bp-level discount must come from an executable quote at one block (M1219).

## Radar alarm spec (spec only, M1218)
- Inputs each hour: executable buy quote q for 1 unit of the underlying (Curve `get_dy` for stETH; Balancer/Curve/
  Uniswap quoter for rsETH, ezETH, weETH, sUSDe, USDf), the protocol rate, the predicted wait W (validatorqueue
  `exit_wait` → max(exit_wait, 2) + 1 for Lido; stated waits for the others: Renzo 7 d with buffer, 10-15 d without,
  EigenLayer 14 d minimum), trailing 7-day Hyperliquid ETH funding f, gas.
- Fire when `lab.waitprice.entry_signal(d, W, 0.679, cost, f, 0.593, 1.5)` holds, with d = 1e4 (q × rate − 1) and cost
  = 12 bp + gas over a 10,000 USD ticket, on 3 consecutive hourly checks; also post d/W and W.
- Never fire on an aggregator price ratio. Log every alarm to a forward ledger; the first read is the M1220 test.

## Limits
Realised Lido waits are modelled, not observed; perp-spot basis and depth beyond 1 ETH are not measured; LRT and sUSDe
discounts use coingecko ratios; kHYPE, mSOL and jitoSOL were not computed (no historical rate source).

## Owner sentence
Being the patient counterparty on stETH did not pay more than the Livret A after tax at realistic costs from 2023-05 to
2026-09; it came close only during the long queue of July-December 2025, and the main risk is a longer wait than
predicted while the hedge venue can fail.
