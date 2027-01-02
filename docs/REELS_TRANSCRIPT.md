# The owner's two reels: what the media actually says (2026-10-19)

Latest additions: reel 36 of 2027-01-02 (options strike and absorption on NQ), at the end; reels 32 and 33 of 2026-12-24 (a ranking of methods, the option Greeks); the [2026-10-29 IV Walls / TradeX ORB review](#the-owners-two-reels-of-2026-10-29-iv-walls-and-tradex-orb) distinguishes recovered captions/frames from unknown speech. Open community code is assessed in [the research review](archive/HYBRID_REVIEW_20261029.md#reels-and-tradingview-community-follow-up).

How it was obtained:
- **Download:** `yt-dlp` 2026.08.19, with no login. The public page itself is a login shell.
- **Speech:** `faster-whisper` "small" on CPU, with audio decoded by ffmpeg.
- **Frames:** extracted at 3 frames per second.
- The files stayed in the session scratchpad and were not committed.

## Reel 1: instagram.com/reel/DcOhWbqm3vK (Git Radar, @git.radar, 2026-08-19, 71.8 s)
- **Caption:** "Production-grade Rust-native trading engine with deterministic event-driven architecture
  https://github.com/nautechsystems/nautilus_trader".
- **Speech** (English, language probability 1.00):
  - "This project, Nautilus Trader, is a high performance engine that handles all the complex math and speed required
    to trade stocks or crypto at a professional level."
  - "It's built in a language called Rust…"
  - "it lets you test your strategy using historical data before you risk a single cent in the real market. It ensures
    that the exact same logic you used for your experiments works perfectly when you start trading with real money."
  - "…it has already earned 26,314 stars…"

## Reel 2: instagram.com/reel/DcgZhLyiZ3o (Filip Gajko, @iclosegreen, 2026-08-26, 6.3 s)
- **Speech:** none. Whisper finds no segments; the track is music.
- **Frames:** one title card, "6 github repos that run a hedge fund from your laptop", over a desk of trading screens.
- **Caption:** it describes six roles, does not name the repositories, and says "comment 'GIT' and i'll send you the
  list". The names go out by direct message, so they cannot be recovered from the media.
- **Roles and the most likely repositories** (inference, matching Codex's `docs/TOOLS_FROM_REELS.md` on
  `codex/forward-lane-completion`):

| Role | Most likely repository |
|---|---|
| Candle foundation model | Kronos |
| scikit-learn portfolio optimizer | skfolio |
| Rust engine | NautilusTrader |
| Market-making bots on 140+ exchanges | Hummingbot |
| Crypto bot with ML retraining | Freqtrade / FreqAI |
| Natural-language research workspace | Vibe-Trading is the closest fit |

- **The caption's one engineering claim worth keeping:** "the ai in these repos never sends orders. it forecasts, the
  optimizer sizes, the engine executes."

# The owner's three reels of 2026-10-21

Obtained the same way: `yt-dlp` without a login, `faster-whisper` "small" on CPU, frames at 3 per second. The media
stayed in the scratchpad. Whisper's mishearings are corrected in brackets.

## Reel 3: instagram.com/reel/DdSBAFqOlg7 (vince.quant, 2026-09-14, 82 s, 1,275 likes, 17 comments)
- **Caption:** every systematic strategy is a function of the past path. Rough path theory describes the path by its
  signature (the sequence of iterated integrals). Hambly and Lyons (2010) proved the signature determines the path,
  and any continuous function of the path is a linear combination of signature terms. So moving-average crossovers,
  RSI, Bollinger bands and the Kalman filter are all close to such a combination. Futter, Horvath and Wiese
  (Quantitative Finance, 2025) make this a portfolio method.
- **Speech:**
  - "Every trading rule is a function of the path… a moving average, an RSI, a Kalman filter, each one designed by
    hand."
  - "Level 1 is where it ended up, level 2 the areas it swept, the shape of a trend, or which of two assets moves
    first."
  - "[Futter], [Horvath] and [Wiese] regressed a momentum strategy on the signature. The R-square climbs from 66% at
    order 1 to 98% at order 11."
  - "The best weights have a closed form, the inverse covariance of the terms times what each contributes to profit…
    with only the constant term it is the plain [Markowitz] portfolio."
  - "The hard part is estimating it: the expected signature is noisy and the paper only tests it on a few ETFs."
- **Lab:** M299 (UNTESTED). The reel is honest about the weak point. The R-squared shows that a signature can
  imitate an indicator, not that the indicator makes money. It is a price-path learner, so it inherits the record of
  R263 (5,472 chart rules, one survivor) and the prop trader's "nothing based on OHLC worked". It goes in as one
  learner in the ML-ranker family, not as its own lane.

## Reel 4: instagram.com/reel/DeuGt7VgpWJ (aleksrosme, 2026-10-20, 47 s, 390 likes, 15 comments)
- **Caption:** "10/20 Break of 713GEX + Call Heavy Premium = 120POINTS Trade".
- **Speech:**
  - "As market opened today we saw SPX staying under negative gamma after respecting this major put spread seller."
  - "QQQ reclaimed [the] 713 [GEX] level for my pre-market plan… QQQ went into [call heavy] premium which confirms
    bullish sentiment."
  - "Looking at the order flow… bunch of sellers trying to step in combined with bullish imbalances… we retest 713 on
    QQQ aligned with [the daily value] area high, which was my confirmation to take this trade for 6R."
- **Frames:** a QQQ chart with a "Net Drift (Premium)" panel and marked GEX levels.
- **Lab:** one winning trade with a discretionary entry (GEX level, option premium, order-flow imbalance, volume
  profile). Nothing here can be counted; the parts that can be measured are M300 (gamma regime and levels) and M264
  (order-flow imbalance).

## Reel 5: instagram.com/reel/DeqPhIDt7j8 (nickelninjatrades, 2026-10-19, 79 s, 679 likes, 119 comments)
- **Caption:** "Comment MISS to get first priority for Gamma Exposure University." The video sells a course and a
  heatmap site.
- **Speech:**
  - "Every morning before I even look at a chart, I pull up the [Gamma] Exposure Heatmap… This map shows me exactly
    where dealers are positioned."
  - "I simply want to wait for price to reach one of my [Gamma] Exposure levels… make sure that the EMA sequence is
    aligned… starts to flag at that major… level… I need volume to come in on the break of the flag."
  - "My [Gamma] Exposure level is my stop-loss and I target the next [Gamma] Exposure level below."
- **Lab:** the rule is concrete enough to test once gamma history exists: wait for a GEX level, require EMA
  alignment, a flag and a volume break, stop at that level and target the next one. "Dealers are positioned" rests
  on an assumption: the heatmap guesses which side dealers hold. M300 keeps the call and put sides apart so either
  convention can be tested.

## What the three reels changed
- **A recorder.** No free archive keeps Deribit open interest by strike over time. `scripts/record_deribit_chain.py`
  now saves the full BTC, ETH and USDC option chains every hour (4,852 options in the first snapshot), and
  `gex()` turns a snapshot into gamma per strike. M175, M289 and M300 can be tested once enough hours accumulate.
  The regime question (a) needs a few months of hours. Expiry pinning needs more: there is one Friday expiry a week,
  and only 12 month-end expiries a year.
- **Two rows:** M299 (signature trading) and M300 (dealer gamma regime and levels).
- **No result.** None of the three reels shows a track record that can be checked.

# The owner's reel of 2026-10-21 (late), sent with "research QuantData"

Obtained the same way: `yt-dlp` without a login, `faster-whisper` "small" on CPU, and frames at 1 per second. The
media stayed in the scratchpad.

## Reel 6: instagram.com/reel/DevaMerNUk_ (julias.algos, 2026-10-21, 53 s, 1,325 likes, 19 comments)
- **Caption:** "What happens when a market maker encounters a trader or algorithm with more information than the
  average trader? Toxic order flow is when a market maker gets picked off, buying right before a crash or selling
  right before a spike."
- **Speech** (English):
  - "Why do high-frequency trading firms spend $300 million just to shave 1 millisecond off their execution time?
    Most people think that HFT firms buy microwave towers just to beat retail traders to the punch. But the reality
    is exactly the opposite. Speed is defense against a concept called order flow toxicity."
  - "Market makers are constantly quoting prices to buy and sell, but sometimes they face informed traders,
    algorithms, or news-driven funds that know something that the market maker doesn't… The market maker gets
    picked off, buying before a crash, or selling before a spike."
  - "To survive, they track a metric called VPIN to track order flow toxicity. When the math shows that informed
    traders are entering the market, then market makers must pull back and cancel their quotes right away."
- **Frames:**
  - the Chicago to New Jersey fiber and microwave routes (6.6 ms against 5 ms);
  - a "retail flow / passive LPs / active LPs / arbitrageurs" meme;
  - an adverse-selection chart ("you buy at 500, price moves lower after execution");
  - the VPIN formula, Σ|V_B − V_S| / Σ V over n volume buckets, with "ranges from 0 to 1";
  - the flash-crash chart of E-mini price against VPIN (Easley, López de Prado and O'Hara).
- **Lab:**
  - Adverse selection is real: maker fills in R193 and arXiv 2502.18625.
  - The metric is not. **R291 `vpin_v1` is NULL.** Built from Binance's exact taker sides, VPIN worsens 1-hour
    volatility forecasts out of sample on BTC, ETH and SOL perps. The papers' bulk-classified VPIN is mostly volume.
    Plain volume flags crash hours far better (about 40x top against bottom decile, against 3x).
  - The reel shows the 2010 chart without the Andersen and Bondarenko rebuttal.
  - Write-up: `experiments/vpin_v1/FINDINGS.md`, `docs/archive/QUANTDATA.md` section 3.

# The owner's four reels of 2026-10-22, sent with the `lse-data` repository

Obtained the same way: `yt-dlp` without a login, `faster-whisper` "small" on CPU, and frames at 1 per second. The
media stayed in the scratchpad.

## Reel 7: instagram.com/reel/Derh59yMyv8 (quant_labde, 2026-10-19, 96 s, 3,761 likes, 47 comments)
- **Caption:** "Are these 90%+ winrate bots actually safe?"
- **Speech** (English):
  - "Bots that almost never lose get sold every day. So I built one and ran it on seven years of gold… Price drops, it
    buys more. Drops again, it doubles up. Then it waits until the whole pile is back in profit. No stop loss."
  - "98.9% of its cycles closed in profit… Then came September 2023. Gold kept falling. The bot kept buying. One
    single cycle. About $820,000 gone… Over seven years, the account was wiped out 14 times."
  - "So I took the doubling out. Same size on every buy. Now 99.9% of cycles won. But the last one never came back.
    When the data ended, it was still open. $140,000 underwater."
  - "Our own NASDAQ bot… wins only 56.4% of its trades, but every trade has a stop. Its worst drawdown since 2019,
    26.6%… A win rate tells you how often you win, not what one loss costs you."
- **Frames:**
  - an XAUUSD M5 grid bot, 2019-2026;
  - "COMBINED BASKET UNDERWATER", with position size stepping 1x → 2x → 3x;
  - the equity curve of 14 wipeouts, each a slow climb then a vertical drop;
  - "GOLD 1,330 → 4,000 in this test";
  - "WIN RATE ≠ SAFETY".
- **Lab:**
  - Nothing new to test. The reel is its own test, and its lesson is already a lab rule:
    - martingale and size escalation are on the prop "never do" list (`docs/archive/PROP_FIRMS.md`);
    - no lane is ranked by win rate;
    - gates read net PnL, the worst drawdown and cost sensitivity (`docs/GATES.md`).
  - Its fair point: even without doubling, a grid with no stop carries an open loss the win rate hides. Here the
    loss was −$140k at the end of the data, after gold tripled.
  - The NASDAQ bot's numbers (56.4%, −26.6%) are shown without costs, a period split or out-of-sample dates. They
    cannot be checked.

## Reel 8: instagram.com/reel/DeF5_5yPtDb (telonicstrading, 2026-10-05, 46 s, 1,069 likes, 1,864 comments)
- **Caption:** "I built a machine learning model that predicts the next day's efficiency ratio. Comment 'MODEL' to
  see what it predicts every day."
  - The 1,864 comments are mostly the word "model". The reel is a sign-up funnel.
- **Speech** (English):
  - "Instead of trying to predict direction, the model predicts the next day's efficiency ratio… A high ratio means
    price moved clean in one direction while a low ratio means price chopped back and forth."
  - "The model makes its predictions with a logistic regression that weights 15 different measurements of how
    price has been moving."
  - "High efficiency days performed the best while the low efficiency days made about a third of the money per
    trade. So I added a gate that skips those low efficiency days entirely and that one change improved almost every
    performance metric… that improvement held on two years of data the models never seen."
- **Frames:** "15 measurements, 15 learned weights", scored from "toward chop" to "toward trend":

  | What the market just did | Weight | What it's been doing lately | Weight |
  |---|---|---|---|
  | realised volatility | −0.204 | days of chop in a row | +0.065 |
  | today's efficiency | −0.198 | 5-day efficiency | +0.044 |
  | 20-day efficiency | −0.036 | 10-day efficiency | +0.013 |
  | variance ratio | −0.101 | 20-day mean efficiency | −0.024 |
  | false-breakout rate | +0.182 | yesterday's efficiency | −0.200 |
  | distance from the 50-day | −0.198 | efficiency 2 days ago | −0.135 |
  | | | change in volatility | −0.119 |
  | | | chop share, 5 days | +0.009 |
  | | | chop share, 10 days | +0.098 |

  No strategy, threshold, AUC, trade count or equity curve is shown.
- **Lab: R293 `er_v1` is NULL** (`experiments/er_v1/FINDINGS.md`).
  - **The setup:**
    - the same 15 measurements on BTC, ETH and SOL perps;
    - a logistic regression fitted on 2021-23 and read on 2024-26;
    - the gate applied to a first-hour trend rule fixed in advance.
  - **The forecast:**
    - tomorrow's efficiency is weakly predictable (AUC 0.537);
    - today's efficiency alone does as well (0.536);
    - our fitted weights agree with the reel's in sign 12 times out of 15.
  - **The gate:** it made each trade worse (−3.3 bp). The rule lost either way.
  - **Post hoc,** the first UTC hour reversed in both windows. That is M315, for unseen data only.

## Reel 9: instagram.com/reel/Dcdew99nERj (datasciencefoundry, 2026-08-25, 175 s, 11,818 likes, 40 comments)
- **Caption:** "These are 8 of the most important supervised machine learning algorithms you should know."
- **Speech** (English): a lesson on film ratings:
  - linear regression ("minimizes the sum of the squared errors");
  - logistic regression ("squashes that weighted sum through an S-curve… log loss");
  - k nearest neighbours;
  - the support vector machine ("the widest margin");
  - the decision tree;
  - the random forest ("averaging them reduces overfitting");
  - gradient boosting ("each new tree corrects the error that is still left");
  - XGBoost ("regularization… handles missing values… trains in parallel");
  - the neural network.
- **Lab:** nothing to test. It is a general lesson with no trading claim. All eight model types are standard:
  - the lab fitted a ridge logistic regression in R293;
  - the old session fitted a ridge and GBM composite (R162, `docs/archive/OLD_SESSION_EDGES.md`).

## Reel 10: instagram.com/reel/DeAhvMBI5ET (machinelearningtogo, 2026-10-02, 112 s, 5,964 likes, 33 comments)
- **Caption:** "Machine Learning from Scratch, part 22: the idea behind XGBoost." Its example is 500 made-up bank
  customers: train on 400, test on 100, 200 rounds at learning rate 0.01.
- **Speech** (English):
  - "XGBoost builds many small decision trees, one after another, and each new tree fixes the mistakes the earlier
    ones still make… After 200 trees the model gets 84 of the 100 new customers right."
  - "XGBoost adds three things on top: a penalty for trees that grow too complicated, smarter steps that also use how
    the slope bends, and an engineering that makes it very fast. That is why it wins so often on table data."
- **Lab:** nothing to test directly.
  - Boosted trees win on tabular data whose signal is stable, like credit and churn.
  - Market returns are mostly noise, with a signal that drifts between years.
  - The old session's rankers found nothing (`docs/archive/OLD_SESSION_EDGES.md`, M042):
    - the 390-cell megascan, 0 of 390 (R161);
    - the ridge and GBM composite, rank IC 0.01-0.04 (R162).
  - A boosted model on the R293 features would be one more trial on the same weak target (AUC about 0.54). It
    would not answer a different question.
  - **If the ML family (M042-M044) is run, it runs as one frozen family with purged walk-forward,** as the plan
    says, with the trial count of every model and setting.

## What the four reels changed
- **One test:** R293, NULL. The reel's method does not carry over to crypto perps with this rule.
- **One new seed:** M315, the first-hour fade, for unseen data only.
- **No new rule:** reel 7's lesson (win rate is not safety) is already in the gates and the prop "never do" list.
- **The two ML lessons** say nothing about markets. The old session's GBM tests stand.
- **The repository** sent with them (`lse-data`) is assessed in `docs/guides/DATA_SOURCES.md`. It is a candidate source
  that needs the owner's key.

# The owner's TikTok and four reels of 2026-10-22 (afternoon)

Obtained the same way. The reels came through `yt-dlp` without a login. Its TikTok extractor failed on this post, so
the video address came from the public page's own data, with the page's cookies. Speech is transcribed with
`faster-whisper` "small" on CPU, and frames are taken every 2 seconds. The media stayed in the scratchpad.

## Reel 11: instagram.com/reel/DXrQvB0EYz7 (hooper.algo.fxx, 2026-04-28, 1,642 likes, 77 comments)
- **Speech:**
  - "This is the Oxford Strat, and this is where I get ideas on how to build algorithms. There are about a hundred on
    this page."
  - "Out of 100 strategies that I build, 93% will be unprofitable, leaving only seven with an actual viable edge. The
    only way to really know is to build hundreds if not thousands."
- **Frames:**
  - the site's "Reviews of trading strategies (public domain)", rated A/B/C/D. Examples: 2-bar narrow range, 3-bar
    momentum, Hikkake, Hook, Oops, narrow range 4/7, TD Sequential, Wyckoff, Keltner 3-phase, Hull and zero-lag
    moving-average filters, Aroon, ADX filters;
  - his MT4 tester listing FX expert advisors: "TokyoRangeBreakout", "FirstXMinBreakout", "EngulfingRoundNumber",
    "DoublePinBar", "GOLDEN WEEKEND".
- **Lab:**
  - **The 7% is the lab's own experience.** About 70% of its rounds are NULL, and nothing has passed gate 1.
  - **Building thousands only works with the multiplicity counted.** R263 tested 5,472 chart strategies as one
    family with a reality check, and the program reads every result against `registry.program_trials()`.
  - **The site is a harvest source** for the plan's "remaining chart and TA rules not in R263". Most of its rules
    are covered by R185, R243 and R263. The pattern rules not yet coded (Hikkake, Oops, NR4/NR7, TD Sequential) go
    into the next chart family as one frozen PREREG, not one by one.

## Reel 12: instagram.com/reel/DYWqgGkOyE1 (deltatrendtrading, 2026-05-15, 5,433 likes, 134 comments)
- **Caption:** "This is what it looks like to begin exploring a trading idea properly, programmatically,
  mathematically."
- **Speech:**
  - The rule: "in regular trading hours only, we mark out the first 15-minute bullish order block, and then on the
    1-minute timeframe, on a tap of that order block, we enter a long trade, targeting a fixed multiple of risk with
    the stop below the bottom of the order block."
  - "Over five years of Nasdaq front-month data… the bootstrapped 95% confidence interval for trade return by day
    spans zero."
  - "If you compare the actual order block timing versus a randomized entry model… a p-value around 0.01 for mean R."
  - "If we instead wait for price to move down to the bottom 25% of the box… with a 1.5R target." The parameters came
    from his training set. "On the test set [from about 2025]: 199 trades, 0.339 mean R per trade… the confidence
    intervals are fully positive."
  - "It drastically underperforms buy and hold."
- **Lab:**
  - **His method is the lab's:** a fixed rule, a null of randomized entries, a bootstrap and a held-out set. His
    test set is small (199 trades), and the 25% entry and 1.5R target were tuned on the training set.
  - **The rule is new to the lab at 1 minute on an index.** R185/R186 tested ICT order blocks on crypto 1h bars:
    gross only, below cost.
  - **It can be traded where the owner trades.** MEXC lists NAS100_USDT, SPX500_USDT and US30_USDT perps, open since
    2026-01-29, with a 0 maker and 2 bp taker fee. The LSE vault holds NAS100, SPX500 and US30 ticks from 2023-02.
    Queued as **M320**, with the M206 opening-range break in the same family.
  - **Unseen days exist:** everything after the reel's date (2026-05-15) is unseen by its author. LSE's index bars
    must first match an independent close (`docs/guides/DATA_SOURCES.md`).
  - **A second lead came from checking the instrument (M321).** These index perps trade through the weekend on a
    Hyperliquid-sourced price while the index and CME futures are closed. Does the perp's move in closed hours
    revert at the reopen? M051 (do TradFi perps track their underlying) can now be tested with LSE's reference ticks.

## Reel 13: instagram.com/reel/DaNNDObtRxN (andreacimi.trading, 2026-06-30, 9,726 likes, 174 comments)
- **Caption:** "Trading strategies tier list w/ market maker."

| Strategy | His tier | Lab |
|---|---|---|
| Opening-range breakout | A, "backed by proper research" | M206 UNTESTED; now in M320's family on index perps |
| VWAP mean reversion | A | M207 TESTED (NULL), M305 R290 NULL |
| Bollinger band mean reversion | D, "lagging" | R243 / R263 NULL |
| VIX mean reversion | S, "if you time it incorrectly, it's going to be extremely painful" | R239/R241 (t 1.94 then −0.05), R283 vixpanic |
| Post-earnings drift | A, "small caps not followed by analysts" | M222: stocks, data not free; not a perp |
| Option premium selling | A, "large funds overpay for protection" | M138 R209 NULL (DVOL timing), M214/M224 (short-vol timing) |
| ICT unicorn | F, "I tested it… there was no edge" | M110: R185-R187 below cost |
| Martingale | D | On the prop "never do" list |
| Reverse martingale (size up winners, cut losers) | common practice | `docs/archive/SIZING_EVIDENCE.md`; R281 confidence-sized carry |
| Trendline bounce | F, "completely discretionary" | No rule to test |

- **Lab:** His A tier is the academic list, and the lab has tested most of it. Only the opening range on a liquid
  index at 1 minute is untested. It is now M320.

## Reel 14: instagram.com/reel/DdRchNXxHKW (max_kelleyy, 2026-09-14, 1,493 likes, 2,621 comments)
- **Caption:** "Trading with AI isn't easy, but these repos will help. Comment 'stack' and I'll send them over." Most
  of the 2,621 comments are the word "stack".
- **Speech and frames:** "five repos to create an AI hedge fund". Four are shown:
  - OpenBB (73k stars, the data layer);
  - Investor Skills by Questflow (about 1.9k stars, "macro theses of top investors as agent skills");
  - TradingAgents by Tauric Research (the agent framework);
  - Vibe-Trading (the execution layer, "13 brokerages").
- **Lab:**
  - **These are tools, not rules (M165).** TradingAgents' own paper tested 3-5 US stocks over one quarter of 2024
    (M102, BLOCKED: it needs a dated news archive).
  - **An LLM's knowledge leaks the future:** a model trained after the test window "knows" the outcome. Any such lane
    runs forward only, with frozen prompts and a pinned model (M312).

## TikTok: tiktok.com/@ojrenick/video/7699222826628238606 (2026-10-21, 119 s, 12.9k plays, 867 likes)
- **Caption:** "upward and onward #stocks #optionstrading". He is the creator of one of the owner's TikToks of
  2026-10-21 (`docs/archive/VIDEO_DIG.md`).
- **Speech:**
  - "New rule number one of trading: ask not why the market is going up. Ask why should the market be down…
    Technicals… we're in an uptrend. Fundamentals, that's earnings… in an uptrend."
  - "We saw a bunch of call buying happen in Tesla, like above the ask, which means they were scrambling to buy calls
    ahead of the report… SpaceX hit above the implied move… those options looked pretty cheap."
  - "That VIX rule of 16 suggests VIX should have been coming down… we were getting less than 1% moves despite the
    VIX being higher."
- **Lab:**
  - **"Ask why it should be down":** a long bias while trend and earnings rise. That is time-series trend, tested
    many times (R284 trendpull, R263). For crypto perps the lab has no earnings analogue.
  - **The rule of 16 is a known identity.** VIX/16 is roughly the S&P's expected daily move in %, because √252 ≈
    15.9. The crypto analogue is DVOL/19.1 (√365).
    - When daily moves stay below it, implied volatility tends to fall. That is the volatility risk premium.
    - The lab measured it (M215) and timed it on Deribit (M138, R209 NULL).
    - It is not new.
  - **Call buying above the ask before a report** is option flow. The lab tested it on Deribit (R295, M311/M313),
    and QuantData-style tests on SPY are possible with LSE's option prints (`docs/archive/QUANTDATA.md`). It is not a perp
    rule.

## What the five clips changed
- **Two new queue rows:**
  - **M320:** the opening order block and opening range on US index perps, at 1 minute.
  - **M321:** the closed-hours gap on MEXC's 24/7 index perps.
  - Both trade on MEXC at 0 / 2 bp. Both need LSE's index ticks and MEXC's index-perp klines.
- **One harvest source:** the Oxford Strat's public-domain pattern list, for the next chart family.
- **No new rule from the tier list, the repos or the TikTok.** Each item maps to a tested or queued row above.

## Reel 15: instagram.com/reel/DejYIVkhcLQ (goatfundedtraderhq, 2026-10-16, 9,008 likes, 142 comments)
- **Who:** Goat Funded Trader, a prop firm. The clip is a skit: a man in a gold mask pitches his method to a panel.
- **Speech:**
  - "I use Malaysian support and resistance… People in Malaysia tweet that."
  - "I go in the four hour, there's a buy and a sell, where the buy has closed, on top of that, and where the sell
    opens, that's my resistance. That strategy makes millions."
  - The panel: "Bunch of BS."
- **Comments:** mostly jokes; "MSNR is the best", "msnr, am trying on that". No numbers and no test.
- **The method (MSNR):** from LuxAlgo's "Malaysian SnR" page and the TradingView script "Malaysian SnR [by DanielM]".
  - **Levels come from candle bodies, not wicks.**
    - **A-level:** the close of a bullish candle followed by a bearish one, a line-chart peak.
    - **V-level:** the reverse, a line-chart valley.
  - **Freshness:** a level is "fresh" until a wick touches it. The method trades the first touch.
  - **Gap levels:** the method also uses gaps between one candle's close and the next one's open. 24/7 perps have
    none.
  - LuxAlgo publishes the rules but no test.
- **Lab:**
  - **It is a testable rule:** fade the first touch of a fresh level, or follow a 4-hour close through it. That is
    **M323**, frozen as **R306 `msnr_v1`**: 12 crypto books (fade or break × a level life of 5 or 30 days × a 24 h,
    72 h or 1:2 ATR bracket exit) on the top 50 Binance perps.
  - **The secondary read** covers Binance gold and silver and MEXC's FX, metal and index perps. It is report only,
    since most of MEXC's index history starts in 2026.
  - **Priors are against it.**
    - R243's pivot breaks and fades lost.
    - R246's round-number levels carried only the generic one-hour reversal.
    - R248 closed the pivot family.
    - R263's 5,472 chart rules found nothing.
  - MSNR's two differences are the body-based level and the freshness rule. R306 tests exactly those.

## Reel 16: instagram.com/reel/DeKFE8OEq-i (iamzarch, 2026-10-06, 388 likes, 28 comments; French)
- **Who:** "The Candidate" by The Finance Games, episode 1, a mock trading interview with buzzers. A candidate is asked
  about the volatility smile.
- **Speech (translated):**
  - "25-delta put, 25-delta call, do you know what that means?"
  - "Which is more expensive in terms of vol? The put costs more than the call."
  - The candidate starts on put-call parity (C − P = S − K·e^(−rT)) and its assumptions: no arbitrage, European
    options.
  - "The smile is fundamental… it has to come at once."
- **Lab:**
  - **The 25-delta risk reversal** is the call's implied vol minus the put's at the same delta. A rich put (negative
    RR) is the equity-index norm.
  - **In BTC the sign changes with the regime.** Calls traded rich in the 2020-21 and 2024 rallies (Amberdata; Coin
    Metrics computes the series).
  - So the skew is information, not a constant. An unreviewed SMU dissertation (2026, Deribit 2021-04..2025-12)
    reports the 25-delta 90-day RR predicting BTC returns: t 3.73 with 13 controls, 1.91 alone.
  - **The lab holds the data to test it:** every Deribit option trade with its implied vol (`data/deribit_trades`,
    BTC from 2016-11, ETH from 2019-03).
    - The hourly 25-delta RR can be built from those trades, with delta from Black-Scholes.
    - That is **M174**, queued as **R307 `rrskew_v1`**: discovery 2021-23, validation 2024-26, no 2020.
  - **Prior:** single-asset timing signals have been NULL here (R209 DVOL, R292 dealer gamma, R295 option flow). The
    expected result is a null.

## Reel 17: instagram.com/reel/DbIlAc1g0LM (oddsonopenpod, 2026-07-23, 8,580 likes, 109 comments)
- **Who:** Tom Costello on the Odds on Open podcast. The on-screen title reads "Ex-Quant PM, Tudor Investment Corp".
- **Caption:** "Everybody in quantitative finance is a genius."
- **Speech:**
  - "A kid from Caltech… builds a high-frequency system, but he doesn't know that a high-frequency market-making
    system has a short volatility bias. Basically a mean reversion system that's betting that everything goes back to
    normal. So when volatility spikes he takes a loss."
  - "That happened to roughly 50% of the market makers in crypto on 10/10 this last year."
  - "Every inefficiency in the market is directly related to somebody else thinking they're going to do better than
    you… understanding their incentives, estimating them, modeling them… The rest is just math."
- **Checked:**
  - **The crash is real.** On 2025-10-10/11 about USD 19 billion of positions were liquidated, the largest
    liquidation in crypto's history. Top-of-book depth fell by more than 90%, and market makers withdrew (FTI
    Consulting; insights4vc).
  - **The "50% of market makers" figure has no source we could find.**
- **Lab:**
  - **The claim is a property of books, so it becomes a report, not a bet.**
    - Every mean-reverting or liquidity-providing book in the lab is short volatility, the fade books and the carry
      books included.
    - **M324** is a stress-day report: each book's PnL on named stress days (2021-05-19, LUNA, FTX, 2024-08-05,
      2025-10-10/11) and on the worst 1% of volatility days, beside its mean.
    - The R304 pick's short leg already shows this kind of tail (COAI, +1,850% in a week).
  - **The other side of his point is a strategy (M325).** When market makers pull quotes, the few who stay are
    paid. Nagel (2012, "Evaporating Liquidity") finds that equity reversal returns rise after stress.
    - In crypto: the 1-day cross-sectional reversal only on the days after market stress, against the same book on
      other days.
    - R245 found the unconditional reversal loses to cost (−17.5 bp/day), so only a stress-day lift would make it
      tradable.
    - Queued for its own id.

## What the three reels changed
- **One frozen lane now:** R306 `msnr_v1` (M323). It runs after the freeze is pushed.
- **Two queued lanes:**
  - **R307 `rrskew_v1`** (M174): the Deribit 25-delta risk reversal as a BTC/ETH signal, from held option trades.
  - **M325:** liquidity provision after stress (Nagel for crypto).
- **One tool:** M324, the stress-day report beside every book's mean (`lab/stress.py`, next).
- **One correction kept on file:** the "50% of crypto market makers lost on 10/10" figure is unsourced. The crash
  itself is documented.
- **Sources:**
  - LuxAlgo, "Malaysian SnR": https://www.luxalgo.com/library/concept/malaysian-snr/
  - TradingView, "Malaysian SnR [by DanielM]": https://it.tradingview.com/script/yqRdpnSH-Malaysian-SnR-by-DanielM
  - Amberdata, "The Smile: why crypto's skew tells a story equity markets never will":
    https://blog.amberdata.io/the-smile-why-cryptos-skew-tells-a-story-equity-markets-never-will
  - Coin Metrics, skew (constant maturity, constant delta):
    https://docs.coinmetrics.io/market-data/market-data-overview/volatility/skew-constant-maturity-constant-delta
  - SMU dissertation (unreviewed): https://ink.library.smu.edu.sg/etd_coll/887
  - FTI Consulting, "The Crypto Crash of October 2025":
    https://www.fticonsulting.com/insights/articles/crypto-crash-october-2025-leverage-met-liquidity
  - insights4vc, "Inside the $19B flash crash": https://insights4vc.substack.com/p/inside-the-19b-flash-crash
  - Nagel, S. (2012), "Evaporating Liquidity", Review of Financial Studies 25(7).

## TikTok: @aleks_rosme, 2026-10-28 QQQ 723 GEX short claim
- **Caption:** “10/28 723QQQ GEX + Failed Buyers = 1:4R 75POINTS Trade.”
- **Partial English caption track (seven cues from 00:00.1 to 00:24.8 of 00:45; not checked against speech):** The public page exposes an `eng-US` `big_caption` track marked `isAutoGen:false` and `isOriginalCaption:true`; the linked VTT separately says “Source: MT” and “Version: 8:big_caption.” These ambiguous labels do not establish human verification. The VTT SHA-256 is `d90339d6c33a737982fbbb7ce09245d4757937a1f9d0e4a49114ea96cc0bf1a0`. It says SPX entered negative-gamma territory with downside GEX magnets, then has a garbled phrase whose literal wording is “respacting” near the 7750 SPX pivot. It then describes NDX/SPX put-heavy premium, QQQ breaking 723 and prior-day RTH value-area high, buyers failing to hold above, and the creator saying this confirmed the trade. No later caption cues cover the remaining 20.2 seconds; the speech is unknown.
- **Frames:** The cover shows an OptionsDepth SPXW/GEX display with the “MM” participant filter, dates 10/28–30 and Gamma 3D. This does not establish the QQQ level’s source or model.
- **Timing check:** The public post timestamp is 15:12:58 UTC (11:12:58 EDT); the Fed statement was scheduled for 14:00 EDT. The “pre-FOMC” label is consistent with the calendar.
- **Lab:** `TT26-04-QQQ-GEX-FAILED-BUYERS` maps to existing M235 as a bearish variation of the earlier bullish 713 reclaim narration. M235 remains BLOCKED. No contract, GEX sign/vendor, option-flow definition, trigger, entry, stop, size, fills or costs are specified; “4R / 75 points” is an unverified creator claim. Zero trials and zero market outcomes.
- **Sources:** [TikTok post](https://www.tiktok.com/@aleks_rosme/video/7701736934955076886); [Fed statement](https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm); [OptionsDepth FAQ](https://www.optionsdepth.com/faq); [Cboe TBT](https://datashop.cboe.com/enhanced-us-options-trade-by-trade-execution-detail); [Cboe Open-Close](https://datashop.cboe.com/cboe-options-open-close-volume-summary); [OIC open-interest FAQ](https://www.optionseducation.org/referencelibrary/faq/general-information).

## The owner's two reels of 2026-10-29: IV Walls and TradeX ORB

Public pages and ordinary captioned embeds were fetched without login after the web reader was throttled.
Receipts are in the [intake manifest](../research/intake/reels_tradingview_batch_20261029.json); media remains
outside Git. There is **no verified complete speech transcript for either reel**.

- [DdTNtTLNSLU](https://www.instagram.com/reel/DdTNtTLNSLU/) is @atraintrades, Austin Green, captioned
  “Can’t beat the IV Walls.” Its cover advertises a 90% win rate with a performance screenshot. The embed marks
  video copyright-blocked and supplies no video URL. Only caption, metadata and cover were received; no claim
  is made about the unavailable speech. [SRC26-041](../research/intake/cards/SRC26-041.md) distinguishes related
  public Fractal/TradeWellX descriptions from this reel's unknown exact model.
- [DZvAMYZA1ae](https://www.instagram.com/reel/DZvAMYZA1ae/) is @bennnytrades, Benny. Its caption promotes
  data-backed systems and asks for an ORB comment. The public video was received (108.017 seconds). Sixteen
  seven-second-spaced frames, plus 41/77-second frames, show chart examples, a parameter-optimization slide
  and historical strategy reports. No exact PnL statistic is adopted from the screenshots. An OCR attempt
  produced noisy subtitle fragments and does not establish the audio. The author-linked public TradeX
  description and later revision notes supply the bounded rule/version evidence in
  [SRC26-042](../research/intake/cards/SRC26-042.md); invite-only code and trade export remain unavailable.

These refine existing M206/M213/M412 scopes. They do not establish a profitable system or revive prior nulls.
The owner's subsequent community-strategy request led to complete reading of three public Pine sources,
SRC26-044–046, and an exact distinction from the QQQ paper in SRC26-043. The
[four-arm proposed comparison](archive/HYBRID_REVIEW_20261029.md#reels-and-tradingview-community-follow-up)
keeps parent, single filters and combined filters on common tickets and dates. It has not been registered or run.

## Reel 18: instagram.com/reel/DfPJm5FB754 (rational_edge, 2026-11-02, 51 s, 853 likes, 219 comments)
- **Source.** The owner sent it on 2026-11-03. Downloaded with yt-dlp 2026.10.26 and browser impersonation, no login.
  Speech transcribed with faster-whisper "small" on CPU. The media stayed in the session scratchpad.
- **Caption.** "Your backtest looks too good? Good. Now try to break it."
  - Monte Carlo: "same trades, same +72% return, but the worst order hits 3.1× the drawdown".
  - Walk-forward: "+32% a year in-sample, −0.4% out-of-sample. That's memory, not edge."
  - Sensitivity: "a plateau survives a regime change. A spike dies."
  - Labelled "Simulated example · not financial advice". It is a lead for a free guide ("Comment TEST").
- **Speech** (English): three tests before going live.
  1. Shuffle the trades 1,000 times: "you're not testing the strategy, you're testing the luck of the sequence".
  2. Walk forward: "optimize on one chunk of history, then test on the next one… window after window".
  3. Nudge every parameter: "a real edge is a plateau… if it's a lonely spike, the first regime change kills it".
- **Lab: nothing new to test. All three are already standard here, and the reel leaves out the test that removed most
  of our candidates: how many rules were tried.**
  - **Walk-forward and out-of-sample.** Every lane is frozen on discovery and read once on validation. R263 scored a
    rolling walk-forward stream. Reserved samples (2020, MEXC-only coins, post-archive) are read in batches.
  - **Reshuffling.** R263 bootstrapped its walk-forward stream to size leverage. `lab/dependent_null.py` resamples days
    in blocks rather than shuffling trades. Shuffling trade order keeps the mean and sum. It sizes drawdown but cannot
    tell an edge from luck.
  - **Plateau versus spike.** R386 counted all 303,520 grid cells as trials and compared the best one with a placebo
    maximum over the whole grid, which is a stricter form of this test. Families are frozen with their neighbours, and
    every cell counts as a trial (`registry.program_trials()`).
  - **What the reel does not cover.** It omits costs at 1x/2x/3x, the number of trials, a placebo or shifted-signal
    null, and survivorship. Most of our nulls failed on those points, which these three tests do not check.

## Reels of 2026-11-23 to 2026-12-08, watched on 2026-12-08
After the owner's correction ("quand je t'envoie un reel insta tu le regardes plus ? … t'es obligé de le faire, prends
les tools nécessaires"; L097), every reel the owner sent since 11-23 was run through `scripts/watch_reel.py`: yt-dlp
2026.11.23 with no login, faster-whisper "small" on CPU, one frame a second and a contact sheet. The media stay in the
session scratchpad and are not committed. A Haiku critic checked every quote and number against the transcripts and
frames before the commit; quotes keep whisper's spelling, marked [sic].

| Sent | Reel | Account | Before 12-08 | 12-08 |
|---|---|---|---|---|
| 11-23 | Df-njzUqrZn | @trademello | caption only (embed) | watched (Reel 19) |
| 11-23 | DgApQfVO-dy | not shown | nothing (page 429, embed "may be broken or removed") | not obtained: yt-dlp "empty media response", then 429; the embed still says "may be broken, or the post may have been removed" |
| 11-26 | DgL5rhoJnDF | @deltatrendtrading | downloaded and three frames viewed on 11-26; "The speech was not transcribed" (`docs/archive/reflection_20261126_maps.md:9-10`) | transcribed (Reel 20) |
| 12-03 | DgfcswLKMtV | @ayaantrades | caption only (`docs/reviews/yields_20261203.md`, the reel's row) | watched, statements read on screen (Reel 21) |
| 12-04 | Dej18LmTLGY | @wearelossdog | no trace in the repo | watched (Reel 22) |
| 12-04 | DghqrhhBP0B | not known | no trace in the repo | not obtained: HTTP 429 four times (yt-dlp three times, the last at 2026-12-09 03:05 UTC; page fetch once). No further retry: the owner is asked to re-send it or a screen recording |
| 12-08 | DgsK7acNyrf | @bobby_trading_ | caption only | watched (Reel 23) |

### Reel 19: Df-njzUqrZn (@trademello, 2026-11-20, 65.9 s)
- **Speech** (English): a live commentary over an NQ order-flow chart: "large whale buyer right here", "green box
  gotta hold", "trap sellers over here", "we out of there boys", then "comment well below [sic; the caption says
  WHALE] and I'll send you that exact checklist for free", for "the 5 000 members in my free discord".
- **What changed:** nothing. The speech adds no rule, threshold or sample to the 11-23 caption read
  (`research/intake/reels_20261123.md`, grade D: absorption R349, whale versus crowd R211, print size R226, all NULL).

### Reel 20: DgL5rhoJnDF (@deltatrendtrading, QuantPad, 2026-11-26, 94.3 s)
- **Speech:** an announcement. QuantPad serves "low-latency CME data" from "just 30 miles away from the exchange
  matching engine", "down to level 3", with tools described "in natural language", a "liquidity heatmap", alerts on
  "a level with significant resting liquidity", and backtests that ask "how many times has this exact trade setup
  played out in my favor over the past five years on S&P Futures?", from December 1st.
- **What changed:** nothing new. It is the product the owner asked about on 11-26 ("why dont we have maps like
  those ?"), answered in `docs/archive/reflection_20261126_maps.md`. It claims no return.

### Reel 21: DgfcswLKMtV (@ayaantrades, 2026-12-03, 56.9 s)
- **Speech** (English): "I made $65,000 in November alone as a 20-year-old quant trader"; "I am constantly losing
  thousands and making thousands, but I have an edge … because I have a statistical edge"; then the free Discord.
- **On screen** (frames at 1.5, 17 and 21 s, read at full size):
  - "options account · nov 4 to dec 3", Account P&L% "+312.62%". The curve is flat, then one step up, then flat.
  - "P&L Details, Range: 11/04/2026 - 12/03/2026": NVDA cumulative +$28,690.96 (options +$29,868.44, stock
    −$1,177.48); TQQQ +$18,644.82 (options +$19,490.09, stock −$845.27); CRWV −$159.51; QQQ −$667.75.
  - Futures "ALL TRADES": gross P/L $11,427.00, 37 trades, 98 contracts, average trade 1 h 23 min 21 s, 75.68%
    profitable, expectancy $308.84 (37 × 308.84 = 11,427). The headline says "+$11,333": the $94 gap is not
    explained on screen (fees, perhaps).
- **What changed:** on 12-03 I read the caption only, and the statements were on screen. Two names, NVDA and TQQQ,
  make the month, and the account curve is one step. That does not contradict the commenter's single NVDA option
  trade, but the screen gives no trade count per name. It is what a bet looks like, not a daily average.
  - The caption's "+$46,333 realized" is the whole Realized column, stock included
    (18,644.82 + 28,690.96 − 159.51 − 842.80 = 46,333.47); the options alone made 29,868.44 + 19,490.09 = 49,358.53.
  - The speech's "$65,000" does not match the screen: 46,333 realized plus the futures' 11,333 is 57,666.
  - The yield table's reading stands, now backed by the statements: a month of +312% is about +7% a day over 21
    trading days (assumed there), a leveraged bet.

### Reel 22: Dej18LmTLGY (@wearelossdog, Tom Sosnoff, 2026-10-16, 149.9 s)
- **Who:** the caption names @thetomsosnoff; whisper heard "I'm Tom Salsa" [sic].
- **Speech** (English): "nearly two thirds of my returns have come from just three strategies". Number one, "the
  simple naked short put": "A naked out-of-the-money short put is a pure long delta position. It has limited
  profitability and unlimited risk";
  "We generally aim to sell around the 25 delta put, which is just outside the expected move and has over a 75%
  chance of success"; "The buying power requirement is approximately 20% of the underlying short strike price, and
  the ideal duration is 45 DTE"; "the market's positive drift also works in my favor"; best "when you believe a stock
  is cheap and its implied volatility is high … measured by IVR". The other two strategies are not in the clip.
- **What changed:** a lead. The payer is insurance: put buyers pay a premium over the losses they insure. The lab
  sold crypto volatility once, as weekly at-the-money straddles hedged in delta (R409, R410). The gross was +44.0 and
  +40.8 bp a week, and costs killed it. Sosnoff's form is 45 days to expiry and out of the money, held as a long-delta
  position: at one position at a time that is about 8 cycles a year against 52, so about six times fewer trades, and
  no hedge if the design keeps none. It is a rung R409 never climbed, registered as O8 in
  `docs/reviews/open_questions.md`. Against it: the premium itself shrank (R411: BTC's DVOL over the next 30 days'
  realized vol fell to +0.7 points in 2026), and the options family has passed 0 of 14 decided tests here
  (`scripts/base_rates.py`). The reel is an index; the sources come first.

### Reel 23: DgsK7acNyrf (@bobby_trading_, Bobby Carottes, 2026-12-08, 66.9 s; French)
- **Setting:** an interview at a trading fair, before a booth whose banner reads "CFD/Forex", "Futures/Options",
  "Actions" (contact sheet, frames from 8 s on). Title card: "La réalité des gains en trading pro avec un bot de
  trading". The guest's name card is half hidden: "GILLES SANTAC…", "CONCEPTEU…". An inset speaker reacts
  ("Parfait", "Excellent", "C'est un 20 sur 20").
- **Speech** (French, language probability 1.00):
  - question (0-5 s): "Un beau bot de trading ça prend combien ? C'est 1 % ? C'est 0,5 % ? 0,2 % par jour ?";
  - 6.5-11 s: "vous n'avez aucun bot de trading qui peut vous garantir une performance par jour";
  - 13-25 s: "un bot de trading unique ne peut pas être suffisant lui-même … une stratégie de trading qui peut être
    adaptée à une phase de marché. Volatile peut [sic] volatile, la hausse, la baisse";
  - 29-41 s: "avoir plusieurs bots de trading … Pour pouvoir cacter [sic] plusieurs types de marché. Marché baissier,
    marché volatile, peu volatile, du breakout, du contrariant, de la tendance";
  - 42-55 s: "quand vous avez plusieurs bots de trading qui sont équilibrés en termes de risques, vous pouvez espérer
    développer une performance globale";
  - 56.5-62.5 s: "Faire 10-15% tous les ans … vous faites partie des 10% des meilleurs traders".
- **On the lab's scale:** 10-15% a year is 2.7-4.1 bp a day (0.55-0.82 € a day on 2,000 €), against cash at 1.13 bp
  and the stake's break-even at 1.52 bp (`docs/reviews/yields_20261203.md`).
- **What changed:** the owner's reading ("plusieurs strat et ducoup bot en parallèle") matches the speech. The lab's
  answer is in `docs/STRATEGY_BOOK.md` §0. The guest diversifies across price regimes (breakout,
  contrarian, trend). Rules of that kind sit in the lab's charts family, which passed 0 of 20 decided tests, against
  carry's 16 of 29 (`scripts/base_rates.py`, 2026-12-08). So the parallel books worth running are different payers
  on different venues, balanced by risk: the guest's rule, applied to payers rather than to chart regimes.

## Reels of 2026-12-12 and 2026-12-13, watched on 2026-12-14 (`scripts/watch_reel.py`; frames and speech)

### Reel 24: Dg3BPTrIBK9 (@blocks_tv, BlocksTV, 2026-12-12, 144.1 s; French)
- **Speech** (French, language probability 0.99; full transcript at the end of this reel's section): long one BTC
  spot, short the same size on Hyperliquid's perp, "neutre sur le marché" and paid hourly (24.6-40.0 s); the fee "peut
  même être négatif mais du coup 80% du temps ça c'est pour moi" (55.9-66.6 s); then a loop on Aave: ETH as
  collateral, borrow USDC, buy ETH, redeposit, stake the ETH to cover the borrow, for "entre 15 et 30% de rendement
  nul et du coup sans risque directionnel, sans risque de marché, le seul risque est structurel, c'est si AVE se fait
  raquer ou hyper liquide" (118.5-133.3 s; whisper's spelling: "AVE" is Aave, "raquer" is hacker). At 50.7-61.0 s he
  says the fee is "0,13% par heure"; Hyperliquid's base rate is 0.00125% an hour (its funding page, read 2026-12-14;
  the caption has it right).
- **Measured** (held data, cut before 2026-11-18; every number re-derived by one script, output and script in
  `docs/reviews/proofs_20261214/reels_check.txt`):
  - Hyperliquid funding, %/yr: BTC 24.14 (2024), 10.63 (2025), 5.64 (2026); ETH 22.05, 8.53, 5.87. Negative hours in
    2026: BTC 19.85%, ETH 18.21%, so the short side collected in about 80% of hours, as he says. BTC's worst month
    −0.85%/yr (2026-04).
  - His plain trade, always held, was not measured as a book. Arithmetic on the funding above: with the spot and a 10%
    margin on the short (assumed; capital 1.1 times the notional), BTC's 2026 funding gives 5.64/1.1 = 5.1%/yr on capital
    before costs, about 1.4 bp a day, against cash at 4.13% (1.13 bp). The lab's nearest book, R445
    (`experiments/hlspot_pm_v1/FINDINGS.md:36`), is not his trade: it enters at a trailing 7-day funding of 10%/yr and exits under 5% (`registry/rounds.csv:231`), trades 10.8
    times its capital a year (costs −2.85%/yr) on two pairs chosen after R444 showed their returns, and earned
    +4.15%/yr in 2026 against its 4.0% hurdle.
  - Ethena's sUSDe, the professional unlevered version of the same trade (staked collateral, short perps): 17.47%
    (2024), 6.52% (2025), 4.23% (2026, to 11-12) (`experiments/carryhurdle_v1/raw/`, DefiLlama apyBase by year).
  - Aave v3 USDC supply rate: 7.17% (2024), 4.12% (2025), 3.45% (2026); the borrow rate is higher and not held.
  - The loop's tails on held HL daily candles: days from which ETH rose 25% or more within 3 days, a warning level: 2
    in 2025, 2 in 2026. Days with a rise of 33% or more, near where a 3x short with no top-up is liquidated: 2 in 2025,
    1 in 2026. Days from
    which it fell 20% or more within 3 days: 13 in 2025, 5 in 2026; that is near the Aave side's liquidation if the
    loop runs at an LTV near 0.8 against a liquidation threshold near 0.83 (both assumed, not read on Aave's page).
- **Arithmetic, assumed inputs named:** at 2026's ETH funding (5.87%), staking 2.8% (assumed), a USDC borrow of 4.5%
  (assumed, above the measured 3.45% supply), three times looped and the short at 3x, the gross is (3 × 8.67 − 2 × 4.5)
  / 2 = 8.5%/yr on capital, about 2.3 bp a day, before fees, top-ups and liquidations. "15-30%" needs funding above
  about 10.2% a year, between 2025's 8.53% (the formula gives 12.5%) and 2024's 22.05%.
  Leverage multiplies a spread of about 4 points between carry and borrow, and two liquidation edges at once.
- **What changed:** two open questions (`docs/reviews/open_questions.md`): AL1, the loop as he runs it, and AL2, any
  borrow-financed carry and its reverse (owner 2026-12-14). The decisive observation for both is a borrow-rate history.
- **Transcript** (faster-whisper `small`, as returned; its spelling errors kept):

```text
language=fr p=0.99
[  0.0-  5.3] Donc en gros je ferme les funding rates, donc en gros c'est comme si t'as ton marché spot,
[  5.3- 10.2] t'as ton marché futures, là ton BTC a 100K, là il est à 101 sur le marché futures parce
[ 10.2- 12.9] que t'as plus de pression, enfin t'as plus de mecs qui longent, donc il y a l'écart
[ 12.9- 16.4] de prix qui est mauvais pour les plateformes, donc les plateformes mettent en place un frais
[ 16.4- 20.2] sur les marchés futures, les longues vont payer des frais aux gens qui shortent.
[ 20.2- 23.6] Donc quand toi tu shortes, tu vas te toucher un frais, toutes les 6 ou 8 heures ça
[ 23.6- 24.6] dépend des plateformes.
[ 24.6- 28.6] Donc en gros moi c'est comme si je prenais un BTC ici à 100K en spot et que
[ 28.6- 33.2] je shortais pour l'équivalent d'un BTC en size, donc en gros je suis neutre sur le marché
[ 33.2- 37.5] mais vu que je maintiens ma position short, je gagne des frais, et ça je le fais du coup
[ 37.5- 40.0] sur hyper liquide, ce qui me permet d'être payé toutes les heures, parce que sur les
[ 40.0- 41.0] plateformes décentres et légers.
[ 41.0- 45.0] Je shorte sur hyper liquide et t'achète sur un sexe à côté ou t'achète quand même
[ 45.0- 46.0] dans le frais.
[ 46.0- 50.7] En gros je vais plus loin que ça parce que quand tu vas faire ça, tu vas toucher
[ 50.7- 55.9] juste l'arbitrage, donc il est très léger, parce que les frais ça va être du 0,13%
[ 55.9- 61.0] par heure voire 0,030 quand le marché est très haussier, ou il peut même être négatif
[ 61.0- 66.6] mais du coup 80% du temps ça c'est pour moi quoi, c'est pour les shortes, et du coup
[ 66.6- 70.2] ce que je fais c'est que je peux me permettre de boucler mes positions, donc en gros je crée
[ 70.2- 75.7] de la dette avec, par exemple j'ai un ETH que je vais poser sur AVE, un collatéral
[ 75.7- 80.0] ce qui va me permettre d'avoir une capacité d'emprunt, je vais emprunter l'USDC que
[ 80.0- 84.5] je retire, je l'envoie sur un échange centralisé, j'achète de l'Ethereum avec
[ 84.6- 89.6] cet Ethereum là, je le redépose sur AVE, ce qui va agrocier ma capacité d'emprunt,
[ 89.6- 93.9] ce qui me permet de réemprunter un peu l'USDC, de le retirer, de l'envoyer sur un sexe,
[ 93.9- 97.6] de racheter de l'Ethereum et de le redéposer, donc en gros je crée une boule comme ça
[ 97.6-102.2] où je vais gagner des intérêts sur de l'argent qui de base ne m'appartient pas
[102.2-106.6] et ces Ethereum là, je vais les stacker aussi, ce qui me permet de neutraliser
[106.6-110.2] mon coût d'emprunt, parce que quand tu empruntes des USDC ça va te coûter
[110.2-115.2] entre 3 et 4% d'intérêts, sauf que si je stack mon Ethereum que je pose en collatéral,
[115.2-118.5] en fait ça va se neutraliser, donc en gros je optimise comme ça et là je vais aller
[118.5-124.1] chercher entre 15 et 30% de rendement nul et du coup sans risque directionnel,
[124.1-128.0] sans risque de marché, le seul risque est structurel, c'est si AVE se fait raquer
[128.0-133.3] ou hyper liquide, il y a un problème, donc quand tu commences à avoir un peu
[133.3-137.0] de cash flow et faire ça, tu dis pourquoi prendre la peine de risquer
[137.0-140.6] sur des altes, des trucs comme ça. Tu veux apprendre des nouvelles choses sur la crypto,
[140.6-143.8] c'est sur blogs que ça se passe et c'est juste ici pour s'abonner.
```

- **Critic** (Haiku, 2026-12-14): 2 blocking items (R445 is a gated, churning book, not his trade; a 25% rise is not a
  3x short's liquidation) and 8 minor ones, applied above; a second pass found 5 minor ones, applied.

### Reel 25: Dg4REiGqt8T (@chatgpt_llm, 2026-12-13, 27.3 s; no speech: whisper returns noise, language "nn")
- **Frames:** an LSTM (32 cells, 4,385 parameters) trained on 2011-2022 US market prices, tested on 961 days to
  2026-10. R² 0.998 on the price level; "P_copy(t+1) = P(t) → R² = 0.998"; mean |P_AI(t+1) − P(t)| = 0.61 against
  |P_AI(t+1) − P(t+1)| = 3.89; up/down correct "AI 54%, always ↑ 55%"; "R² of daily change = −1%"; the slide's last
  line: P(t+1) = P(t) + ε.
- **Measured on our data** (HL BTC daily closes, 2023-01-01..2026-11-17, 1,417 days): copying yesterday's close gives
  R² 0.9965 on the price level; a zero-return forecast gives R² −0.0016 on daily returns; 50.4% of days are up.
- **What changed:** nothing. The lab judges a forecast on returns, net of costs, out of sample (R531's ML overlay), and
  the pattern families passed 0-15% of decided tests.

## Reel of 2026-12-15, watched the same day
### Reel 26: Dg2dT7dAQem (@profitprotrading, ProfitPro, 2026-12-12, 16.8 s; no speech)
- **How it was watched.** yt-dlp got HTTP 429, so I opened the reel in the patchright browser with no login. The
  page's resource list held the DASH tracks: the q90 video, about 0.9 Mbit/s, and the m78 audio. I took both from
  the CDN with curl, joined them with ffmpeg, and took one frame a second. The audio is music: whisper "small"
  returns one Korean line asking to subscribe, a known hallucination on music.
- **Caption:** "One of the strongest orderflow concepts! #orderflow #trading #trade" (11K likes, 98 comments).
- **Frames:**
  - The banner: "Key Levels + Absorption is all you need".
  - A liquidity heatmap marked "LIQUIDITY WALL", and a candle chart marked "ABSORPTION AT HVN", near 26,175-26,185.
  - A short of one contract (on-screen "-1") from 26,154.25, with a stop and a target on the chart. The PnL label
    climbs 60, 775, 985, 1,145, 1,110, 1,545, 1,670. The last frame shows 26,063.50.
  - The instrument is not named on screen: one NQ E-mini contract is my inference from the price scale.
    - At $20 a point, 1,670 is 83.5 points.
    - The visible gap to the last frame is about 91 points ($1,815), so the label was not read at the final price.
- **The claim:** a fade at a high-volume node where a large resting order absorbs aggressive buying. One trade is
  shown, with no losers, no count and no costs.
- **What the lab has measured (crypto only):**
  - R349 (M306), absorption on 1-minute bars of BTC, ETH and SOL. The "book" read, trading against the absorbed
    side, grosses +0.25 to +0.73 bp a trade in discovery and +0.04 to +0.29 in validation. In validation's second
    half it is −0.30 to +0.48. Winners are 49.95-51.4%, over 29-71 trades a day
    (`experiments/minflow_v1/results/variants.csv`, rows absorb_book_h5/h15/h60, every window). NULL.
  - R290: value-area re-entry, opening-range breaks, VWAP bands and the naked prior POC, from 3 real session anchors
    against 8 placebo clocks. NULL (anchor p 0.36). HVN and LVN were in the owner's term list
    (`experiments/auction_v1/PREREG.md`), not among the tested rules.
  - R386: 303,520 seconds-to-minutes tape cells.
    - 0 candidates (family-wise p 0.87).
    - The count test read SIGNAL, not decisive: 1,218 cells against a placebo mean of 558. 83% of those cells fade
      extreme taker flow or returns at 3-15 minutes, the area R349 read.
  - R534: per-second order-flow imbalance predicts the next second (t 17-61). After the top decile, the decided
    Binance rows move +0.18 and +0.21 bp (+0.13 to +0.44 over all eight series), against a 5 bp taker fee (assumed)
    (`experiments/hft_ofi_v1/FINDINGS.md`, correction of 11-30).
    - Its verdict: leaning closed for a retail taker at one second; a maker design is open.
    - The registry row still reads REGISTERED/PENDING.
  - Reels 19 and 20 (NQ order flow, QuantPad) added nothing.
- **The rung not climbed:** CME at CME cost.
  - A micro contract's round trip is about 0.4-0.8 bp of notional with commission and a tick, assumed and not read
    on a broker page. That is about a tenth of crypto's taker cost.
  - A gross like crypto's (−0.3 to +0.7 bp) would net between about −1.1 and +0.3 bp at that assumed cost.
  - The book version (a wall plus refills at the level) needs top-of-book or depth data.
  - Databento quotes, read 2026-12-15 with its free cost call through `scripts/fetch_databento.py`'s `quote()`
    (run, output not saved; nothing fetched): NQ one week $5.05 trades, $8.41
    top of book; four weeks $16.5 trades, $27.5 top of book, $128 ten levels.
  - The family base rates are flow 7% and micro 14% of decided tests (`scripts/base_rates.py`).
- **What changed:** nothing in the lab's rules. The fetch is the owner's decision, because it spends money.
- **Tested the same day (R558, after the owner's yes at 21:50):** one week of NQ top of book (5.97 $), frozen rule,
  run once ([FINDINGS](../experiments/nq_absorb_v1/FINDINGS.md)). WEAK: the 15-minute fade netted +3.70 bp a trade
  at MNQ costs (t 2.12, under the 2.24 bar; 1.51 with errors clustered by day), 75% of it on one day (12-04),
  carried by fading absorbed sellers; nothing at 1 minute. Only 7 of 72 events sat at a volume-profile node, so "at key levels" is not measured. The
  reel's size is not rejected. A confirmation on unseen weeks is the next step and needs the owner's yes.
- **Confirmed? No (R559, 2026-12-16, owner's yes; [FINDINGS](../experiments/nq_absorb_conf_v1/FINDINGS.md)):** on nine unseen 2026 weeks the same frozen rule nets −0.69 bp a trade at 15 minutes (n 698, day-clustered t −1.46), with a gross of −0.22 bp; at a volume-profile node +0.22 bp (n 76). NULL. The split-sample optimisation of 54 configurations fails on its validation weeks.
- **The older reel DghqrhhBP0B (12-04)** was tried once more in the same browser. It redirected to the login page
  with `is_from_rle` (a rate limit), and the redirect names the account @titansoftomorrowpodcast. No login is used,
  and it was not retried.

## Video of 2026-12-17, watched the same day
### Reel 27: TikTok vm.tiktok.com/ZGd4cbnRS (ThatOneQuant, @thatonequant, posted 2026-12-16, 96 s; English)
- **How it was watched.** `scripts/watch_reel.py` (yt-dlp with no login, faster-whisper "small", one frame a second).
  The media stayed in the session scratchpad, which a container change has since removed.
- **Caption:** "How I Trade Statistical Arbitrage #trading #futures #quant #futurestrading #orderflow" (4,887 likes,
  83 comments).
- **Speech** (whisper, language en, p 1.00; "enqueue" and "yes" are whisper's NQ and ES):
  > [0.0] So I'm going to be showing you a really powerful quantitative strategy that you've likely never seen before,
  > which is backed by these papers… [11.5] this is my terminal specifically built for statistical arbitrage. And this
  > one's the residual version variant… [20.5] I've got ES on the left, NQ on the right, and 10-year treasury futures
  > down here… [28.4] every five minutes, my model takes the movement of ES and treasuries and estimates where NQ
  > should be trading… [35.9] NQ just closed five basis points below my estimate. And if you look at the path, ES
  > moved first… [44.8] looking at the previous 663 observations, this gap is actually larger than 93% of them…
  > [54.4] depth Q's negative, meaning it agrees with the direction of the gap just barely… incorporating depth is
  > actually reducing my model's error… [65.0] all three conditions are now met… [69.0] my calculated hedge ratio is
  > 1.89 ES… [76.1] we got 265 before commissions… I lost $360 on NQ, yet I made 625 shorting ES… [91.5] It doesn't
  > matter which one moves, as long as the gap closes.
- **Frames:**
  - **The papers (0:05):** price impact of order book events; cross-asset market order flow, liquidity and price
    discovery; passive market impact; signature decomposition for pair trading; Treasury and order flow imbalance
    with macroeconomic news; detecting lead-lag relationships in stock returns; calibration of passive impact with a
    queue-reactive model.
  - **The model:** "move = 10,000 × ln(price now ÷ price 5 min ago)"; "should be = 1.306 × ES − 0.085 × ZN"; "gap = NQ
    − (1.306 ES − 0.085 ZN)"; "rank = 1 + 0.9 × (663 − 1) = 596.8; P90 = |gap| at that rank = 4.45 bp; 618 ÷ 663 =
    93%".
  - **The path:** a signed area "A = ½ Σ (x_i y_(i+1) − y_i x_(i+1))" = −0.07 bp² (Guo et al. 2025; Cartea, Cucuringu
    and Jin, 2026).
  - **Depth:** "H = Σ s v q + q0 − Σ s v"; "Q = (1.59 × 963 − 3.36 × 1,177) × 10⁻⁵ = −0.024 bp"; "gap × Q = −5.00 ×
    −0.024 = +0.12" (Hafsi, Lillo and Szymanski, 2026); model error 4.012 without depth, 3.987 with it.
  - **The trade:** checks "big enough 5.00 ≥ 4.45", "same direction", "smaller error"; hedge "β × NQ × $20 ÷ (ES ×
    $50) = 1.306 × $500,613 ÷ $345,344" = 1.89; long 1 NQ, short 2 ES; "paper trade, before commissions";
    NQ 1 × (25,013 − 25,031) × 20 = −360; ES −2 × (6,900.50 − 6,906.75) × 50 = +625; "closed 1 − 0.465 ÷ 5.003 = 90.7%".
- **The claim:** one paper trade, with no count, no losers and no costs.
- **What the lab had:**
  - lead-lag 0 passes, all on crypto (`docs/EDGE_MAP.md:345`);
  - PCA residual reversion NULL (R287);
  - no residual test between CME index futures;
  - the NQ spread measured in R558.
- **What changed:**
  - R564 drafted (`experiments/idx_residual_v1`): runner, 19 tests, mutation 21 of 21, PREREG draft, power run.
  - The field read so far: on the E-mini, price-flow shocks "dissipate almost entirely within a second" (Takahashi
    2025, arXiv 2508.06788, abstract and section 5.3).
  - The data are one-minute bars of ES, NQ and ZN. 2026 is quoted at 3.38 USD and 2022-2026 at 18.59 USD (Databento,
    2026-12-17). Buying either waits for the owner's yes, and their key, lost with the container.

## Videos of 2026-12-22, watched the same day
### Reel 28: Instagram DhK2q_KBr7y (ThatOneQuant, @thatonequant, posted 2026-12-19, 81 s; English)
- **How it was watched.** yt-dlp got HTTP 429, so I opened the public page once in the browser (no login), then speech
  by faster-whisper "small" and one frame a second. The media stay in the session scratchpad.
- **Caption:** "The Odds Hidden in Option Prices" (1,962 likes, 19 comments).
- **Speech:**
  > [00:00] What you're currently looking at is how $10 turned into $90 in one day… [00:05] It's the odds of where the
  > S&P will finish that day based on option prices and math the New York Fed has used… [00:41] you can get that number
  > from just two puts… [00:46] You subtract them and divide by the 5 points between them, which gives the 2%…
  > [00:54] at $10.30 you buy this one, sell that one, and you're in for $10… [01:01] Then the White House says tariffs
  > start tomorrow and ES falls apart… [01:09] by $355 you could sell that for $90. [01:12] But now here's the catch.
  > [01:14] By the charts own odds that $10 goes to 0 97 times out of $100.
- **Frames:** put spread 6,070 / 6,065; quotes 0.75 x 0.85 and 0.65 x 0.75; mid 0.80 − 0.70 = 0.10 points, ÷ 5 = 2.0%;
  "Cost at quotes" (0.85 − 0.65) × $50 = $10; "Pays up to $250"; at 15:55 (5.30 − 3.50) × $50 = $90; Malz (2014), New
  York Fed Staff Report 677; ∂²C/∂K² = f(K, t).
- **The arithmetic, from its own frames:**
  - The odds formula is right (a put spread divided by its width is the chance of finishing below it, before
    discounting and risk premium).
  - At mid the spread is worth 0.10 × $50 = **$5**. It is bought for **$10**. At the chart's own odds, the buyer loses
    half of the stake on average, before fees.
  - Held to the close, it must pay its full $250 on 4% of days to break even. The chart gives 2%.
- **The claim:** one winning day, picked after the fact, with no count of the losing days.
- **What the field measured:** average returns of same-day out-of-the-money S&P puts are negative and significant,
  2012-2025 (Almeida, Freire & Hizmeri, May 2025 draft, §4.1 and Figure 5, read on the page).
- **What changed:** question OT1 in the register, P 0.04. It is a positive-skew candidate, so it stays listed.

### Video 29: YouTube 3V-3dNdPLD0 (channel dragiç, 2026-11-27, 58 min 52 s; English, French speaker)
- **What it is:** "Ex-ShinyHunters Hacker Sezyo on How the Group Really Worked, 2019-2026", a talk and Q&A by a former
  member, convicted in the United States. Security, not trading. Whole talk transcribed; no method is copied here.
- **What it says that concerns this repo and the owner's accounts:**
  - The group's main route was secrets left in code repositories, `.env` files and old commits (07:16-09:11).
  - Later routes: passwords stolen by malware and reused where there was no second factor (22:00-22:58), phone calls to
    staff (25:05), and over-broad app authorizations (26:26-26:58).
  - His advice to targets: watch for leaked credentials, strong second factor, a network allowlist (41:16-42:18). SMS
    codes are weak: he describes SIM swaps by insiders and a compromised SMS provider (42:44-43:22).
- **What I checked the same day:** this repository is **public**. A scan for key formats (AWS, GitHub, Anthropic, OpenAI,
  Google, Slack, Databento, private keys) found none in the tracked files of the working branch or of the agents'
  branches. GitHub's secret scanning and push protection are on. **Not checked:** the full history (this clone is
  shallow).
- **What changed:** the security steps before stake 1 (R510): app-based or hardware second factor on Kraken, never SMS; a
  withdrawal-address allowlist; no exchange key in the repo or in any agent's environment.

### Account 30: Instagram @ipsstrategiccapital (Dominick Paoloni, Denver; IPS Strategic Capital), looked at whole on 2026-12-22
**The ideas are sound and well taught. His own public fund, which applies them, earned less than half of the index over ten years, and since 2014
none of the free indices of these option hedges beat a plain mix of shares and cash of the same risk. No edge to copy.**
- **How it was seen.** The profile (110 posts) asks for a login, which I did not force. A search engine gave four public reels, watched with speech and
  frames: DhO4Xa9h6Y3, Dgq1DNmhJqx, DgB5ikxiZCC, Dfn1X4rGo08. The same person's YouTube channel has 200 open videos (about 22 hours); I read the
  transcripts of five, chosen by title: O9Sy4CiR_50, d06X3uzszKg, iGOK8BCKPPg, YXEA1G32Ok0, hDG_2MiJo7w. Then his white papers and the fund's filings.
- **What he says:**
  > (Dgq1DNmhJqx, 00:15) "there's three things that affect the price of an option. Delta… the DTE… the volatility… the unknown is volatility and that
  > really drives the cost of options."
  > (Dfn1X4rGo08, 00:21) "that's why most people sell options and don't buy options. The problem with selling options is you have risk, right? You
  > have tail risk."
- **His trades:** a put ratio spread, 1 bought for 1.5 sold ("I would get paid to put on protection"); a VIX call ratio spread as a free hedge, which
  loses past its hump; rolling from 45 to 30 days; no outright puts, which he prices at about 7.2% for 160 days. A free hedge means a tail sold elsewhere.
- **His white paper on VIX calls** (2016) is measured from January 2008 to December 2013 only, the years that hold the crash it hedges.
- **His fund, IPSAX,** from the firm's own filings (prospectus of June 2026, semi-annual report to August 2026):

| | IPSAX | S&P 500 with dividends |
|---|---|---|
| 10 years to August 2026, a year | 5.99% | 15.37% |
| One year to August 2026 | 3.12% | 20.38% |
| 2022 | −15.97% | −18.11% |

  - It moves about 0.63 for 1 of the market. A mix of shares and T-bills with that risk made about 10.6% a year in 2017-2025, before any fee; the
    fund made 7.1% after 1.5 to 1.8% of yearly costs. Nine yearly points, so t is only −1.6. It also held China, gold and silver.
  - Its February 2026 holdings are bought calls worth 215.8 M$ of notional for 52.5 M$ of assets: a leveraged bet on moves, not only a hedge.
- **M582, the same ideas as free indices** (`scripts/measure_option_benchmarks.py`; Cboe's own series, January 2014 to September 2026, 153 months;
  alpha a year against the mix of the S&P 500 and T-bills with the same beta):

| Index | What it does | Alpha a year (t) |
|---|---|---|
| PPUT, PPUT3M | shares + bought puts | −0.43% (−0.2), +0.18% (0.1) |
| CLL, CLLZ | shares + puts paid by sold calls | +0.07% (0.0), −0.91% (−1.1) |
| VXTH | shares + VIX calls | +4.06% (0.4), all from March 2020: without that month it makes 7.79% a year against 8.94% for the mix |
| PUT, BXM, CNDR | sellers of puts, calls, condors | −0.40%, −1.24%, −1.17% |
| WPUT | seller of weekly puts | −4.60% (−2.9), one of about 48 cells, not significant after counting |

  - From 1986 to 2007 the sellers were paid (BXMD +2.36%, CNDR +3.80%, BFLY +4.36%, t 2.1 to 3.2). Since 2014 neither side of the insurance is.
- **What it changes:** one honest shape for "small losses, big gains": keep the capital in T-bills and spend only its interest on bets whose loss is
  capped. On 2,000 € that is about 88 € a year. It limits the loss; it does not create an edge.

### Reel 31: TikTok @orderflow.sniper, "Cheat code", posted 2026-12-15 (https://vm.tiktok.com/ZGdVLFeXQ/), 11 s, music only
- **On screen,** read frame by frame (no speech; the transcriber's one line, "Thank you for watching!", is a known artefact on music): banner "POV:
  orderflow opened your eyes"; a candle chart with an order-book profile, a footprint chart and a depth heatmap of the Nasdaq-100 future (inferred
  from the price, and confirmed by the gain: 145.75 points × 20 $ = 2,915 $). About 216,900 views, 16,100 likes.
- **The trade:** the price falls from about 26,650 through a zone where buy orders were waiting ("PRICE COLLECTS LIQUIDITY", a sell of 453 contracts
  marked), comes back above it, and one contract is bought at 26,664. The account shows −90 $, −160 $, then +2,915 $ at 26,809.75, with the target at 26,826.50.
- **What it does not show:** a losing trade, how many were taken, the stop, the fees. One contract is worth about 533,000 $: the same move on the smallest
  contract (a tenth) is 292 $. One winner chosen after the fact says nothing about the rule.
- **What the lab measured on the same idea.** Buying where large sales are absorbed, on the Nasdaq future: +3.70 bp a trade on the first week (R558, WEAK), then
  **−0.69 bp a trade, costs paid, on 698 trades of nine weeks never seen (R559, NULL)**. Round levels: −0.41 bp on 6,752 trades (R562, NULL). Absorption on crypto (R349) and
  ICT levels (R246): NULL.
- **Not tested:** the exact version of the video, a visible wall swept then taken back, judged as small losses against rare big gains (rule 17). It
  needs the full order book, which the lab does not hold (a paid file, the owner's decision). Row SWEEP1 of the register.

### Reel 32: TikTok @absorrbb, "Daytrading Tier List", a picture (https://vm.tiktok.com/ZGdV2AyGr/), about 4,800 likes; sent 2026-12-24
- **What it shows,** best to worst: 1 quantitative alpha and high-frequency models; 2 institutional options flow; 3 volatility and derivatives arbitrage; 4 market microstructure and liquidity; 5 order flow and
  auction theory; 6 systematic momentum (its picture: the opening-range breakout); 7 retail technical strategies (its picture: the fair value gap). No figure, no rule, no cost.
- **The picture chosen for the first rank is titled "Cumulative Returns Without Cost".** It is figure 4 of Hong-Gi Shin, Sukhyun Jeong, Eui-Yeon Kim, Sungho Hong, Young-Jin Cho, Yong-Hoon Choi, 2024, "Synergistic Formulaic Alpha Generation for Quantitative
  Trading based on Reinforcement Learning" ([arXiv 2401.02710](https://arxiv.org/abs/2401.02710)), same axis, same legend, same curves: 50 Chinese shares held at least 20 days, 2020-2021, no cost counted. It is neither day trading nor high frequency.
- **An interest to know:** another post of the account advertises an options-flow platform with a discount code; options flow is its second rank.
- **What the lab measured at each rank:**

| Rank | The lab's figure | Where |
|---|---|---|
| 1 | 21 minute signals relearned daily, five coins, cost of a venue without fees: +4.46 bp a day since 2024 (t 1.4 above cash), −0.65 since July 2025 | R589 |
| 2 | dealer gamma and signed option flow: seven tests, no pass | R292, R295, R296, R416, R538-R540, `methods/gex.md` |
| 3 | weekly straddle sold on BTC and hedged every hour: +44 bp a week before costs (t 4.7), −12 after; 69% of the cost is the hedge | R409 |
| 4 | an order resting at the best price: −1.9 bp a fill before any fee | R700 |
| 5 | auction levels: no better than random hours; absorption on the Nasdaq future: −0.69 bp a trade on 698 trades | R290, R559 |
| 6 | the published same-day trend: −3.3 bp a day after its paper | R572 |
| 7 | fair value gaps, order blocks and other price levels: no net gain in any test | R186, R187, R246, R249, R306 |

- **What it changes:** the order of the ranks is about right for what large firms do, and says nothing about what is left for 2,000 €. Rank 3 is the only one with a large gain before costs that costs alone killed: VOL1 of the register.

### Reel 33: TikTok @aleks_rosme, "Option Greeks Explained and Simplified", 2026-12-24, 45 s (https://vm.tiktok.com/ZGdV2gn6b/); English speech transcribed, frames looked at
- **Says:** learn the Greeks before using gamma exposure. Theta is time, vega volatility, rho interest rates, delta the option's change for one dollar of the share; then gamma, vanna (delta when volatility moves), charm (delta when time passes). "In order to maximize
  your performance, you should understand and utilize all of the option Greeks." It ends on his longer video (16:31).
- **Right:** the definitions, and the table shown on screen (first, second and third order). **Not shown:** a rule, a figure, a trade. The longer video asks for a login here: not watched.
- **What the Greeks do for a gain:** they are derivatives of one price formula. They say what a position earns or loses when the price, volatility or time moves, and what to hedge; they do not say where the price goes. The one place where they make a rule is
  the seller's daily account: theta received against ½ × gamma × (move)², which is implied against realised volatility. That is rank 3 above.

### Reel 34: Instagram @michael.grxc (Michael Schouten, "Algo trader"), 2026-12-28, 64 s (https://www.instagram.com/reel/Dhfb7CAh6vh/); English speech transcribed, caption read, frames looked at
Sent by the owner on 2026-12-29. A first try met Instagram's login page; the same tool passed five minutes later, without an account.
- **What it says.** He runs 13 AI agents for his research and each is banned from something, because "an AI that can see the results will quietly bend the rules until the past looks perfect". The researcher never sees a backtest result; the recipe writer reads papers only and never sees the last 30% of the data; the developer may not pick settings from the results or touch a test; the tester cannot write a file; the risk manager alone opens the locked data, once, and cannot change the code; the reviewer only reads; the MetaTrader agent never touches a live terminal. Putting real money is his own click.
- **What the frames show.** One breakout rule on daily gold, 2018-2024: 300 settings tried, the best has a Sharpe of 0.93; the same rule with other settings shows 0.05, 0.29 and 0.88. 30 variants on the past: best 0.83. "looks 0 / 1" on the sealed 30%, never its result. The ban is written in `.claude/settings.json`, `permissions.deny`, `Read(sealed/**)`.
- **What it does not say.** No gain, no live account, no result on the locked part. The end asks for a comment in exchange for the "blueprint", which was not asked for.
- **Beside the lab.** Already here: a page frozen before the read, one look, windows kept closed, a reader who cannot write, the owner alone places money. Missing here: the ban was held by memory. On 28 December four reserved coins were read by mistake (L178). Taken from the reel: [lab/sealed.py](../lab/sealed.py) refuses the reserved names of a venue before any price is asked.

### Reel 35: Instagram @thatonequant (ThatOneQuant), "How Market Makers Actually Make Money", 2026-12-30, 84 s (https://www.instagram.com/reel/Dhk7IXBB1Jh/); English speech transcribed, caption and comments read, 84 frames looked at
Sent by the owner on 2026-12-31. The first tries were refused (too many requests); one new try after a pause passed, without an account.
- **What it says.** Whoever waits on both sides of the S&P 500 future earns the gap, 12.50 dollars a contract; added up over 123 days of 2025, buyers and sellers in a hurry paid 993 million dollars. Measured again one second later, all of it is gone: the price moves against the one who waited. The money is in who trades: small orders leave something, large ones take it back.
- **What the frames show.** `kept = sum(side*(price - mid(t+wait))*size*50)`: with `wait` = 1 second, −10,499,544 dollars over the 123 days. By size of the trade, for one contract one second later: 1 contract +1.23 dollars, 2 +0.47, 3 to 5 +0.05, 6 to 20 −0.48, 21 and more −1.12. One-contract trades leave 29.4 million dollars in six months, before fees. The final screen is marked "FICTIONAL SCREEN".
- **The study behind it, read:** Baron, Brogaard and Kirilenko, 2012, "The Trading Profits of High Frequency Traders" ([draft](https://conference.nber.org/conf_papers/f64712/f64712.pdf) of November 2012; August 2010, table 3, panel C, a contract, one minute at most). The two figures quoted are exact: fast firms that wait earn +5.05 dollars from small traders and −0.62 from institutions.
- **What the reel leaves out, in the same table.** Against everybody together those who wait keep **0.08 dollar** a contract; the fast firms that *take* keep 2.04, a good part of it from those who wait; the ordinary market makers lose 0.97. A day: 2,461 dollars for a fast firm that waits, 45,267 for one that takes. The authors' first finding is that taking, with speed, pays best. An [earlier draft](https://www.bankofcanada.ca/wp-content/uploads/2012/11/Brogaard-Jonathan.pdf) (August 2012) gives the ones who wait −0.34: the figure moves with the method, its order does not. Also left out: fees, the place in the queue, and how fast one must be.
- **Beside the lab,** 76 share contracts of trade.xyz, 49 closures already read (5 December 2025 to 9 November 2026; descriptive, no page). Gain left to the order that waited, in bp of the price, Saturday and Sunday, mean of days; a critic rewrote both tables with a program of its own:

| Order of the taker | At the best price, 1 s | Same, 1 h | All levels it swept, 1 s | Same, 1 h |
|---|---|---|---|---|
| under 1,000 dollars | +2.1 | 0.0 | +2.6 | +0.2 |
| 100,000 dollars and more | **−5.1** | −1.3 | **+14.3** | **+18.7** |

  The reel is right here too, at the best price. My first table said the contrary: it held every level a large order sweeps, and the deep ones are paid because they are far, whoever comes.
- **Near or far, for a robot without speed:** each minute one order at a fixed distance from the last trade, served when 200 dollars trade beyond it, left an hour later by crossing, fees in. 20 bp away: −7.2 bp a trade; 50: −0.9; 100: +20; 200: +69, for 519, 145, 46 and 10 trades a closure. Consistent with the order of R1425, 200 bp away; it opens no new test (same weeks, one more cut).
- **What it is worth to us:** choosing who may take the order is the people-only order of Paradex (R1440, read from 16 February 2027). Its gain faded in December 2026 (R1441).

### Reel 36: Instagram @dr1bex (Myroslav Poshtarenko; on-screen brand ABSORBED), "How I flipped my short (Options + Orderflow)", 2027-01-02, 75.8 s (https://www.instagram.com/reel/DhrCrkVpNHU/); English speech transcribed, caption read, 76 frames looked at
Sent by the owner on 2027-01-02. Downloaded with yt-dlp, no login. Speech: faster-whisper small, language English p 1.00.
- **Caption:** "I closed my short and bought 30 seconds later, almost at the same price." Three reasons: NDX 26,000 with 2,359 open options against about 10 next to it; 670 contracts sold inside the zone and the candle closed back on top; target where buyers got stuck 4 minutes earlier. Short +$4,210, long +$1,250, one NQ contract each, December 15. Ends: "Comment LEVELS and I'll send you the first 10 lessons for free." Hashtags include #absorbedgg.
- **Speech** (Whisper; the owner's transcript matches):
  - [0.0] "This short is up $4,000. I'm about to close it and buy almost the same price 30 seconds apart."
  - [7.7] "Sounds dumb, right? Here's why see this gray zone. That's NDX 26,000 a lot of options sit on that number."
  - [15.9] "It was on my chart before the open so that's where my short ends there. 210 points."
  - [22.1] "But touching a zone is not a reason to buy price can go straight through it. I need to see the sellers fail first."
  - [30.7] "670 contracts get sold right inside the zone that should push it lower. So where's the low at the bottom of the zone and the candle closes back on top? They sold the low now they're losing so I buy."
  - [46.7] "My stop goes under the zone. 25 points on the short I risked 50, but where do I get out look back four minutes? Buyers got stuck up here when price comes back. They just want out. So that's my target one minute later. It's there 62 points. $1,250 with one contract."
  - [67.1] "It closed my short and it opened my long the zones and the circles are my indicators links in the bio."
- **Frames.** Chart NQH7 / NQ1!, 5-minute, "Powered by OMNE". Open-interest table, all expirations: 26,000 → 2,359; 25,990 → 9; 26,010 → 9. Other large strikes on the same table: 26,100 → 659, 25,950 → 343. Long fill mark 26,300.25 to 26,331; stop 26,275.25 (25 points); target at the earlier buy node; exit about +$1,250. Last frames: "GET MY INDICATORS / LINK IN BIO / ATAS, NinjaTrader 8, MotiveWave".
- **What it does not show.** A losing trade, the count of trades, fees, the date of the OI snapshot beyond "before the open". +$1,250 is 62.5 points × $20; Whisper heard "62 points". One short and one long, chosen after the fact, plus a paid-indicator pitch: selection bias.
- **Lab test.** R1455 froze a Binance 2023 translation and was left unread. R1456 (`experiments/oi_absorb_deribit_v1/`) freezes the same four rules on Deribit hourly OI. The local recorder kept only 90 patchy hours (2026-10-21 to 2026-11-06) and stopped on 7 November; that sample is too small to read. No free public history of Deribit OI by strike was found that the lab can use today (Tardis first-of-month files are 9–12 GB; Laevitas and Sharpe need a paid key; Deribit itself keeps no history). The look is from 2027-03-27, after 12 Friday expiries of the restarted recording. Nearby rounds already null: R559, R562, R349, R292, R289, R296. M175 and M289 stay untested and are a different question.
