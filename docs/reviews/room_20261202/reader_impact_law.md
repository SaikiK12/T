# Reader report: impact law and dealer feedback (2026-12-02)

Read in full from legal arXiv PDFs. T11 = arXiv:1105.1694v3 (Toth et al.); BFL = arXiv:0809.0822v1 (Bouchaud, Farmer, Lillo); DB = arXiv:1412.4503v3 (Donier, Bonart); PB = arXiv:1706.04163v2 (Patzelt, Bouchaud). Eq. and page numbers are PDF numbers. All URLs are https://arxiv.org/abs/<id>.

## Claims table

| claim | quote | URL | eq/page |
|---|---|---|---|
| (a) Square-root law: I = Yσ√(Q/V), σ daily vol, V daily volume | "The numerical constant Y is of order unity." | T11 1105.1694 | Eq.1, p.2 |
| (a) DB generalise to I = Yσ(Q/V_D)^δ, with "V_D and σ the daily traded volume and daily volatility" | "The exponent δ has been consistently found to be approximately 1/2." | DB 1412.4503 | Eq.1, p.1 |
| (a) Bitcoin fit: ⟨I⟩ ≈ Ye Q^δ over four decades | "δ ≈ 0.5 and Ye ≈ 4.5 · 10−2" | DB 1412.4503 | Eq.4, p.8 |
| (a) Bitcoin Y-ratio after scaling by √(σ/V) | "gives a Y-ratio ... of Y ≈ 0.9" | DB 1412.4503 | p.8; Y0=0.9, σY=0.35 p.10 |
| (a) Consequence of Eq.1 at 1% of daily volume | "trading one hundredth of the daily volume moves the price by a tenth of its daily volatility" | T11 1105.1694 | p.3 |
| (b) Aggregate imbalance vs price change: linear for small imbalance as T grows | "becomes more and more linear for small imbalances" | T11 1105.1694 | Sec.2, p.2 |
| (b) At metaorder-completion time scales | "concavity has almost disappeared, except in rare cases" | T11 1105.1694 | Sec.2, p.3 |
| (b) Aggregate impact R(Q) for N trades is linear for small Q, slope depends on N | "For small values of Q the aggregate impact R(Q) is always linear with a slope which depends on N" | BFL 0809.0822 | text after Eq.6.41, p.58 |
| (b) Empirical slope falls with aggregation | "The slope of the linear region decreases with N." | BFL 0809.0822 | Sec.5, Eq.5.2, p.36 |
| (b) Patzelt-Bouchaud: sigmoidal master curve for N ≳ 10 | "exhibits a non-linear, sigmoidal shape" | PB 1706.04163 | Sec.I, p.2 |
| (b) Shape F(x) linear at small x, |x|^(1-β) at large x; fitted β = 1.3 ± 0.7 | "β > 1 to reversal towards lower impacts" | PB 1706.04163 | Eq.6-8, p.3-4 |
| (b) Slope of linear region scales as N^-κ, κ = ξ-ψ ≈ 0.25 | "It scales as N −κ with κ = ξ − ψ ≈ 0.25" | PB 1706.04163 | Sec.III.B, p.5 |
| (c) Single-trade impact must be transient in a linear model | "the impact to single trades must be transient, rather than permanent" | BFL 0809.0822 | Sec.6.4, p.44 |
| (c) Kernel G0(l) = Γ0 l^-β; sign-correlation γ≈0.5 gives β≈0.25 | "transient (β > 0) but itself non-summable (β < 1)"; "which means that β ≈ 0.25" | BFL 0809.0822 | p.44; p.55 |
| (c) Book memory time | "τlife = 1/ν∞ is also the persistence time of the fluctuations of the order book" | T11 1105.1694 | Sec.3, p.6 |
| (c) Post-impact decay about 1/3; I∞ ≈ 2/3 I (printed "32") | "the amplitude of the post-impact decay to be about 1/3 on average" | DB 1412.4503 | Sec.2, p.5 |
| (c) Isolated flow has no lasting effect | "the latter do not affect the price in the long run – or very few" | DB 1412.4503 | Fig.12, p.15 |
| (d) Market reacts to total flow; impacts do not add | "do not add up linearly" | DB 1412.4503 | Conclusion 5, p.16 |
| (d) Regression slope may be correlation, not impact | "often interpreted as a manifestation of the permanent component of the impact" | BFL 0809.0822 | Sec.6, p.58 |
| (d) Permanent part is correlation with later flow | "should be interpreted as a correlation between the metaorder and future" | DB 1412.4503 | Eq.10 context, p.15 |

Not seen: an explicit propagator kernel in T11; published versions; Brokmann et al. (2014) and Gomes and Waelbroeck (2015), cited only.

## Implications for the lab's kappa (inference)

Assumed: dealer re-hedge flow D = h·dP; the lab's kappa = -λ·g·S² is linear in λ.

1. Marginal versus average. From Eq.1, dI/dQ = I/(2Q), so the marginal impact is half the secant I/Q. A constant λ fitted as an average slope overstates the impact of a small extra flow at operating size by about 2.
2. Fixed point. With square-root impact, |dP| = Yσ√(h|dP|/V) has one stable solution, |dP*| = (Yσ)²h/V, and its marginal loop gain is 1/2. A linear loop built on the secant slope has gain 1, the point where 1/(1-κ) blows up. So the linear kappa is too big by about 2 at the size dealers actually trade, and it predicts amplification the concave law does not.
3. Transient. Peak impact exceeds the permanent part (DB: about 2/3 of peak in equilibrium models, near zero for isolated flow). A loop that re-hedges inside the decay sees the peak, above an hourly regression slope, so the linear kappa is too small at short re-hedge intervals.
4. Bin dependence. If PB's N-scaling (slope ∝ N^-0.25) carries to time bins (assumed, untested), an hourly bin with 60 times the trades of a minute bin has slope 60^-0.25 ≈ 0.36 of the minute slope. The lab's hourly lambda is the smallest of the family it could measure.
5. Identification. Regressing hourly returns on net taker flow alone, while dealer flow responds to the same return, is endogenous. BFL and DB say the aggregate slope mixes impact with correlation to later flow, so the null on hourly data does not identify feedback.
6. Where visible. The loop gain grows with re-hedge interval b roughly as b^(1-β) (BFL, β≈0.25 assumed for crypto) up to the memory time τlife (T11). Feedback should be most visible from the dealer re-hedge interval up to a fraction of τlife: minutes for fast re-hedgers, not hours. The re-hedge interval on this venue is not measured here.

Net: too big for large hedge moves (factor about 2) and too small for short re-hedge intervals (transient peak). The sign depends on dealer-hedge sizes Q/V and bin length. Test: local slope at actual hedge size, at 1 min, 5 min and 1 h bins.

## Hosts that failed

None. All four PDFs came from https://arxiv.org/pdf/<id>. `file` reported 2 pages for 1412.4503, but the text covers the full paper.
