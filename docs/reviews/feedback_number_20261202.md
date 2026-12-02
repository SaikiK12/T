# The feedback number κ: my own quantity for mixing GEX with the net premium (2026-12-02)

The owner, 2026-12-02 07:46 UTC: "le Gex seul ne fonctionne pas mais avec le net premium et autres oui … toi
devient un mathématicien phd et essaye de faire pareil". This page derives one equation for the hedging flows, says
what it predicts and at what size, and names the decisive observation. The test is R538 (`experiments/kappa_amplify_v1/`).

## 0. What the lab and the field already know
- **The lab** (each headline read on its page):
  - R292, GEX alone, against next-day realized volatility and hourly autocorrelation: NULL, with the wrong sign in
    discovery (`experiments/dealerflow_v1/FINDINGS.md:1-50`).
  - R295, signed option flow alone, as the "net premium" over 1-24 h: NULL. Screen delta flow at 4 h reads
    validation t +3.02 against discovery −0.82 (`experiments/optflow_v1/FINDINGS.md`, result table).
  - R296, the Friday expiry unwind: NULL (`experiments/charm_expiry_v1/FINDINGS.md:11`).
  - M316 is QUEUED: when screen makers are short gamma, the next day's hours mean-revert. It is post hoc, and its
    sign is the opposite of the theory (`registry/methods.csv:288`).
  - The options family stands at 0 passes out of 14 decided (`scripts/base_rates.py`).
- **No one has tested the product.** GEX and the signed flow were each tested alone; their interaction never was.
- **The field** (room reports in `docs/reviews/room_20261202/`):
  - Frey-Stremme, Sircar-Papanicolaou and Platen-Schweizer derive the same multiplier on volatility, 1/(1 − κ).
    None of them predicts the direction of returns (`reader_feedback_theory.md`).
  - Barbon-Buraschi, "Gamma Fragility": gamma imbalance divided by average daily volume, with momentum when dealers
    are short gamma. Their gamma × low-liquidity interaction has t −7.6 (Table V), from equity option data with
    signed dealer inventories (`reader_gamma_fragility.md`).
  - Ni-Pearson-Poteshman-White: one SD of net purchased gamma moves |r| by about 12%. Only the 2006 draft was read.

## 1. The economic question
- The folklore says GEX alone has no edge but GEX plus the net premium does.
- Is there a mechanism that makes them multiply rather than add?
- What size does that mechanism have in crypto, measured from our own data?

## 2. The mechanism: one equation for the hedging flows
**The dealers' hedge.** Dealers hold option positions q_i (the opposite of the takers'). Their hedge in the
underlying is h = −Σ q_i Δ_i(S, σ, t). By Itô:

  dh = −Σ q_i (Γ_i dS + Vanna_i dσ + Charm_i dt + ½ Speed_i d⟨S⟩) − Σ Δ_i dq_i.

Each term is a forced trade:
- **Γ dS** is the feedback term: it scales with the move itself.
- **Vanna dσ** is driven by volatility.
- **Charm dt + ½ Speed d⟨S⟩** is the clock term.
- **Δ dq** is the hedge of new option trades: the net premium in delta units.

**Result 1, an identity (my derivation).** Differentiate the Black-Scholes equation in S (r = 0). For a driftless
price this gives E[dΔ] = −σ² S Γ dt.
- The predictable hedge flow from the clock alone is therefore E[dh_USD]/dt = σ² S² G = 100 σ² × GEX per 1%,
  per year. G is the dealers' net gamma.
- Monte Carlo checks it to a ratio of 0.996-1.002 on four strikes and expiries
  (`experiments/kappa_amplify_v1/discovery/pde_check.py`, log line 1-5).
- At σ = 0.5, the median of that flow over 2023 is −$0.03M per hour in BTC and −$0.02M in ETH (discovery log). The
  median hourly Binance quote volume over 2023 is $301.6M (BTC) and $151.7M (ETH), from `data/klines_1h`. The clock
  term (charm plus speed) is about 0.01% of an hour's volume, so it is closed at Fermi, consistent with R296.

**Result 2, the multiplier.** Let λ be the price impact of flow, F the outside flow, and D = S Σ Δ dq the hedge of
new trades. Market clearing with dP/P = λ(F + D − G S² dP/P) gives

  dP/P = λ (F + D) / (1 − κ),   κ = −λ G S² = 100 λ (−GEX per 1%).

- **GEX is a multiplier with no sign.** κ > 0 when dealers are short gamma.
- **D carries the direction.** Its sign is known by construction, because every Deribit trade is signed.
- **The mix is a product.** The quantity the model asks for is the impulse λD/(1 − κ), not a sum such as
  "GEX + premium". That is why each test alone (R292 and R295) could miss it.
- **The same multiplier applies to all flow,** including the perp's own taker flow. In 2023 that flow was about
  21-26 times D: the median |f| is 0.038 of an hour's volume, and the median |D| is 0.0015-0.0018. So the multiplier
  is easiest to see in the impact of perp flow.

**The predictions** (to first order, r = β f (1 + κ)):
- **P1, the amplification law:** the slope of r on flow rises with κ. The model's own size is
  γ = s × 100 × β × L, where L is the past impact of one hour's volume and s is the share of the market that
  Binance's flow stands for (assumed 0.3-1).
- **P2** (theory): volatility scales with 1/(1 − κ). R292 tested its daily form, and it was NULL.
- **P3, the owner's mix:** the impact of D, and its next-hour continuation, rise with κ.

## 3. The barrier
- **We sign every trade from 2022** and rebuild positions hour by hour. Dashboards guess the side of each trade.
- **That is a measurement edge, not a moat.** Anyone can download Deribit's history.

## 4. Fermi, measured on 2023 only (`experiments/kappa_amplify_v1/discovery/discovery.log`)
| Quantity | BTC | ETH |
|---|---|---|
| λ, Binance perp, bp per $1M (median) | 0.69 | 1.68 |
| GEX per 1%, $M (median; share of hours with dealers short gamma) | −11.8 (90%) | −7.0 (72%) |
| κ at s = 1, median / 90th pct / 99th pct | 0.09 / 0.25 / 0.34 | 0.12 / 0.73 / 1.05 |
| \|D\| / hourly volume, median / 90th pct | 0.20% / 0.92% | 0.24% / 1.29% |
| \|λD\| in bp, median / 99th pct (hourly sd 46 / 50 bp) | 0.47 / 9.0 | 0.67 / 17.8 |

- **Read at s = 1, κ is not small.** At the median the model makes every flow about 9-12% stronger.
- **κ is an upper bound.** λ uses Binance's flow alone, so the true κ is s times this.
- **So P1 on perp flow is the cheapest decisive observation.** That flow has the power, and the model fixes the
  size in advance.
- **D alone is below the forced-flow stop.** At the median it is 0.20-0.24% of hourly volume, under the 0.5% line
  of CLAUDE.md step 4; at the 90th percentile it is above. The test goes on because of the multiplier: at s = 1 it
  would move every flow by 9-12% at the median.

## 5. Discovery (2023, read before the freeze; the same log)
- **Contemporaneous, r on λD alone:** slope +7.1 (BTC, t 7.7) and +4.1 (ETH, t 9.6). That is 4-7 times the model's
  impact.
  - Once the perp's taker flow is in the regression, D adds nothing (t −0.08 and +0.66).
  - So the co-movement of the net premium with price is common flow (both react to the same news), not a hedge
    impact.
- **P1:**
  - With the λ-free scaling (g = −GEX / hourly volume) and a liquidity control, the pooled slope on f × g is −97
    (t −1.61).
  - The model at s = 1 asks for +956 (BTC) and +1,464 (ETH).
  - Observed over predicted: BTC −0.01 [−0.43, +0.41]; ETH −0.07 [−0.15, +0.01].
  - ETH alone meets the per-coin rejection bound (its upper end is below 0.3 of the model). BTC is too noisy.
    The discovery verdict under the two-coin rule is MIXED.
- **P3, the owner's mix:** NULL in both forms (t −0.71 contemporaneous; t −0.24 next hour).
- **Specifications tried in discovery: about 20** (each coin counted once; every one is in the log). Their t on the
  interaction ranged from −4.5 to +2.3, and the sign changed with the scaling (λ-based against λ-free). That is why the frozen rule uses the
  λ-free form with a liquidity control, and requires both coins to agree.

## 6. The choice, with proof (CLAUDE.md step 2)
| Option | P (base rate) | Value if true (assumed) | Cost | Note |
|---|---|---|---|---|
| **R538 κ test (P1 size, P3 mix)** | options 0/14 → about 0.06 for a pass in the model's sign | €0 directly. It decides the sign question under M300, M308 and M316 | 2 h (builder done) | the owner's explicit request |
| Liquidation cascade as a κ term (room inventor) | flow/pattern families 0-15% | unknown; size about 2-5% of hourly volume per 1% move (assumed) | 6 h; only an OI proxy is held | next, if R538 says gamma feedback is absent |
| MA-D1 money path (R537 follow-up) | carry_tradfi 2/7 | about 24 €/yr upper bound | 3 h | low value |
| N1 netting | portfolio 0% confirmed | +4.5%/yr at N200 (R186) | blocked on power (0.20) | deferred |

- **The choice is R538.** The owner asked for it, and it settles a structural input the lab keeps reusing.
- **The binding constraint is an idea:** whether hedging feedback exists in crypto at all.
- **Lens:** "Change the scale". The model is tested on the large flow, not on the small one.

## 7. What could make this page wrong
1. **Makers are not dealers** (R292's assumption). The no-blocks variant is reported. An inverted sign would read
   as DAMPS, not NULL.
2. **λ from Binance alone** fixes κ only up to s. The size rule uses the low end, s = 0.3.
3. **Black-Scholes gamma** is taken at the last traded IV. A sticky-strike surface would change G near expiry; the
   variant without options under 24 h is reported.
4. **The identity in Result 1** assumes a constant σ and a driftless price. With a skew, vanna adds a term.

## Corrections after the critic (2026-12-02; `docs/reviews/room_20261202/critic_r538.md`, items 5, 12, 13, 14)
- "ETH rejects … even at s = 0.3" is now the per-coin bound; the discovery verdict was MIXED.
- "A hundred times" was about 21-26 times.
- The 0.5% forced-flow stop is applied to D.
- The volume and σ behind the clock flow are sourced.
