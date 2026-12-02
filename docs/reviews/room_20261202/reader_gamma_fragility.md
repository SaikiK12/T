# Reader report: gamma fragility and the lab's kappa

Page numbers are PDF page numbers (printed page = PDF page minus 1 in Barbon and Buraschi). Sources read from legal copies; I did not read the published RFS version.

## Claims

| Claim | Quote | URL | Page/table |
|---|---|---|---|
| (i) Gamma imbalance is gamma-weighted hedger inventory divided by average daily share volume | "ADSV_i(t) is the average daily share volume for the stock computed on a 21-day rolling window" | http://www.abarbon.com/assets/Barbon_Buraschi_2021_Gamma_Fragility.pdf | Eq. (2), PDF p.14 |
| (i) Hedger inventory = broker-dealer minus customer inventory | "Hedgers Inventory_j = BrokerDealers Inventory_j − Customers Inventory_j" | same | Eq. (1), PDF p.12 |
| (i) Index proxy uses a call-minus-put gamma, normalized by ADV | "as a fraction of the average daily volume" | same | Eq. (4), PDF p.18 |
| (ii) Illiquidity interaction is a dummy, not continuous: the most illiquid half by Amihud | "a dummy indicating the most illiquid underlying assets, i.e. those below the median Amihud ratio" | same | Table V caption, PDF p.39 |
| (ii) Interaction coefficient and t-stat | "Dollar Gamma Imbalance (lag) × Low Liquidity -8.882 *** (-7.614)" | same | Table V, col. (3), PDF p.39 |
| (ii) Text reports the same interaction (t = -7.61) | "negative and significant (tstat −7.61) coefficient on the interaction term" | same | Sec. III.B, PDF p.20 |
| (iii) Daily horizon, volatility: negative gamma, larger absolute return | "the coefficient on ΓIB ... is negative and highly significant" | same | Eq. (3), Table II, PDF p.17, p.36 |
| (iii) Intraday horizon, sign: momentum when dealers short gamma, reversal when long | "Equity serial autocorrelation is positive (negative) when dealers are short (long) gamma." | same | H03, PDF p.20; Table VI, PDF p.40 (5-min coef. -1.814, t -4.830) |
| (iv) Dealer signs: assumed, not observed | "We assume that only broker-dealers and market makers are involved in delta-hedging." | same | Sec. II.B, PDF p.12 |
| (iv) Data: Nasdaq ISE, GEMX, PHLX, 10-20% of US option dollar volume | "a fraction between 10% and 20% of the worldwide dollar volume" | same | Sec. II.A, PDF p.10-11 |
| (iv) Sample: Jan 2010 to May 2020, 2,700 stocks and 4 indices | "The final sample includes four market indices ... and 2700 individual U.S. equity stocks." | same | Sec. II.A, PDF p.11 |
| (v) Out-of-sample: none seen. Only a post-2010 subsample check | "we document the robustness of the interaction of market frictions and gamma imbalance" | same | Intro, PDF p.6 |
| Table II coefficients vs text t-stats mismatch | Table II col. (1): "-5.069 ***", t "(-4.035)"; text: "t-statistics ranging between −5.07" | same | Table II, PDF p.36; text PDF p.16 |
| Clustering mismatch | Table II caption: "clustered ... Stock-Time"; text: "clustered by asset and month" | same | PDF p.16, p.36 |
| Ni et al. draft: mechanism, sign of gamma | "rebalancing by traders who hedge their option positions increases (decreases) underlying stock return volatility when these traders have net written (purchased) option positions" | https://ou.edu/dam/price/Finance/CFS/paper/pdf/pearsonPoteshmanWhite.pdf (July 2006 draft; Ni not an author; title differs) | Abstract, PDF p.2 |
| Ni et al. draft: normalization by price times shares outstanding | "multiplying them by the trade day's underlying stock price and dividing by the number of shares outstanding" | same | Sec. 4, PDF p.15 (scaled gamma (S/M)Γ, PDF p.11) |
| Ni et al. draft: effect size | "a one standard deviation shock to the gamma of the net option position variable is associated with a 37 basis point change in absolute return" | same | Intro, PDF p.6 |
| Ni et al. draft: main coefficient | "is equal to −0.000543 and highly significant, with a t-statistic of −7.624" | same | Table 2 text, PDF p.22; caption PDF p.40 |
| Ni et al. draft: direction tested? | Table 2 is |r| (caption: "Regressions of Absolute Return"); no signed-return table found | same | PDF p.40 |
| Ni et al. RFS 2021 (published) and Barbon post-publication evidence | Not seen (RFS full text paywalled; no out-of-sample replication found in search) | http://hdl.handle.net/10.1093/rfs/hhaa082 | Not seen |

## What bears on the lab's kappa

- **Scaling differs across the two papers, so no coefficient maps to kappa without a conversion.** Barbon normalizes by average daily share volume (eq. 2), a liquidity scale. Ni et al. draft normalizes by market cap (S/M, PDF p.11, p.15). Kappa uses S^2 times gamma per $, which is neither.
- **Illiquidity enters as a median-split dummy, not as lambda.** Barbon's Table V interaction (-8.88, t -7.61) supports the direction of prediction (b), but the lab's lambda × gamma product is not tested in functional form. The Table V caption (PDF p.39) describes the split.
- **Prediction (a) is untested.** Neither paper regresses price on signed option flow with a kappa-dependent multiplier. Barbon regresses |return| on lagged gamma (eq. 3). No amplification formula of the form lambda(F+D)/(1-kappa) appears in either paper I read.
- **Sign check.** Barbon's sign: negative gamma gives momentum, positive gives reversal (PDF p.20). The lab's model should reproduce that sign before any kappa is trusted.
- **Dealer signs are assumed.** Barbon's dealer inventory is built by assumption and from 10-20% of volume (PDF p.10-12). The index proxy relies on a collar assumption (PDF p.17). The lab's net-premium proxy is a different construction and inherits its own error.
- **Robustness is in-sample.** No out-of-sample test seen in Barbon. Ni et al. draft tests magnitude only. Treat both as evidence for a sign, not for a size.

## Hosts that failed

- papers.ssrn.com (SSRN 3725454): not attempted; ID unverified.
- hdl.handle.net/10.1093/rfs/hhaa082: paywalled, RFS text not read. No 403 seen.
- ou.edu via WebFetch: returned binary; the same PDF read with curl and pdftotext.
