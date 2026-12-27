# Scout: net funding and carry after 2024 (2026-12-27)

Question: after 2024, who still finds a **net** cross-venue or cash-and-carry edge on crypto perpetual funding, and at what size after costs? Cash hurdle: **1.21 bp/day** of capital.

## Lab already holds

`seen_rounds.py --pages funding carry` and `--pages cross venue funding` hit CARTE, LESSONS, `docs/methods/carry.md`, `reader_carry_field.md`, `reader_funding_formulas.md`. Dossier §2–3 already hold He–Manela–Ross–von Wachter (arXiv 2212.06888), Ackerer–Hugonnier–Jermann (arXiv 2310.11771) and Schmeling–Schrimpf–Todorov (BIS WP 1087). Those three are not re-proposed.

Already in the lab: Borri et al. (LESSONS L005); Inan and Zhivkov (`research/intake/source_catalog_20261020.csv`); Lau and Ichikawa–Nakagawa (`docs/archive/crypto-strategy-evidence-2026-11-06.md`); Krestenko abstract (`research/intake/websearch_wave_20261112.md`); Kim–Park arXiv 2506.08573 (`research/intake/library_20261119/deriv.md`).

## Answer

No 2024–2026 paper I could open reports a **French-retail, after-cost, after-publication** net of several bp a day on liquid coins. Positive nets use 2024 as the rich year, quote notional or leveraged return, or sit on a short window, a synthetic DEX, or a snapshot.

## Candidates (abstract and results table read unless noted)

**Nicola Borri, Yukun Liu, Aleh Tsyvinski, Xi Wu**, “Cryptocurrency as an Investable Asset Class: Coming of Age”, 2026. https://arxiv.org/abs/2510.14435. Rule: short Binance BTC perp, long spot. Sharpe; funding mean ≈8%, vol 0.8%, 2020-08..2025-05. After costs: **not stated**. After publication: Sharpe 6.45 full, **4.06 from 2024, negative in 2025**. Type: perp-spot. French ~2,000 €: Binance perps closed for France 2026-07-01; 2025 Sharpe already negative.

**Tony Lau**, “The Funding Carry and a Cross-Venue Spread on Perpetual Futures”, 2026. Zenodo 10.5281/zenodo.20938723 (`PERP_PAPER_SUBMISSION.pdf`); SSRN 6993978 timed out. Rule: short HL perp, long Binance (or Bybit) perp, static. Table 1 net spread APR: BTC **7.13%**, ETH 7.07%. RoC at 2×/3×/5×: **7.10 / 10.65 / 17.35%**. Static cost: ~7.04–7.09% at 5–40 bp. Dynamic 52 flips/year: **negative beyond 20 bp**. HL−Binance by year: 14.7% (2024), 4.6% (2025), **2.0% (2026 YTD, t 4.7)**. HL carry premium over T-bill: 17.9 / 3.6 / **−0.8%** (2026, ns). Type: perp-perp plus perp-spot. French account: Binance closed; 2% a year on notional is ~0.55 bp/day of one leg, and both legs need capital, so it sits near or under 1.21 bp/day without leverage.

**Yoshihiko Ichikawa, Kei Nakagawa**, SIG-FIN-037, 2026. https://www.jstage.jst.go.jp/article/jsaisigtwo/2026/FIN-037/2026_168/_pdf. Rule: dollar-neutral long low-FR / short high-FR, 28 HL names, Feb 2024–Aug 2026. Table 1 **before costs**: pure FR MV **−2.9%/yr** = funding **+11.7%** + relative price **−14.6%**. Table 5: taker 4.5 bp + half-spread, SR **−0.07**; idealized maker SR **+0.46**. Type: single-venue perp cross-section. French account: HL not named excluded, but taker net is not positive on the long sample.

**Emre Inan**, IRFA 119 (2026) 105464. DOI 10.1016/j.irfa.2026.105464. Rule: DAR forecast of next 8h BTC funding; short the richer venue. OOS 2024-11-10..2025-03-17, $100M, 5×. Table 3 **with fees**: DAR **6.258%/yr**, Sharpe 0.659, 8 trades. No-fee DAR 10.122%. Mean OOS spread **0.103 bp**. No slippage. Type: perp-perp. French account: four-month 5× backtest, Binance closed.

**Petar Zhivkov**, Mathematics 14(2):346, 2026. https://doi.org/10.3390/math14020346. Rule: long lowest-FR venue, short highest, $10k/side. Window **8–15 Nov 2025**. Table 9: 8 of 20 nets positive; AIA **+$1,433** in 2 days; average net **$22**; average Sharpe **−7.40**. Costs: taker 5 bp + slippage 10/50 bp. Type: perp-perp, 26 venues. French account: eight-day snapshot, mostly illiquid names.

**Anatoly Krestenko, Mikhail Butov, Rostislav Berezovskiy, Danila Bolotin**, arXiv 2605.05089, 2026. https://arxiv.org/abs/2605.05089. Rule: long spot, short perp. Table X, validation year, 20–30 bp: HL-funding BTC APY **20.77%**, Binance-funding BTC **9.70%**. Live 2025-04..12: median wedge **28.9 bp**, excluding venue fees. Type: perp-spot. French account: 20% APY is the 2024–25 regime; ~29 bp live wedges eat a small round trip.

**Edson Pindza**, Digital Finance, 2026. https://doi.org/10.1007/s42521-026-00213-3. Rule: CEX–DEX funding spread, 3×. Headline **100.11%/yr**, Sharpe 38.82, on **synthetic** DEX rates, Binance 2021–2024. Not a live PnL.

**Hang Liu / humarb**, SSRN 7685202, Nov 2026. https://humarb.kimi.page/assets/downloads/executable-net-carry.pdf. Rule: net = expected funding − fees − depth-walked entry − exit, 7-day hold. Snapshot 2026-11-01: **462 of 509** routes (90.8%) **negative** at $5,000/side. Conservative side: **zero** net-positive routes in the one-hour window. Type: perp-perp. French ~2,000 €: a $2k/side tier is computed; no bp/day yield, only signs.

## Could not open the results table

- Warodom Werapun, Tanakorn Karode, Jakapan Suaboot, Tanwa Arpornthip, Esther Sangiamkul, BCRA 2025, DOI 10.1016/j.bcra.2025.100354. Abstract only: Drift XRP 7×, **115.9% over six months**, max DD 1.92%. ScienceDirect PDF 403. 115.9% is not a verified after-cost figure.
- Skyler Chan, SSRN 5292305: SSRN fetch timed out. Abstract claims 16.0%/yr, Sharpe 6.1, 3×. Unread.
- Yi Cao, Pengfei Luo, Yuhan Cheng, Yizhe Dong, SSRN 6365329 / 6795783: abstract only; no after-cost net read.
- Carol Alexander, Xi Chen, Jun Deng, Tianyi Wang, JFM 71 (2024): options–perp parity, sample to 2023-09. Not a 2024–26 funding-carry net.
- Will Gornall, Martin Rinaldi, Yizhou Xiao, SSRN 5036933: perps cut basis dislocations vs quarterlies; no after-cost carry yield in the pages read.

## Side searches

- **Predictability:** Inan. Next-period FR beats no-change; fees bind the economic gain.
- **Listing / new perp:** no academic after-cost paper found. Lab R570 already FAIL on first weeks.
- **Maker vs taker:** Ichikawa Table 5 is the only maker/taker table opened. HMRW maker fees are pre-2024 and already in the dossier.
- **Hyperliquid:** Lau (cross-venue, compressing), Ichikawa (single-venue CS, negative after price), Krestenko (HL funding richer than Binance in 2024–25, live wedges large).
- **Theory, no trade net:** Kim–Park arXiv 2506.08573.

## Why the lab is not printing more bp a day

The field’s 2025–26 numbers match the lab’s live books: 2024 was the rich year; 2026 liquid funding gaps are a few percent a year on notional, and retail costs take most of that. A paper that still shows 7–11% is quoting Lau’s **full-sample, leveraged, Binance-leg** return, not a 2026 cash yield on 2,000 €.
