# Reader report: the field of perpetual-futures carry and funding (2026-12-02)

Scope: the "field" section of the carry method dossier. Three papers read from legal copies, the lab's own notes checked against them, and the precise variants of carry the field computes. Page numbers: "p." is the printed page of the paper where I could confirm it. "PDF p." is the PDF page index for BIS WP 1087, whose printed folios I did not map.

## 0. Sources and what was read

| Id | Paper | Legal copy read | Read scope |
|---|---|---|---|
| HMRW | He, Manela, Ross, von Wachter, "Fundamentals of Perpetual Futures", arXiv:2212.06888 | https://arxiv.org/pdf/2212.06888 (PDF fetched 2026-12-02; the version number was not printed on the file I read) | Full text: Sec. 2-6, Tables 1-12, Appendix B, Table B.1. Appendix proofs (E) and robustness (D) skimmed, not verified. |
| AHJ | Ackerer, Hugonnier, Jermann, "Perpetual Futures Pricing", arXiv:2310.11771v2 (Sep 2024) | https://arxiv.org/pdf/2310.11771 | Full text of Sec. 1-3, 6, 9. Sec. 4, 5, 7, 8 (inverse, quanto, everlasting options) skimmed. Proofs not read. The journal version (Math. Finance, doi:10.1111/mafi.70018) was not read. |
| SST | Schmeling, Schrimpf, Todorov, "Crypto carry", BIS WP 1087 (version dated 24 March 2023) | https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf (the BIS abstract page is https://www.bis.org/publ/work1087.htm) | Full text, 54 PDF pages, main sections. Internet appendix not read. The Management Science version (doi:10.1287/mnsc.2024.05069, cited in PERP_CARRY_ACCOUNTING.md) was not read, and its numbers may differ. |

Note on the earlier blocker: the BIS page at `work1087.pdf` returns a JavaScript challenge. The PDF link on the abstract page is the `/publications/working-paper-1087-crypto-carry.pdf` path, and that one downloaded (574 KB, 54 pages). The reading-round note at research/intake/reading_round_20261120.md:33 ("the PDF did not extract") is out of date.

## 1. The lab's notes, checked against the papers

Where the lab notes disagree with a primary page, I list the lab citation and the correction.

1. **deriv.md:59-62 (research/intake/library_20261119/deriv.md) attributes the trading-cost band to AHJ Prop. 3.** The band with round-trip cost C, f in [lambda_L S - C, lambda_U S + C], is HMRW Prop. 3 (HMRW p.20, eq. 10). AHJ's Prop. 3 (p.19) gives only the frictionless price f = (kappa - iota)/(kappa + r_b - r_a) x. The library digest (research/intake/library_digest_20261119.md:59-63) repeats the same attribution.
2. **deriv.md:43 gives "Prop 2: |F_t - kappa/(kappa-(r-r')) S_t| <= C".** That bound is HMRW's earlier draft, eq. (13), and the paper says it has been superseded (HMRW p.21-22). The current statement is Prop. 3 with lambda_L, lambda_U from the level set of Phi (p.20). Use eq. (10)-(12).
3. **reading_round_20261120.md:33-35 says AHJ "p. 12" for the claim that the deviation grows with the interest spread and shrinks with kappa.** The claim is on AHJ p.10 (Prop. 1: f increasing in r_a, decreasing in r_b and iota, converging to spot as kappa grows) and p.19 (Prop. 3). p.12 is Corollary 1 and the mark-value remark.
4. **reading_round_20261120.md:30-31 says Christin et al. report that Binance cut max leverage 125x to 50x in July 2021.** BIS p.10 (PDF) says Binance "reduced maximum leverage ... to x20 (from > x100 before) in July 2021". The two sources disagree on the new cap. I did not read Christin et al., so I cannot say which is right. Flag as unresolved.
5. **deriv.md:4-7 gives HMRW "kappa=1095 maps an 8h rate to annual units".** The HMRW text I read uses kappa = 1 for Binance (eq. 7, p.19, "Currently on Binance, kappa = 1, gamma = 0.05%, iota = 0.01%"). I did not find 1095 in the sections read. Units of the funding period are not stated near eq. (7). Treat the 1095 convention as the lab's own, not HMRW's.
6. **reading_round_20261120.md:55-57: BIS "carry above 10%/yr, up to 60%/yr" is correct but refers to dated futures, not perpetuals.** BIS p.3 and p.4 (PDF) give the averages and the top value. Its carry is the 1-month and 3-month futures basis on OKEx, CME and others, not a perpetual funding rate.
7. **PERP_CARRY_ACCOUNTING.md:7 calls Ackerer-Hugonnier-Jermann "2025/2026" peer-reviewed.** I did not verify the journal version. The arXiv v2 I read is dated 4 Sep 2024.
8. **reading_round_20261120.md:33 "BIS WP 1087 PDF did not extract".** Superseded by section 0 above.

## 2. HMRW: Fundamentals of Perpetual Futures

### 2.1 Exact definitions (equation and page)

- **Premium index.** p_s = (F_s - S_s)/F_s (Def. 1, p.13).
- **Funding payment.** Long pays short Phi(p_s) F_s per unit, ds, at each s (Def. 1, p.13). Phi is a function of the premium index. The paper does not write the 8h time unit into this equation. It is stated in the Binance data description (p.23-24), where funding is paid at 0:00, 8:00, 16:00 GMT.
- **Binance funding function (eq. 7, p.19).**
  Phi(p) = kappa * p + clamp(iota - kappa * p, -gamma, gamma)
  with kappa = 1, gamma = 0.05% and iota = 0.01% per 8h. Quoted from p.19: "Currently on Binance, kappa = 1, gamma = 0.05%, and iota = 0.01%."
- **Binance premium and averaging (Appendix B, p.62-63).**
  - Premium P = [max(0, IBP - Price Index) - max(0, Price Index - IAP)] / Price Index, from impact bid and ask prices over an impact margin notional, every 5 seconds.
  - Average over the funding window with linearly increasing weights, T = 12 x 6 x 8 = 5760 samples.
  - fr = Pbar + clamp(iota - Pbar, -0.05%, 0.05%).
  - Quote p.63: "when the premium index is close to the clamp region, the funding rate is fixed at the interest component."
- **Normalized deviation rho (eq. 16-17, p.27-28).**
  F = kappa / (kappa + sgn(iota - r) gamma - (r + rho)) S, so rho = kappa (F - S)/F + sgn(iota - r) gamma - r. Footnote 10 gives the alternative definition. The paper's p.28 note: rho = Phi - r.
- **Round-trip cost threshold (eq. 18-19, p.29).** rho_threshold = (kappa + sgn(iota - r) gamma - r) c, approximately kappa c. Table 3 (p.25) gives the tiers: no fee 0%, low 53.2% per year, medium 114.3%, high 179.4% (rho_l, rho_u).
- **Fundamental price (eq. 8-9, p.19).** For r not equal to iota, F = kappa / (kappa + sgn(iota - r) gamma - r) S. Inside the clamp (r = iota), F lies in an interval.
- **Cost-band (Prop. 3, eq. 10, p.20).** F_t in [lambda_L S_t - C, lambda_U S_t + C], with Phi^{-1}(r) = [x_-, x_+], lambda_L = (1 - x_-)^{-1}, lambda_U = (1 - x_+)^{-1}.
- **Return decomposition (Table 8, p.39).** Return = price convergence + funding payments.
- **Liquidity measure (eq. 22-23, p.40-42).**
  - Effective spread from signed trades: s_b = 2 Cov(Delta log p, Delta q) / Var(Delta q), with q = +1 for taker buy and -1 for taker sell. Daily OLS, floored at one tick.
  - Round-trip cost c_t = 2 (c_S + s_t^S / 2) + 2 (c_F + s_t^F / 2).
- **Annualization of threshold strategies (p.42-43).** SR = (mu / sigma) sqrt(N_a), where N_a is the average number of active hours per year. Lucca and Moench (2015) convention.

### 2.2 The rule and the bounds it derives

- With no costs, arbitrage-free means F_t = (1 - Phi^{-1}(r))^{-1} S_t (Prop. 1, eq. 1, p.15). Its proof is in Appendix E.
- Random-maturity arbitrage (Def. 3, p.14): a zero-cost strategy with a guaranteed nonnegative payoff at a bounded but uncertain stopping time. Perpetuals have no fixed convergence date, so the no-arbitrage argument needs this generalization (p.13-14).
- The trade (p.33, Table 1 p.16): short the perp and long the spot when rho > 0; reverse when rho < 0. Close when rho returns to zero. Zero-cost version is Sec. 4.3. Trade with costs: open at the threshold from Table 3, close at zero (p.42).
- Key insight (p.17): "a positive and even modestly large spread can still leave the arbitrageur with a positive payoff because funding payments also increase with the spread." Solvency is assumed (p.14: "conditional on exchange solvency").

### 2.3 Main numbers

All figures from Table 6 (zero costs, excess returns, p.35), Table 7 (p.38), Table 9 (p.44) and Table 4 (p.30). Sample: Binance, hourly, 2020-01-08 to 2024-03-11 (Table 2, p.24).

- **Sharpe ratio, zero costs, all sample (Table 6, p.35).** BTC 11.65, ETH 12.77, BNB 17.66, DOGE 14.90, ADA 19.76. Annual return BTC 52.55%, volatility 4.51%, max drawdown -3.82%.
- **Sharpe by year, BTC (Table 6, p.35).** 2020 7.18; 2021 12.36; 2022 37.85; 2023 15.37; 2024 (to March) 11.84. 2024 return falls to 21.44%.
- **Fees and spreads, BTC (Table 9, p.44).**
  - No fee, fee only: SR 11.65; with spread: 10.46.
  - Low tier: 4.30 and 4.05.
  - Medium tier: 3.38 and 3.31.
  - High tier (individual trader): 3.35 and 3.27.
  - Alpha t-stat at high tier, fee only: 5.83. At high tier with spread: 5.85 (Table 9 BTC row).
- **Altcoins at high tier, net of fee and spread (Table 9, p.44).** BNB SR 6.63; DOGE 3.45; ADA 3.80 (ETH 4.45). Text p.43: "range from 3.27 for BTC to 6.63 for BNB", alphas t >= 3.14.
- **Table 4 (p.30).** Mean rho is 0.38 to 0.52 (annualized, i.e. 38-52 percentage points). Mean absolute deviation 52% to 90%. Panel B: after 2022 the mean |rho| is 0.09-0.17, against 0.69-0.99 before. Text p.30: "after 2022, the average deviation reduces by almost 80%".
- **Carry benchmark (Table 7, p.38).** The Christin-style carry rule (long spot, short perp, hold) gives BTC SR 2.24, return 10.18%. Its BNB SR is -0.66. This is HMRW's implementation, not Christin's. The lab's "Christin Sharpe 7-10" in deriv.md:12-13 is not reproduced here.
- **Long-only variant (Table 7, p.38).** BTC SR 8.20. Short-only restrictions are not needed for the sign result (p.37).
- **Return decomposition (Table 8, p.39).** BTC all sample: price 37.61% of 52.55%, funding 14.94%. Funding share fell in 2022-23 (BTC 2022 funding 4.09 of 60.02) and rose in 2024 (18.15 of 21.44).

### 2.4 Costs, capacity and decay

- **Fees.** Table 3 (p.25): one-way maker fees. Spot 0 / 2.25 / 4.5 / 6.75 bp and futures 0 / 0.18 / 0.72 / 1.44 bp for the four tiers. Authors use maker fees "because institutions typically trade maker orders" (p.25).
- **Spreads.** Median daily effective spread, perp, full sample: BTC 0.11 bp, ETH 0.18, BNB 0.44, DOGE 1.35, ADA 2.12 (p.43). Spreads fell 48-73% after 2022 (p.43). In the COVID crash the BTC perp spread reached 5.95 bp, more than 10x its median (p.43).
- **Indirect costs, Kaiko sample (p.25-26).** Average perp spread below 0.05 bp; price impact of a 0.5m trade below 0.3 bp. Authors call this "substantially smaller than our direct trading fees."
- **Price impact of taker flow (Table 12, p.51).** Per 1pp of taker imbalance: premium moves 0.031 bp in the low tercile of |P|, 0.094 bp in the high tercile. High minus low 0.062 bp (p.51-52). This is the capacity-relevant state dependence: absorbed flow changes the premium little until deviations are large.
- **Capacity.** HMRW does not compute capacity in dollars. The authors' own argument: arbitrageurs absorb demand while balance sheets allow (p.48-49). The portfolio-margin event (Binance, 20 April 2022) compresses |rho-bar| by 3.3-7.8 pp, HAC t between -1.71 and -4.09 (Table 11, p.50). The paper reads this as a rise in capacity.
- **Decay.** |rho| mean falls after 2022 (Table 4 Panel B, p.30). Time trend coefficient -0.22 per year on |rho| (Table 10, p.47). Text: "the market becomes increasingly efficient" (p.33).
- **Liquidation and drawdown (p.45).** Max drawdown does not exceed 3.90% for BTC, 2.67% ETH, 2.26% BNB (fee tiers); DOGE 13.90%, ADA 5.69%. Authors: "liquidation risk can be more relevant for less liquid assets" (p.45). No liquidation model is estimated. Section 4.4 says interim losses are "relatively modest" for the liquid coins.
- **Exchange solvency.** Excluded by assumption (p.14). The FTX episode is discussed in Fig. 2 (p.10-11) only.

### 2.5 What drives carry

- **Clamp.** The clamp width gamma and the interest iota set a no-adjustment region. Table B.1 (p.64): clamp binds in 36-45% of hours, and 42-50% of settlements are paid exactly at iota. Realized funding std is 28-56% per year (Phi), against 83-258% for a linear rule (kappa * P), for BTC, ETH, BNB, DOGE, ADA (Table B.1).
- **Outer cap.** Appendix B (p.65): "For contracts with maximum leverage of 25x or below, they are fixed at +/-3%." This is a separate tail-risk cap, not part of the clamp.
- **Leverage demand and extrapolation.** Table 10 (p.47): rho rises with trailing 120-day spot returns (coef 0.10 to 0.17). The authors call this consistent with "extrapolative demand" (p.48).
- **Arbitrage capital.** Portfolio margining (Table 11, p.50) compresses deviations. Taker flow has a larger price impact when deviations are large (Table 12, p.51).
- **Volatility.** Trailing vol has the opposite sign from the VaR prediction (Table 10, p.47): "the regressions provide no evidence that a time-varying, risk-based tightening of arbitrage constraints is the primary driver."
- **Cross-venue.** Funding is correlated across Binance and Bybit at 0.74. Bybit's effective spread is 2-10 times Binance's (p.11). Exchanges are segmented, with no cross-margining, so each leg needs its own margin (p.11).
- **Hyperliquid.** HMRW footnote 2 / p.9: "The contract specification on Hyperliquid mirrors that of Binance, including the clamp feature." This is the authors' claim. I did not verify it against Hyperliquid's docs.

## 3. AHJ: Perpetual Futures Pricing

### 3.1 Exact definitions

- **Funding per period (eq. 4-6, p.7-8).** Premium part kappa_t (f_t - x_t) and interest part iota_t x_t, paid by the long at t+1. The long's a-denominated cash flow is (f_{t+1} - f_t) - kappa_t (f_t - x_t) - iota_t x_t (eq. 6, p.8).
  - Quote p.7: funding "generally consists in two predictable components: A premium part and an interest part."
- **No-arbitrage condition (p.8).** E^{Q^a}[(f_{t+1} - f_t) - kappa_t (f_t - x_t) - iota_t x_t] = 0.
- **Continuous time (eq. 15-16, p.18).** e^{-int kappa} f_t + int e^{-int kappa} (iota_s - kappa_s) x_s ds is a local martingale. No-bubble condition (16).
- **Mark-value funding (remark, p.12-13).** Funding = predictable rate times a mark approximately equal to spot. Equivalent to the base model with adjusted rates (iota, kappa) = (1 + r_a)/(1 + r_b) times (iota-hat, kappa-hat).

### 3.2 Rules and bounds

- **Theorem 1 (p.9, eq. 10).** Under integrability (eq. 9), f_t = E_t^{Q^a}[sum_sigma prod(1 + kappa)^{-1} (kappa_sigma - iota_sigma) x_sigma]. If -1 < iota < kappa, this is E[x_{theta}] at a random time theta with a known law.
- **Constant kappa, iota = 0 (p.9).** f_t = E[x_{t + theta}], theta geometric with mean 1/kappa.
- **Proposition 1 (p.10, eq. 12).** With constant rates and iota < kappa, and condition (11) (1/(1+kappa)) (1+r_a)/(1+r_b) < 1:
  f_t = (kappa - iota)/(kappa + r_b - r_a) x_t.
  f is increasing in r_a, decreasing in r_b and iota, and converges to spot as kappa goes to infinity.
- **Corollary 1 (p.12).** If iota_t = (r^a_t - r^b_t)/(1 + r^b_t) < kappa_t, then f_t = x_t at all times. The long's cash flow is replicated by borrowing and investing.
- **Continuous-time Prop. 3 (p.19).** Same formula with continuous rates. Corollary 3 (p.19): if iota_t = r^a_t - r^b_t < kappa_t, the futures price equals spot at all times and can be replicated.
- **Interpretation.** The interest term iota must equal the rate differential for the perp to track spot without a premium. With no interest term, the perp's basis is (kappa - 0)/(kappa + r_b - r_a) - 1, which is a fraction of order (r_a - r_b)/kappa. (Derived from Prop. 3; not stated as such in the paper.)

### 3.3 Numbers

AHJ has no empirical section. Its only numbers are the mathematics. Figure 1 (p.3) gives the perp share of volume: "75% of the 27B USD daily average volume and 94% of the 8B USD daily average open interests" for BTC futures in H1 2023 (p.4). That is a market-share claim.

### 3.4 Costs, capacity, decay, drivers

- **Costs.** Not modelled.
- **Capacity.** Not modelled.
- **Drivers.** The model is about the funding formula, not demand. The authors list state-dependent kappa and iota set by the exchange in response to demand as future work (p.29, Conclusion).
- **Mark-value versus notional (p.12-13).** Exchanges that charge on a mark value get adjusted rates. The paper says "all our other results also apply to this alternative specification."

## 4. SST: Crypto carry (BIS WP 1087)

Sample and data: 2019-2022 (PDF p.10). Exchanges: Binance, OKEx, FTX, Huobi, BitMEX, Deribit, CME (PDF p.10). Dated futures at 1 and 3 months, not perpetuals. "Crypto carry" is f - s for the futures contract (PDF p.9).

### 4.1 Definitions

- **Carry identity (eq. 1, PDF p.13).** f_{t,T} - s_t = r_{t,T} - r*_{t,T} + delta_{t,T} + eps_t^i, with f and s in logs, r the USD rate, r* the crypto rate, delta the systematic convenience yield, eps the exchange-specific pricing error (PDF p.12-13).
- **Cash-and-carry return (PDF p.22).** Short the futures and long spot when carry is positive (reverse when negative), hold to expiry T. Futures payoff at t is positive and zero at T because f_{t,T} = S_T. The authors split futures and spot legs because the combined Sharpe is infinite at expiry (PDF p.22).

### 4.2 Numbers

- **Average carry (PDF p.4).** "averaging about 10% p.a. across exchanges from April 2019 to January 2022." Peaks: "up to 60% p.a." (PDF p.3).
- **Explained variation (PDF p.13).** Exchange fixed effects R2 is 1%. Time fixed effects R2 is 88%. ETH: 0.2% against 93%.
- **Interest rates (PDF p.5).** Rate differentials "capture 2% of carry's total variation".
- **Predictability (PDF p.6, Table 3-4).** A one-dollar rise in absolute carry predicts a five-dollar fall in spot and a six-dollar fall in the futures price, for 1-month BTC futures. Authors: "a high carry predicts future crypto price crashes."
- **Cash-and-carry on CME (PDF p.8, Table 5 PDF p.23).** Sharpe "about 0.59 p.a." for CME 1-month BTC, "before transaction costs", with financing at LIBOR. PDF p.23: annualized Sharpe "about 0.6 (before transaction costs and financing spreads)". A buy-and-hold spot position has about half this Sharpe with higher mean return (PDF p.23).
- **Liquidation (PDF p.23).** At a leverage of 10, the futures leg "would have been liquidated in more than half of the months in our sample".
- **Liquidation predictor (PDF p.24, Table 6).** "a rise in carry by 10% predicts 44% increase in total sell liquidations (relative to total open interest) over the next month." Buy liquidations are not predicted.
- **Margin (PDF p.22, footnote 21).** FTX "specified a maximum loss of USD 30,000 on a futures position. This means that a 1 million USD short futures position would be liquidated after a 3% rise in BTC."

### 4.3 Costs, capacity, decay, drivers

- **Costs.** Not netted in the headline. Authors: "before transaction costs and financing spreads" (PDF p.23). Binance borrow rates are discussed on PDF p.14; the authors say they are too low to explain carry.
- **Capacity.** Not measured directly. Cross-margining absence limits arbitrage capital (PDF p.22): "the absence of cross-margining, as well as other margin frictions could lead to forced liquidations before maturity."
- **Decay.** The sample ends in January 2022. Authors do not measure decay after that. Figure 2 shows spikes in 2019-early 2021 (PDF p.11).
- **Drivers.** Leveraged trend-following demand and limited arbitrage capital, with margin spikes in drawdowns (abstract, PDF p.1). Carry is correlated with social-media metrics such as Reddit followers (PDF p.7).
- **Leverage cut.** Binance reduced max leverage to x20 in July 2021 (PDF p.10). Its effect on carry is discussed by the authors only as a feature of the sample.

## 5. Precise variants the field computes

Each variant lists the paper and page that uses it. "Not in these three" means I did not find it in the three papers.

1. **Realized funding, clamped (Binance rule).** Phi(p) = kappa p + clamp(iota - kappa p, -gamma, gamma), with the time-weighted average premium (HMRW eq. 7, p.19; App. B p.62-63).
   - Used for: realized funding, Table B.1 (p.64).
2. **Premium from impact prices.** P = [max(0, IBP - index) - max(0, index - IAP)]/index on an impact margin notional, every 5 s (HMRW App. B, p.62). Used to compute the premium, not the funding.
3. **Normalized deviation rho (clamp-adjusted).** rho = kappa(F-S)/F + sgn(iota - r) gamma - r (HMRW eq. 17, p.28). Convergence target at rho = 0 (p.36, Fig. 6).
4. **No-clamp deviation.** Benchmark F = kappa/(kappa - r) S (AHJ Prop. 3, p.19; HMRW eq. 15, p.22). Its target is rho = +54.75 pp when r < iota (HMRW p.35). Data prefers the clamp-adjusted target (HMRW p.36-37).
5. **Interest-term fair price.** F = (kappa - iota)/(kappa + r_b - r_a) x (AHJ Prop. 3, p.19). Equal to spot when iota equals the rate differential (Cor. 3, p.19).
6. **Mark-value funding.** Rate times a mark value; rates rescaled by (1 + r_a)/(1 + r_b) (AHJ p.12-13).
7. **Trading-cost band.** lambda_L S - C <= F <= lambda_U S + C (HMRW Prop. 3, eq. 10, p.20). Threshold rho ~ kappa c (eq. 19, p.29).
8. **Cost-threshold strategy.** Open when |rho| exceeds the fee threshold from Table 3, close at zero (HMRW Table 9, p.44).
9. **Price-vs-funding return split.** Return = convergence + funding (HMRW Table 8, p.39). A reader should compare both; the paper says price convergence dominates.
10. **Carry rule (Christin-style).** Long spot, short perp, hold (HMRW Table 7 "Carry" column, p.38, BTC SR 2.24). Used as the naive benchmark.
11. **Long-only convergence.** Same signal, no short spot (HMRW p.36-37, Table 7 "Long-only", BTC SR 8.20).
12. **Effective spread from trade signs.** s = 2 Cov(Delta log p, Delta q)/Var(Delta q) (HMRW eq. 22, p.40). Compared with Kaiko quoted spreads (HMRW p.41).
13. **Round-trip cost with half spreads.** c = 2(c_S + s^S/2) + 2(c_F + s^F/2) (HMRW eq. 23, p.42).
14. **Lucca-Moench annualization for threshold strategies.** SR = (mu/sigma) sqrt(N_a), N_a = active hours per year (HMRW p.42-43).
15. **Dated-futures carry, term structure.** f_{t,T} - s_t = r - r* + delta + eps, 1-month and 3-month separately (SST eq. 1, PDF p.13; Table 1 PDF p.11).
16. **Cross-exchange carry panel.** Carry on each exchange against a common time factor, R2 by fixed effect (SST Table 3, PDF p.13; Table A.1 PDF p.44).
17. **Futures leg vs spot leg.** Separate Sharpe for each leg, to avoid an infinite Sharpe at expiry (SST PDF p.19).
18. **Liquidation-per-open-interest.** Sell and buy liquidations divided by open interest, regressed on carry (SST Table 6, PDF p.24).
19. **Realized vs linear rule.** Phi(P) against kappa P, same hours (HMRW Table B.1, p.64).
20. **Maker vs taker fees.** HMRW uses one-way maker fees (Table 3, p.25). SST does not model fees in the headline (PDF p.23).
21. **Funding interval.** HMRW Binance 8h, settlement at 0:00, 8:00, 16:00 GMT (p.23-24). AHJ uses a per-period kappa with no fixed interval (p.7). SST uses calendar-day expiry (dated futures).
22. **Perp-perp cross-venue spread.** Not in these three papers. HMRW treats each venue separately and notes that cross-venue arbitrage is limited by segmented margin (p.11). Its arbitrage is perp-spot on one venue.
23. **Perp-spot on a single venue vs cross-sectional ranking across coins.** HMRW runs each coin separately and reports correlation of rho across coins (Table 5, p.31-32). It does not rank coins on carry. Not in these three papers as a ranked strategy.
24. **Realized vs predicted funding (predictive rate).** Not in these three papers. The predicted-rate question appears in PERP_CARRY_ACCOUNTING.md and is not a field variant here.

## 6. What the three papers do not establish

- No paper I read measures a half-life of funding or of cross-venue funding spreads on Kraken or any non-Binance perp. HMRW's decay evidence is Binance 2020-2024 deviations (Table 4, Table 10).
- No paper I read gives net Sharpe or drawdown of a perp-perp cross-venue book after fees in stress.
- No paper I read tests whether listings, unlocks or open-interest build-ups predict funding extremes. HMRW's Table 10 uses trailing returns only.
- BIS shows liquidations of the futures leg, but not the loss given a venue failure.
- HMRW's Sharpe ratios are excess returns in a hypothetical frictionless-to-fee world. Its own threshold annualization (p.42-43) inflates the Sharpe of an active-only strategy relative to a daily-rebalanced book. Compare with Table 9 fee-only and spread figures only.
- SST's Sharpe (0.59 before costs) is for dated CME futures on LIBOR, not perpetuals. It is a different instrument from the lab's funding-carry book.

## 7. Recommended use in the dossier

- Use HMRW eq. 7 and Appendix B for the funding formula. Use eq. 17 for the deviation. Keep the clamp, the outer cap and the impact-price premium as separate inputs.
- Use HMRW eq. 10 and Table 3 for the cost band, with the notice that Table 3 is maker fees.
- Use AHJ Prop. 3 and Cor. 3 for the interest-term check: test whether the observed cross-venue basis is explained by the rate differential and kappa, as the lab's deriv.md:63 proposes.
- Cite SST only for the convenience-yield and liquidation-risk arguments. Do not use its Sharpe for the perp book.
- Open question for the lab, not settled by these papers: the BIS liquidation result (PDF p.24) suggests that a short-funding book is exposed to margin spikes when carry rises. Test this on the lab's own Kraken and Hyperliquid liquidation records before sizing.

## 8. Limits of this report

- I read AHJ's proofs and HMRW's appendix proofs only as statements.
- I did not read Christin et al., the Management Science version of SST, or the Kim-Park, Angeris et al., Zhivkov, Pindza, Inan and Erez-Smirnov papers listed in the lab's notes. Their values are the lab's, not mine.
- The BIS page numbers are PDF pages, not printed folios.
- The HMRW version number was not confirmed from the file.
