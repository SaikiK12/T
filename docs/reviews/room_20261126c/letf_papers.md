# Leveraged-ETF end-of-day rebalancing: what the papers measure

Room 20261126c. Paper reader's note, written 2026-11-30 for the bitcoin/ether test design.
Scope: the owner's list (Cheng-Madhavan, Shum et al., Ivanov-Lenkey, Barbon et al., Evans, Melvin-Prins, crypto LETF search).

## 0. What was read, and what was not

| Paper | Status | Legal copy used |
|---|---|---|
| Barbon, Beckmeyer, Buraschi, Moerke (2021), WP 2021/14 "The Role of Leveraged ETFs and Option Market Imbalances on End-of-Day Price Dynamics" | **Read in full** (main text, data, Sec. 5, conclusion; appendix headers and App. A, B, D) | https://www.alexandria.unisg.ch/server/api/core/bitstreams/5a99db31-0d37-4f86-9502-8cb0f3bff4fe/content |
| Tuzun (2013), FEDS 2013-48 "Are Leveraged and Inverse ETFs the New Portfolio Insurers?" | **Read in full** | https://www.federalreserve.gov/pubs/feds/2013/201348/201348pap.pdf |
| Evans (2017/18), "Forex Trading and the WMR Fix", JBF (MPRA author copy) | **Read**: abstract, intro, data, pre/post-Fix, Table 5, trading, collusion, conclusion. Model appendix not read. | https://mpra.ub.uni-muenchen.de/81583/1/MPRA_paper_81583.pdf |
| Melvin and Prins, "Equity hedging and exchange rates at the London 4pm Fix" (ECB workshop copy, 2013) | **Read in full** (the copy is a working-paper version; the JFM 2015 version was not checked) | https://ecb.eu/events/pdf/conferences/131216/Third_FX_Workshop_MELVIN_PRINS_Equity%20hedging%20and%20exchange%20rates%20Nov%202013.pdf |
| Goel (2026), Finance Research Letters 109, 110474, "Dealer-inventory frictions in SPX options: Evidence from LETF rebalancing" (CC BY, Glasgow eprint) | **Read**: Sec. 1, 2, 4 (Table 1), 5. Robustness tables skipped. | https://eprints.gla.ac.uk/390465/1/390465.pdf |
| Cheng and Madhavan (2009/2010), JOIM | **Not read.** No legal full text reached: JOIM PDF is "Not for Distribution" behind login; the Scribd copy is an unofficial upload and was not used. Quoted only as cited by Tuzun and Barbon. | https://joim.com/wp-content/uploads/emember/downloads/p0283.pdf (login) |
| Shum, Hejazi, Haryanto, Rodier (2016), Review of Finance | **Not read.** Only a secondary summary (CXO Advisory) was seen, and it is not cited as a source for numbers here. | https://ideas.repec.org/a/oup/revfin/v20y2016i6p2379-2409..html (restricted) |
| Ivanov and Lenkey (2018), JFM 41:36-56 | **Not read.** Only the RePEc abstract line was seen. | https://ideas.repec.org/a/eee/finmar/v41y2018icp36-56.html (restricted) |
| Dai, Kou, Soner, Yang (2023), Management Science (theory, closure with frictions) | Downloaded from the NSF PAR copy, not read | https://par.nsf.gov/servlets/purl/10519312 |

Crypto search: no arXiv or SSRN paper on leveraged ETFs or ETF benchmark windows in bitcoin or crypto was found. Two arXiv papers on LETFs in general were checked and are not about end-of-day flows: arXiv:2504.20116 (compounding, volatility drag) and arXiv:2604.27287 (Bianchi and Goldberg, compounding in 2x/3x ETFs). Not a source for the test.

Weakest link of this note: two of the three list papers I most wanted (Shum et al., Ivanov-Lenkey) are unread, and the Cheng-Madhavan numbers come second-hand. The numbers below are from Barbon et al., Tuzun, Melvin-Prins, Evans and Goel, not from those three.

## 1. Rebalancing-demand equation and what offsets it

**Tuzun (sec. III, "LETF Rebalancing").** The fund holds a stock fraction delta of net assets W. The rebalancing amount is
"St+1 − St = r × δ × (δ − 1) × Wt", and "when δ ∉ [0,1], the rebalancing amount has the same sign as r, suggesting that both Inverse and Leveraged ETFs rebalance in the same direction as their target indexes and their rebalancing do not cancel each other out." (URL above)
Offset named: "If they enter into a swap agreement, their counterparty is likely to hedge its exposure and trade in either the futures or the spot market." The paper does not net creations or redemptions; its flows are a hypothetical 1% move applied to total net assets.

**Barbon et al. (sec. 2.3, Measuring LETF Rebalancing Pressure).** With leverage L and AUM A: "The difference between the required and the actual notional is the rebalancing amount, equal to St+1 − Et+1 = L × (L − 1) × At × r^bench_{t+1}." Their stock-level measure (eq. 6) sums L_i(L_i − 1) A_{i,t−1} w_{i,j,t−1} r_i^bench over all funds that hold stock j, divided by the last-half-hour average dollar volume (ADV). Offset: footnote 11 says "We assume that returns swap providers (or their counterparties) ultimately need to hold a quantity of the underlying stock proportional to the size of the swap contract. If part of the swaps are based on other instruments or on correlated assets, this would introduce noise in our proxy and bias our results toward zero." Their AUM is the prior-day level, so creations and redemptions are not netted within the day. The paper also says "We hence argue that our analysis provides a lower bound for the real impact" (sec. 2.2, p. ~13).

**Goel (sec. 2.1).** As extracted from the PDF: "Pt = Σj AUMj,t−1 Lj−1 rm(j),t", then orthogonalized on the same-day SPY return, and split into positive and negative parts. The exponent is printed with the L dropped in the extraction (it reads "Lj−1"). Check against the PDF before reusing the formula; do not copy it as is.

**Melvin and Prins (sec. 2.1).** The hedge is a fund's FX hedge: a hedger adjusts it monthly on the last business day, so the flow is proportional to the month's foreign equity return. Offset named: hedges are placed "about an hour before the 4pm fix" with a bank counterparty, who fills the order at the fix.

**Evans (Sec. 2, "Model"; "Pre-Fix Prices").** The offset is dealers' risk-sharing. "In an efficient risk-sharing equilibrium, dealers quote prices so that there is no expected aggregate imbalance in Fix orders." The price effect comes from the unexpected imbalance revealed by inter-dealer trade after the Fix.

**Net vs gross, summary of what the authors say:**
- Tuzun and Barbon both sum flows across funds with the same sign, because for |δ| > 1 each fund trades with its index. Neither nets the leveraged and inverse legs of the same index (Barbon sec. 2.3: "the required hedging multiple L × (L − 1) is strictly positive for L ∈ R \ [0, 1]"). The flow is therefore gross across funds, and it is the forced trade, not the open-interest change.
- Barbon contrast the two channels: "while a large and positive Gamma imbalance of a market maker could be compensated by a large and negative Gamma imbalance of another, for leveraged ETFs the hedging pressure is positively correlated, thus it could still have a larger price impact." (sec. 4.3, p. ~16-17)
- Melvin and Prins use gross transactions, "the amount bought plus the amount sold", for NBFI volume (sec. 4.3), which is a volume measure, not a net flow.

## 2. Measured close-window price effect

| Paper | Window | Sample | Regression | Coefficient and t | Note |
|---|---|---|---|---|---|
| Barbon (Table 6, col. 1) | last 30 min (15:30 to close) | 2012-2019, US optionable and LETF-linked stocks | r_end on Omega_LETF, control r_pre | 33.214 (t 5.42) | Omega_LETF in units of ADV_end; other cols add r_pre, RV |
| Barbon (Table 7, joint) | last 30 min | same | r_end on Gamma_HP and Omega_LETF | Omega 44.357 (t 4.56); Gamma −9.164 (t −4.53); joint: Omega 47.611 (t 4.94), Gamma −10.677 (t −5.32) | "the average impact of leveraged ETF rebalancing is about 4 times larger than that of Gamma" (p. 24) |
| Barbon (Table 12) | last 30 min, only stocks with |r_pre| < 10 bp | same | r_end on Omega | 71.441 (t 5.21) | removes the intraday-momentum confound |
| Barbon (Table 5) | last 30 min | same | signed volume share on Omega | 70.206 (t 6.08) | order-flow channel |
| Tuzun (sec. C.1, Table IV) | 15:00 to 16:00 | 2006-2011, all US equity LETFs by index category | return/σ on LETF flow/ADV | coefficients 0.83 (small) to 4.16 (mid-cap); t not in text | "a 1% move ... 6.9 basis points ... in an average large-cap stock" |
| Tuzun (sec. C.1) | same | 2006-2009 vs 2010-2011 | same | 0.78 to 4.85 (2006-09); 0.88 to 2.74 (2010-11) | |
| Melvin-Prins (sec. 5.1) | 15:00 to 16:00 London, last day of month | 2004-2012, 10 currencies, panel | currency return on demeaned month-to-date equity return | −0.0142 (F 25.5, R² 0.03) | "a 10% equity appreciation leads to 14 basis points of currency depreciation" |
| Evans (Table 5) | 1, 5, 15 min before 16:00 Fix | 2004-2013, 21 FX pairs | post-Fix change on pre-Fix change | coefficients −0.07 to −0.61; significant at 5% for all but three currencies in at least one horizon | |
| Goel (Table 1) | daily close, not a window | Jan 2017 to Mar 2025, SPX options | first difference of relative bid-ask spread on negative LETF pressure | ATM put −2.67 (date t −2.00, p 0.046; two-way t −1.70); about 0.30 pp per 1 SD | a spread effect, not a price effect; no close window |

Read-across: the price effect of forced flow is concentrated in the final 30 to 60 minutes in equities (Barbon and Tuzun), and Barbon show the leveraged-ETF leg is the one that "unequivocally" waits for the close: "leveraged ETFs unequivocally implement their portfolio rebalancing at the close" (intro, p. 6). Their hedging-window test (sec. 5.1, Fig. 6) finds the LETF coefficient is "virtually no impact" for any window except the last one.

## 3. Reversal: next open, next day

- **Barbon (sec. 5.3, "Transitory versus Persistent Components", Table 14).** Returns from the close of day t to 10:00 on day t+1 are regressed on the same drivers. The LETF coefficient is negative: "−45.959 (t −2.108)" in one specification. In economic terms, "on average 82% of the impact of delta-hedging and 32% of the impact of leveraged ETF rebalancing is reversed at the next open" (intro, p. 6 and sec. 5.3).
- **Barbon (intro, p. 6).** "more than 80% of the impact of market makers and a third of the impact of leveraged ETFs is reversed at the next open, highlighting the transitory nature of the phenomenon."
- **Tuzun (sec. C.2, Table VI).** Next-day return (close to 15:00 next day) on LETF flow: "negative and significant for all stock categories, ranging from −0.35 for small stocks to −4.24 for technology stocks." Subperiods: "−0.49 for small stocks to −4.77 for large stocks" (2006-09); "−0.31 for small stocks to −5.23 for large stocks" (2010-11).
- **Melvin-Prins (sec. 5.2).** Pooled AR regression of the 16:00 to noon-next-day return. The reversal coefficients are printed without their sign in the extraction; the text's "72% of the price movement ... has been reversed" for month-end (0.339 + 0.387 = 0.726) implies both are negative. Check the sign in the PDF before quoting. Month-end reversal is "two times larger on end-of-month days than other days."
- **Evans (sec. 4.3, "Trading Around the Fix").** The reversal is a negative correlation between pre-Fix and post-Fix moves: "the empirical correlation between pre- and post-Fix price changes is significantly negative for many currencies", with the post-Fix R² "generally small (i.e. below 0.2)".

## 4. Decay over time, and after publication

- **Barbon (sec. 5.4, rolling 3-year regressions, Fig. 8).** The LETF coefficient "fluctuating between 40 and 60, with a mean around 50 for the years 2012 through 2019." The gamma (option) coefficient "has started to increase in absolute magnitude afterwards ... during 2019 ... a coefficient of −16." Their intro: "the impact of delta-hedging has increased over time, whereas it remained constant for leveraged ETF rebalancing." So for LETF flow, no decay across 2012-2019 in their data.
- **Tuzun (sec. C.1, C.3).** Volatility effect is smaller after the crisis: "In the post-crisis period, the coefficient is smaller and goes from 0.71 for small stocks to 1.34 for mid-cap stocks" (vs 0.64 to 5.35 in 2006-09). Price-reaction coefficients fall for financials (3.09 per 1% of volume in the text example). Reversal is larger in 2010-11 (above).
- **Evans (sec. 4.3).** Post-2010 test: the currencies with the highest pre-2010 Sharpe were re-run after 2010, "This produced an average return across the currencies of 3.25 percent." The collusion section argues the pattern survived because "the regulators' descriptions of the collusive front running by dealers could have played this role" (decay slowed by disclosure).
- **Goel.** Effect "concentrated in high-VIX states ... close to zero in the low-VIX half of the sample" (abstract, Sec. 5). This is a state dependence, not a decay.
- **Ivanov-Lenkey (not read).** RePEc abstract line, from search snippet only: "After accounting for capital flows and standard risk factors, we find that the impact of ETF rebalancing on late-day returns and volatility is economically insignificant." Treat as a claim to check, not as a result read here.
- **Shum et al. (not read).** A secondary summary says rebalancing explains about a third of late-day volatility on average (CXO Advisory page). Not verified.
- **Cheng-Madhavan (not read).** As cited by Tuzun (sec. II): "Cheng and Madhavan (2009) argue that aggregate LETF rebalancing demand has price pressure on the end-of-day S&P 500 index returns." No decay claim is available from a read copy.

## 5. Net versus gross, and capacity

- Tuzun: 1% index move gives "$1.04 billion worth of stock", "0.79% of stock-market volume" (Dec 2011). In the last hour: "2-3% of volume in the last hour for average stocks ... For an average small stock, these flows can be as large as 18% of volume in the closing hour" (sec. B.1).
- Barbon: LETF flow alone reaches "about 4 times" the gamma effect on the average stock; Table 1 shows that for stocks above the 10% combined threshold, "the majority of the rebalancing amount is driven by Γ_HP" (sec. 2.4) — so the LETF leg is not the dominant one on the most-stressed names. Barbon also say, "the impact of leveraged ETF rebalancing is symmetric between large and small stocks" (intro).
- Goel and Barbon agree that offsets are not observed: Goel says "daily data do not observe dealer books and cannot rule out volatility-induced quoting" (conclusion).

## 6. Five lines: what a bitcoin hourly test should measure

1. **Window.** Bitcoin trades 24/7, so the test needs a clock-time "close": take 16:00 New York (the US equity close, the time the LETF swap must reset to, per Barbon sec. 5.1 "bound by their contractual obligation to deliver a multiple exposure at the market close") and measure the BTC move from the prior reference time (e.g. 15:00 NY) to 16:00 NY, using hourly bars. Barbon's last-30-minute window is not available on hourly bars; the 15:00-16:00 bar of Tuzun is the closest fit. ASSUMED: no BTC LETF exists here (none found), so the test uses a spot-BTC benchmark product or index, and this must be stated.
2. **Regressor.** Forced flow proxy as in Barbon eq. 6: sum over funds of L(L−1) × AUM × r_benchmark, scaled by BTC ADV in the window. Use the benchmark's return from the prior reset to 15:00 NY, not the close-to-close return. No LETF AUM exists to fill this in; the regressor is zero until a product exists, so the first test is a placebo on the US equity LETF flow applied to a BTC-correlated window, or waits for data.
3. **Controls.** Barbon's: the pre-window return (r_pre), an ex-ante volatility forecast (Barbon sec. 4.1, RV), a placebo window (e.g. 11:00-12:00 NY) with the same regressor, the S&P 500 close-to-close return (Tuzun sec. C.4 lead-lag control), and the option-gamma imbalance if BTC options are used (Barbon Gamma_HP analogue).
4. **Before/after split.** Split at the start of the first BTC spot ETF (January 2024 is a candidate date, ASSUMED, not verified here) and at each year in the sample, as in Barbon's rolling regressions (sec. 5.4). Report the LETF coefficient by year, not only pooled, because Tuzun finds the volatility coefficient shrinks after the crisis while the reversal grows.
5. **Reversal and cost.** Measure next-hour and next-day returns after 16:00 NY, as Barbon (82% and 32% of impact reversed at the next open) and Tuzun (negative next-day coefficients) do. Report the trade cost at 1x, 2x and 3x the quoted spread (Evans uses half the inside spread, sec. 4.3, and Table 6), and compare with a cash benchmark, before any money rule.

## 7. What could invalidate this note

- Two of the list papers are unread, so their numbers and any decay claim in Sec. 4 are second-hand.
- Tuzun's flows are hypothetical (a 1% move times total net assets), not observed trades; Barbon's Omega uses AUM at t−1 and benchmark returns to 15:30, so both are estimates with measurement error. Barbon call their estimate a lower bound.
- The Barbon sample (2012-2019) ends before the spot-bitcoin ETF era; the Evans sample is FX. Neither tests crypto.
- Melvin-Prins read from a 2013 working paper; sign of the reversal coefficients not confirmed in the extraction.
- Goel's Table 1 is a spread effect on daily data; it does not show a close-window price move.
