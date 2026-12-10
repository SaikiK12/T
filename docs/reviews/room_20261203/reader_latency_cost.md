# Reader report: the cost of latency (Moallemi & Sağlam) against R543's latency points

Room 2026-12-03, reader/latency. Scratch and corpus: `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203d/reader_latency/corpus/` (`latency_paper.txt`, `p01.txt`..`p17.txt`, rendered pages `pg3-03.png`, `pg9-09.png`, `pg11-11.png`). Calculations: `.../reader_latency/calc2.py`, `calc3.py`.

Convention: "PDF p." is the page of the file I read; "journal p." is the printed OR page. PDF p. = journal p. - 1069. Equations were read from the rendered page images because the text layer drops symbols.

## What the lab already has

- `scripts/seen_rounds.py --pages "latency" --all` lists hits in `docs/reviews/room_20261203/critic_r543_prereg*.md`, `reader_maker.md`, `docs/reviews/reading_chain_20261203.md`, `docs/topics/EDGE_MAP.md`, `docs/DIRECTION.md`, `docs/VENUE_STRUCTURE.md`, `docs/reviews/room_20261202/audit_blocked_b.md` and others. I did not open the non-latency hits.
- `docs/reviews/open_questions.md` line 70 (MK2) already poses the question and names "Moallemi-Sağlam (reader running)". No file in `docs`, `research`, `scripts` or `registry` cites "Saglam" or "Cost of Latency" before this room. So the paper itself is new to the lab.
- `research/intake/reading_round_20261120.md` lines 1-40 cite Moallemi & Yuan (pp. 9, 20: a resting order's value is P(fill) x (half-spread - adverse selection)) and Lehalle & Mounjid (pp. 12, 17). They do not cover latency cost.
- `experiments/maker_latency_v1/FINDINGS.md` (R543): saving +4.91 bp at lat 0, +0.30 at 5 min, -5.68 at 15 min (NW t 3.03 / 0.16 / -2.82); paired drop lat0 minus lat5 +4.62 bp (SE 0.48). Its "What could invalidate it" item 1 already says five-minute candles are coarser than a bot's latency.
- `experiments/passive_kraken_v1/FINDINGS.md` line 31: taker cost at H 6 h on thin coins 20.0 bp; passive cost 15.1 bp.

## What I read

| Source | Legal copy | Pages read |
|---|---|---|
| C. C. Moallemi and M. Sağlam, "OR Forum: The Cost of Latency in High-Frequency Trading", Operations Research 61(5), 2013, pp. 1070-1086 | Columbia Business School file server, `https://business.columbia.edu/sites/default/files-efs/pubfiles/25476/Moallemi_latency.pdf` (17 PDF pages, INFORMS layout, DOI 10.1287/opre.2013.1165) | All 17 PDF pages in text. Equations on PDF pp. 3, 9 and calibration on p. 11 checked on rendered images. |

Not read: the electronic companion (appendices A-C with the proofs of Theorems 1-3). It is not in the copy I could fetch. Reason in section "What I could not find or verify".

Access note: the `drupalgsb-test.paas.cc.columbia.edu` mirror that the search returned reset the TLS connection through the agent proxy (`Recv failure: Connection reset by peer`). The `business.columbia.edu` mirror of the same file worked. I also tried `ora.ox.ac.uk`; its PDF is a different paper (Cartea & Sánchez-Betancourt, FX fill ratios), so I discarded it.

## 1. The model and the main result

**Setting.** Risk-neutral seller who must sell one share over [0, T] by market or limit orders. Impatient buyers arrive as a Poisson process with rate μ, each with a fixed reservation premium δ above the bid.

- PDF p. 5 (journal 1074): "We assume that there are impatient buyers who arrive to the market according to a Poisson process with rate". The reservation rule is (4) with the limit order filling when a buyer arrives and "the limit order will execute if L ⩽ S + δ".
- PDF p. 5: "we can interpret the parameter δ as the prevailing bid-offer spread; that is, the bid-offer spread in the absence of the liquidating trader."
- Benchmark without latency: h̄0 = δ(1 − e^{−μT}) (Theorem 3, PDF p. 9; journal 1078).
- Latency: an order placed at decision time t reaches the market Δt later; decisions are discrete at intervals Δt (PDF p. 7, journal 1076). Value under optimal policy with latency: h0(Δt).

**Definition 1, equation (12)** (PDF p. 9, journal 1078): LC(Δt) ≜ (h̄0 − h0*(Δt)) / h̄0, "the amount a trader forgoes due to latency, as a percentage of the cost-of-immediacy."

**Main asymptotic result, Theorem 3** (PDF p. 9, journal 1078), read from the rendered page:

h0(Δt) = h̄0 · (1 − (σ/δ) √(Δt log(δ² / (2π σ² Δt)))) + o(√Δt), as Δt → 0.

**Corollary 1** (same page, journal 1078), read from the rendered page:

LC(Δt) = (σ √Δt / δ) · √( log( δ² / (2π σ² Δt) ) ) + o(√Δt), as Δt → 0.

This is the paper's equation (1) (PDF p. 3, journal 1072). The text there: "From (1), it is clear that the latency cost is an increasing function of the ratio of the standard deviation of prices over the latency interval (i.e., σ√Δt) to the bid-offer spread."

**Scaling.** Answer to "is it σ√Δt, σ²Δt or something else?" Neither. It is σ√Δt times a square root of a logarithm. Equivalently LC depends only on u = σ²Δt / δ²:

LC = f(u) = √( u · log(1/(2πu)) ).

The paper says so: PDF p. 9 (journal 1078): "asymptotically, latency cost does not depend on the length of the time horizon T or the arrival rate of impatient traders μ. As a function of the remaining parameters, the asymptotic latency cost depends only on a composite parameter that is the ratio of the one-period standard deviation of price changes σ√Δt to the bid-offer spread δ."

Two properties of f that the paper does not state:

- f is increasing only for small u. Its maximum is 0.2420 at u = 0.0585 (my computation, `calc3.py`). It falls to 0 at u = 1/(2π) = 0.159. The paper's sentence "Corollary 1 suggests that the latency cost is increasing in this ratio" (PDF p. 10, journal 1079) holds only on the small-u branch.
- So the formula, as printed, cannot give a latency cost above about 24% of the cost of immediacy, at any σ, δ or Δt. The paper's exact (dynamic programming) values were computed only up to 500 ms (Figure 7, PDF p. 12, journal 1081). Above the ceiling the formula is not a claim of the paper.

## 2. The paper's empirical calibration

GS (Goldman Sachs), 4 January 2010, from TAQ (PDF p. 11, journal 1080):

- "Initial bid price: S0GS = $170.00."
- "Bid-offer spread: δGS = $0.058, i.e., equivalently, 3.4 basis points relative to the initial price"
- "Arrival rate of market orders: μGS = 12.03 (per minute)"
- "Price volatility: σGS = $1.92 (daily), i.e., approximately equivalent to an annualized volatility of returns of 17.9%."
- "Trading horizon: T = 10 (seconds)."

Results:

- PDF p. 12 (journal 1081): "The latency costs decrease from approximately 20% of the cost of immediacy to 5% of the cost of immediacy, as the latency decreases from 500 ms to 5 ms."
- PDF p. 13 (journal 1082): "the approximate and exact latency costs are quite close across the entire range of latency values."
- Historical NYSE stocks 1995-2005, fixed 500 ms human latency (PDF p. 13, journal 1082): "the median latency cost incurred by trading on a human time scale roughly tripled, increasing from approximately 5% to approximately 14%."
- Implied latency at a 10% target (PDF p. 13): "the median implied latency decreased by approximately two orders of magnitude over this time frame."
- Top quartile of US equities, 500 ms latency (PDF p. 13): "faces a latency cost of at 15% to 25%" (as printed).

Limits the paper states (PDF p. 11, journal 1080): "our modeling assumptions (e.g., Browian motion price processes, Poisson arrivals of impatient traders, constant bid-offer spread, etc.), our empirical measurement of latency cost requires estimates of the high-frequency price volatility σ and the prevailing bid-offer spread δ." Also: the volatility "underestimates the actual volatility faced by a high-frequency trader with a very short trading horizon" because microstructure noise is filtered out.

**My check of the calibration (inference, `calc2.py`).** The paper calls σ "daily", but Δt is in seconds. Taking σ per √second = 1.92 / √23,400 (a 6.5-hour day) = 0.01255 gives x = σ/δ = 0.216. Then Corollary 1 at 500 ms gives 0.212 (21%), and at 5 ms gives 0.039 (4%). Both match the paper's Figure 7 text. With σ in daily units the log argument is negative, so the paper must mean a per-√second σ. The paper does not state this conversion.

## 3. Applying it to the lab (my inference, marked)

### 3a. Mapping the quantities (assumed)

- Paper LC = loss of value as a fraction of the cost of immediacy h̄0 = δ(1 − e^{−μT}).
- Lab loss D(Δt) = saving(0) - saving(Δt), in bp per leg-side. Taker cost is 20.0 bp (`passive_kraken_v1` line 31). I take it as the lab's cost of immediacy. This is an assumption: the 20 bp includes the 5 bp fee and a $1,000 walk, not only the half-spread. So the ratio LC_lab = D/20 is a mapping, not a measurement.
- Lab latency Δt = 5 min or 15 min, against the paper's milliseconds. The paper's result is for Δt → 0 with an o(√Δt) error. Nothing in the paper says it holds at minutes.
- Lab order: a resting limit at mark minus half-spread (assumed to play the role of the paper's premium), fills by a print through the limit on 5-minute candles.

Lab points: D(0) = 0 by construction; D(5) = 4.62 bp (paired, SE 0.48); D(15) = 10.59 bp (4.91 + 5.68; SE about 2.0, from the reported t of -2.82 on the saving).

As fractions of the 20.0 bp taker cost: LC_lab(5 min) = 0.231; LC_lab(15 min) = 0.529.

### 3b. Does the paper's scaling fit the three points? (computed, `calc2.py`, `calc3.py`)

**No, not in the form printed.** Two independent checks.

1. Ratio test. The paper's √(Δt log) law gives D(15)/D(5) below √3 = 1.732, because the log term falls as Δt grows. The lab gives 10.59 / 4.62 = 2.29 (log ratio 0.830, SE of log ratio about 0.22). The pure √Δt law (log ratio 0.549) is 1.3 SE away. A pure Δt law (log ratio 1.10) is 1.2 SE away. The power exponent that fits both points is 0.76. So the three points alone cannot tell √Δt from Δt. They do not fit the paper's form (which needs the ratio below √3 and near 0.89 on its small-u branch, log ratio -0.12, about 4.4 SE away).
2. Ceiling test. The paper's form is capped at 0.242 of the cost of immediacy. The lab's 15-minute point is 0.529. That is outside the form for any σ, δ, Δt. The 5-minute point (0.231) sits just under the cap.

Fit of the paper's form to the 5-minute point: u = σ²Δt/δ² must solve f(u) = 0.231. Two roots, u5 = 0.0357 (branch A, small) and u5 = 0.0849 (branch B, large). Branch B is at the top of the curve; its 15-minute point would need u = 0.255, beyond the validity bound u < 1/(2π) = 0.159, so B cannot be extended to 15 minutes at all. Branch A predicts LC(15 min) = 0.206, i.e. 4.1 bp, a value below the 5-minute point. The lab shows 10.6 bp.

### 3c. Extrapolation to 1 s, 5 s and 30 s (my inference)

Using u(Δt) = u5 × Δt / 5 min on each branch, LC = f(u), taker cost 20 bp:

| Latency | Branch A (u5 = 0.0357) | Branch B (u5 = 0.0849) |
|---|---|---|
| 0 | 0 (by construction) | 0 |
| 1 s | 0.59 bp (2.9%) | 0.85 bp (4.2%) |
| 5 s | 1.15 bp (5.8%) | 1.63 bp (8.2%) |
| 30 s | 2.33 bp (11.6%) | 3.15 bp (15.8%) |
| 5 min | 4.6 bp (fit) | 4.6 bp (fit) |
| 15 min | 4.1 bp (form) vs 10.6 bp (lab) | outside the form |

Under the assumed mapping, the form says a 30-second latency costs about half of what a 5-minute latency costs, and the loss grows like √Δt.

### 3d. The lab's 0-minute point

The 0-minute point is the paper's benchmark: LC(0) = 0, and the saving at zero latency is the value the model starts from. So it is not an outlier in the paper's sense. But the model's benchmark assumes the decision price equals the bid and the limit prices against that same bid. The lab's own numbers say that is false on these coins: the hourly mark is 35.3 bp from the first trade on average (|gap| above the half-spread on 72% of coin-days); on first-candle fills the first trade is already 14.7 bp past the mark on the limit's side (`maker_latency_v1/FINDINGS.md` lines 23-24, 38-40). So the 4.91 bp at lat 0 is a model-consistent number only if the mark equals the market at 00:00 UTC. It is not, and the paper has no term for a jump at the decision instant. Verdict: the 0-minute point is model-inconsistent in its level, not in its shape. Its gap is a decision-price effect, which the paper does not cover.

The 15-minute point is different. Its size (10.6 bp, above the formula's ceiling) is not explained by the √Δt shape. The lab's own miss cost (259 orders at about 212 bp each, `maker_latency_v1/FINDINGS.md` line 21) is a fill-and-drift cost, not the price-level shortfall the paper models. My reading: the 15-minute drop is driven by the misses and their drift, which lie outside the paper's model.

## 4. The measurement that separates the two

Two competing readings of the 5-minute and 0-minute numbers:

- (A) Latency-cost reading: a resting bot in the book within seconds of 00:00 UTC keeps the first-candle fills. The loss then grows like √(Δt log) and should be about 1-2 bp at 5 seconds and about 2-3 bp at 30 seconds (section 3c).
- (B) Decision-price reading: the first-candle fills are prints already through the limit at 00:00:00, i.e. the mark was stale. The loss is then in the decision price and should not depend on Δt at seconds scale. D(5 s) should be near D(0), near 4.6 bp, and the first print should sit through the limit at t0.

Columns needed (held or obtainable):

- Trades (public tape, ms timestamps): timestamp_ms, price, quantity, taker side, trade id, for each of the 68 thin coins, 2026-08-17 to 2026-11-15, window 00:00:00-00:15:00 UTC.
- Book at 00:00:00.000: best bid, best ask, depth at the top three levels (to rebuild the mid at decision, not the hourly mark).
- Order events (uid, type, direction, quantity, limit price, timestamp, cancel reason): needed to rebuild the queue ahead of the lab's limit and the 259 newly missed orders.

What the lab holds now (checked):

- `data/kraken_passive/trade5m/` has 132 files of 5-minute candles (`PF_*.parquet`). Not a tape. This is the reason the first-candle question cannot be answered yet.
- `data/kraken_probe/pilot_PF_XBTUSD_20261028T074500_120s/` has `executions.jsonl.gz` and `orders.jsonl.gz`, ms timestamps, with makerOrder and takerOrder fields (direction, quantity, limitPrice, orderType, timestamp) and OrderCancelled events. It is a 120-second pilot on XBTUSD only. The format is right; the window is not.
- `data/kraken_hist/` has candles_1d and funding only.
- So "the lab has Kraken's public trade history with timestamps" holds only as an API, not as data on disk. I did not test the API.

Cheapest decisive observation: for the 259 newly missed orders and a matched set of first-candle fills, compute (i) the first print after 00:00:00.000 and its ms timestamp, (ii) whether it trades through the limit, (iii) the fill and saving for latencies of 0, 1, 5, 30 s and 1, 5, 15 min from the tape. Prediction under (A): D(1 s) about 0.6 bp, D(5 s) about 1.2-1.6 bp, D(30 s) about 2.3-3.2 bp, and first prints not through the limit at t0. Prediction under (B): D(5 s) about 4.6 bp and first prints through the limit at 00:00:00.

Kill condition for the paper's model as a description of these thin coins: if D(30 s) is above the form's 30-second value by a factor of 2 or more, or if D(15 min) stays above 10 bp at 5 s and 30 s, the √Δt law does not describe the loss.

Required side input: thin-coin spread δ (per coin, at 00:00 UTC). The ceiling implies the loss cannot exceed 0.242 · δ · (1 − e^{−μT}) in price terms, so 10.6 bp of loss would need δ above about 44 bp to be inside the form. I could not find the thin-coin spread in the lab's FINDINGS files. It has to come from the book snapshot.

## What I could not find or verify

- The electronic companion (appendices, proofs of Theorems 1-3 and Corollary 1's error term) was not available from the copy I fetched. I checked the printed statements and the calibration numbers only.
- Equation (1), Theorem 3 and Corollary 1 were read from rendered page images, not from the text layer, which drops symbols. Calibration numbers were read from the rendered page 11. The Figure 7 curve values were not extracted; I used the text's "20% to 5%" statement.
- The per-√second conversion of σ (section 2) is my inference. The paper says "daily" and the arithmetic reproduces its 500 ms result only under that conversion.
- The ceiling of 0.242 is my computation from the printed Corollary 1. It is not in the paper. The paper does not claim the formula holds above its small-latency regime, and it does not report exact values above 500 ms.
- The mapping from the lab's saving to LC (section 3a) is an assumption. The taker cost 20.0 bp is not the paper's cost of immediacy, and the lab's latency is in minutes against the paper's milliseconds.
- The 15-minute standard error (2.0 bp) is derived from the reported NW t on the saving, not from a paired drop. The paired SE is not reported at 15 min. The conclusion on the ratio test holds for SEs between 0.5 and 2.5 bp only in direction; the magnitude of the rejection depends on it.
- Lab numbers are taken from `maker_latency_v1/FINDINGS.md` and `passive_kraken_v1/FINDINGS.md` as written. I did not re-run any script, and I did not open `experiments/*/results`.
- I did not read the lab's other latency-tagged hits (critic and reader files of this room, `reading_chain_20261203.md`), so I may have missed a prior use of the paper's formula. A grep for "Corollary 1" or "log(δ" in those files would settle it.
- No Kraken tape was fetched. The measurement in section 4 is designed, not run.
