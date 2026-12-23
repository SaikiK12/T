# Kraken funding history 2024-2025 rebuilt: CARRY_KHL out of time (R920, KRAKENHIST, 2026-12-23)

## Résumé pour le propriétaire
- **La question.** Le seul gain mesuré du labo (le portage Kraken + Hyperliquid, CARRY_KHL) n'avait que 9 mois
  d'historique, parce que Kraken ne publie ses taux de financement que sur un an. J'ai reconstruit ces taux pour
  2024-2025 à partir des prix horaires que Kraken publie encore (prix de marque et indice).
- **La méthode marche, mais seulement sur les contrats liquides.** Sur les jours où un contrat traite au moins
  250 000 $ par jour (médiane sur 30 jours), la reconstruction colle aux taux publiés (corrélation 0,97, erreur
  moyenne 0,13 point de base par jour). Sur les petits contrats, elle échoue. Or ce sont eux qui font l'essentiel du
  gain de CARRY_KHL en 2026.
- **Résultat : oui, la partie liquide du portage payait déjà en 2024-2025, mais peu.** Avec des coûts de 14 points
  de base par jambe : +0,62 pb par jour du capital, soit environ +2,2 % par an (statistiquement solide, t = 4,2).
  C'est environ la moitié d'un placement sans risque (bons du Trésor à 3 mois, environ 4 % par an), et en dessous du
  Livret A après impôt.
- **L'ouverture de Kraken aux clients européens (20 mai 2025) n'a rien changé.** L'écart de financement Kraken moins
  Hyperliquid est passé de 4,10 à 3,80 pb par jour, ce qui est dans le bruit (p = 0,42 contre des dates placebo).
- **Pas de déclin mesurable** de la partie liquide sur 2024-2026 (demi-vie estimée 43 mois, intervalle 11 mois à
  l'infini). Le déclin rapide vu en 2026 (6,1 mois) vient des petits contrats ou du hasard.
- **Fait nouveau :** Kraken a changé sa formule le 2 juin 2026 (le financement réagit trois fois plus vite au même
  écart de prix, plafond doublé). Toute lecture de CARRY_KHL qui traverse juin 2026 mélange deux régimes.
- **Pour vous :** rien ne change, l'argent reste en cash. La partie liquide n'atteint pas le seuil du cash ; la partie
  qui rapporte (petits contrats) n'a toujours pas d'historique hors échantillon.

**Phrase simple :** le portage Kraken + Hyperliquid payait déjà un peu en 2024-2025 sur les contrats liquides
(environ 2 % par an après coûts, moins que le cash), et il n'est ni apparu ni grandi quand Kraken s'est ouvert aux
clients européens en mai 2025.

## What was done
- Formula from Kraken's linear-perpetual specification (live pages and five Wayback captures 2023-12..2025-05,
  sha256 in `data/kraken_hist_20261223/fetch_log.jsonl`): rate = mean of the middle 30 of 60 minutely impact-mid
  premiums over the index, divided by n, per hour, no interest term; n = 24 and cap 0.25%/h until 2026-06-02, then
  n = 8 and 0.5%/h (dated by the captures and a slope break in the published rates on that day).
- Reconstruction (M1300, `lab/krakenhist.py`): rate(h+1) = clamp(ln(OHLC4 mark / OHLC4 index of hour h) / n, +-cap),
  chosen among 12 candidates on 2025-12-17..2026-04-30, validated on 2026-05..09 against the panel's published
  rates. All coins: gate FAIL (daily corr 0.36). Liquidity admission at V* = $250k (chosen on the fit window):
  validation PASS (daily corr 0.973, ME +0.13 bp/day, 14-day corr 0.987, sign of D 0.93).
- Fetch: 92 contracts' 1h mark and index candles 2024-01-01..2025-12-16 (`scripts/krakenhist_fetch.py`, every
  request ending before 2025-12-17, 1,426 requests hashed), `data/kraken_hist_20261223/`, provenance
  `docs/provenance/kraken_hist_20261223.json`.
- PREREG `experiments/x_krakenhist_v1/PREREG.md` frozen (77730b46) before any carry P&L; one read.

## Results (`experiments/x_krakenhist_v1/FINDINGS.md`)
| Test | Result |
|---|---|
| T0 method | PASS on admitted coin-days (48 coins in validation); FAIL on all coins |
| T1 2x, 2024-01-22..2025-12-16 | **+0.62 bp/day, NW t 4.18: PASS by rule**; 1x +1.09 (t 8.63), 3x +0.14 (t 0.80) |
| T1 halves 2x | 2024 +0.43 (t 1.74), 2025 +0.80 (t 5.13) |
| Same book, published 2025-12-17..2026-09-30 | 2x +0.77 (t 3.95) |
| T2 EEA launch (120 d a side) | \|D\| 4.10 -> 3.80 (p 0.42); D -2.35 -> -2.16 (p 0.21); 2x net 1.20 -> 0.79 (p 0.84) |
| T3 decay 2024-01..2026-09 | half-life 43 months (CI 10.6..inf), slope t -0.64, 10/33 months <= 0 |

## What it changes
- CARRY_KHL's liquid part has an out-of-time record: about +0.6 bp/day at 2x over two years, steady, below cash
  (1.13) and the stake bar (1.52). The money in R508/R510 is in the thin coins, which stay in-sample only.
- SEGMENT's EU-segmentation reading gets no support from the launch date on liquid coins.
- The 2026-06-02 formula change (n 24 -> 8) is a regime break inside every 2026 Kraken carry history; SEGMENT's and
  SIZING's 2026 trends should be read with it.

## Not checked
- Thin coins (no impact-mid history; the mark fails there). Kraken's per-contract caps in 2024-2025. Execution and
  access before 2025-05-20 (no EEA derivatives then). Survivorship of delisted contracts.
