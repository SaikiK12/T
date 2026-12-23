# Rulebook: for each decision, the best rule somebody measured (dossier, opened 2026-12-22)

Owner, 2026-12-22 23:09: "la meilleure règle empirique pour chaque truc ou bien que soit dynamique ou autre… avoir les noms précis des personnes". `CLAUDE.md` rule 21. A line changes only by a contest frozen before the read, against the rival
"change nothing", with the choice made on one window and read once on a later one.

**How to read it.** *Read*: the figure was found in the paper's own text by a reader and searched again there by me. *Summary*: from an abstract or a search result, not to be quoted as proof. "Later" means after the paper's own years. Sharpe: gain over the
risk-free rate divided by its volatility, per year unless said.

## The rules
| Decision | Best measured rule, as a formula | Who | What was measured, and what is missing | Fixed or adaptive | Our own measure |
|---|---|---|---|---|---|
| **1. Size, when the edge is uncertain** | w = (1 − d)·w₀ + d·ŵ; w₀ the dumb size (equal shares, or zero), ŵ the estimated best, d = p₁/(p₁ + p₂): p₁ the loss caused by the bias of w₀, p₂ by the error of ŵ | Jun Tu and Guofu Zhou, 2011 ([paper](https://guofuzhou.github.io/TZ_JFE_10.pdf)) | beats equal shares "in most scenarios" (read); not shown after the paper, nor net of costs | fixed form, re-estimated | stake = 20% ÷ worst loss, only while the mean is 2 errors above zero (RULE1, [addendum](../GATES_ADDENDA.md)) |
| **2. Size by volatility** | one strategy: c/σ² (σ² = last month's variance); many together: a + b/σ, a and b ≥ 0 | Alan Moreira, Tyler Muir, 2017 ([paper](https://amoreira2.github.io/alan-moreira.github.io/VolPortfolios_published.pdf)); Victor DeMiguel, Alberto Martín-Utrera, Raman Uppal, 2024 ([paper](https://lbsresearch.london.edu/id/eprint/3716)) | one by one: 53 wins, 50 losses (Scott Cederburg, Michael O'Doherty, Feifei Wang, Xuemin Yan, 2020, [paper](https://www.lehigh.edu/~xuy219/research/COWY.pdf); read). Many together, after costs: Sharpe 1.06 against 0.94, 1977-2020 (read); years mostly before the paper | adaptive | R576, R577 below |
| **3. Hold or leave, from its own past** | size = past gain of 1 or 12 months ÷ yearly volatility, between −2 and 2 | Tarun Gupta, Bryan Kelly, 2019 ([paper](https://www.aqr.com/-/media/AQR/Documents/Insights/Journal-Article/Factor-Momentum-Everywhere-JPM-Quant-19.pdf)); Sina Ehsani, Juhani Linnainmaa, 2022 ([working paper](https://www.nber.org/papers/w25551)) | 65 factors: a month follows the month before it (0.11); timed factors together 0.84, against 1.07 for simply holding all in equal parts (read): it adds to holding, it does not replace it | adaptive | R576 below |
| **4. Speed of a trend rule** | long when 12 and 2 months agree up, short when both are down; when they disagree, a mix learned from the past months in that state | Christian Goulding, Campbell Harvey, Michele Mazzoleni, 2024 ([paper](https://people.duke.edu/~charvey/Research/Published_Papers/P167_Breaking_bad_trends.pdf)) | 43 futures, 2009-2019: 3.4% a year against 0.3% for the fixed 12 months, before costs (read); those are the years that prompted the paper | adaptive | R576 below |
| **5. Stop after a loss** | none for a book without trend; for a trending one, out at −10% from the month's first price | Kathryn Kaminski, Andrew Lo, 2014 (summary); Yufeng Han, Guofu Zhou, Yingzi Zhu, 2014 (read, a copy) | stock momentum: worst month −49.8% to −11.4%, before costs, stops filled at their level | adaptive | exits create no edge (`CLAUDE.md` rule 17); R576 below |
| **6. Trade now or wait** | enter in the best 10%, leave only out of the best 20 to 50%; or move a fixed part of the way to the target | Robert Novy-Marx, Mihail Velikov, 2015 ([draft](https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf)); Nicolae Gârleanu, Lasse Pedersen, 2013 ([draft](https://research-api.cbs.dk/ws/portalfiles/portal/60191441/lasse_heje_pedersen_et_al_dynamic_trading_acceptedmanuscript.pdf)) | momentum after costs 0.51% a month with the band, 0.31 to 0.37 with the other savings, 1973-2012 (read) | adaptive, fixed widths | in use: the carry enters above a threshold and stays (R565) |
| **7. Put signals together** | equal weights, then net their trades | Allan Timmermann, 2006 ([chapter](https://rady.ucsd.edu/_files/faculty-research/timmermann/forecast-combinations.pdf)) | estimated weights rarely beat equal ones (read) | fixed | R186, R187 netted once |
| **8. Share the money between strategies** | equal risk, or equal shares; a small tilt to last year's winners | Victor DeMiguel, Lorenzo Garlappi, Raman Uppal, 2009 (summary); Gupta, Kelly | no optimiser of 14 beats equal shares every time (summary) | fixed core | R228, R253 null; a Bayesian split ([allocator](../reviews/allocator_20261222.md)); R576 below |
| **9. How far back to look** | average the answers of several windows; keep some data from before a break | Hashem Pesaran, Allan Timmermann, 2007 ([paper](https://rady.ucsd.edu/_files/faculty-research/timmermann/estimation-window.pdf)) | mostly simulations (read) | pooled | best memory = half-life ÷ √(1 + 2L) ([dossier](adaptive_policy.md)) |
| **10. Retire a strategy** | none validated | Amit Goyal, Sunil Wahal, 2008 (summary); fall limit (z·s)²/(4m): David Bailey, Marcos López de Prado, 2015 (summary) | managers who were fired did as well afterwards as those hired | open | R576 below |
| **11. How much of a backtest to believe** | later Sharpe = 0.55 × the paper's (all American stocks), 0.17 to 0.20 (large ones only) | Antoine Falck, Adam Rej, David Thesmar, 2021 ([paper](https://arxiv.org/pdf/2105.01380)); R. David McLean, Jeffrey Pontiff, 2016 ([copy](https://www.gwern.net/doc/economics/2016-mclean.pdf)): gains −26% after the sample, −58% after publication | read; Andrew Chen, Tom Zimmermann: only 12% of it is luck, the rest is money arriving | fixed cut | our carry kept 0.18 to 0.48 of its first level ([truth](../reviews/truth_math_20261222.md)); R576 below |
| **12. Execute a small order** | depends on the market; on a liquid perpetual the resting order that fills is the bad one | Jakob Albers, Mihai Cucuringu, Sam Howison, Alexander Shestopaloff, 2025 ([paper](https://arxiv.org/pdf/2502.18625)) | 232,897 minimum orders in a week on Binance's bitcoin perpetual (read) | adaptive | resting orders lose 1.4 to 2.6 bp at the fill against 0.2 to 1.3 bp saved (R700-R702) |
| **13. In or out of the stock market** | two states with a cost for each change of mind ("jump model"), refitted | Yizhan Shu, Chenyu Yu, John Mulvey, 2024 ([paper](https://arxiv.org/pdf/2402.05272)) | S&P 500, 1990-2023, 0.10% a trade: Sharpe 0.68 against 0.48 held, deepest fall 27% against 55% (read); the authors' own method, chosen on the same years | adaptive | R577 below reads eight simpler rules |

**The sentence to keep:** almost no rule in this table is shown on new data, after costs and after its own publication at once. That is what R576 and R577 measured.

## What we measured ourselves (read 2026-12-23)
R576: 201 published stock strategies, only the months after their papers; the rule picked on the months to 2012, read once in 2013-2025 ([findings](../../experiments/rulebook_v1/FINDINGS.md)). R577: four stock markets; the rule picked on the United States of 1927-1999, read once from 2000 there and from
1991 in Europe, Japan and Asia-Pacific ([findings](../../experiments/market_rule_v1/FINDINGS.md)). Gains in yearly Sharpe, after the rule's own trades. **A word speaks of the picked rule only: the others are not ruled out, they wait for fresh data.**

| Decision | Rule picked | Its gain when read (error) | Largest gain that may still hide | Word | What we do until something better is shown |
|---|---|---:|---:|---|---|
| Size of one strategy | less when the last 12 months are wild | −0.03 (0.03) | +0.02 | static stays | one size |
| Hold or leave, on its past gains | none: 15 rules lost to 2012 | not read | not known | no rule | stay; the test could see only a momentum of the published size |
| Stop after a bad month | out one month | −0.01 (0.01) | +0.01 | static stays | no stop on the strategy's own gain; it acted in 3% of months, so it says little of harder stops |
| Retire on its own record | none: 5 rules lost to 2012 | not read | not known | no rule | could not win here (a dead strategy that pays zero costs nothing). Our practice, not tested: retire when the payer goes |
| Share the money | mean-variance, shrunk inputs | +0.12 (0.20) | +0.48 | open | equal risk |
| Which backtest to believe | the third with the highest t | +0.08 (0.05) | +0.17 | open | all alike, after the cut below |
| What is left of a backtest | | 39% of the paper's gain (firms of some size), 42% (all) | | measured | cut a published gain by 60%, before any cost |
| Hold the stock market | in above the 200-day mean | +0.05 (0.11); from 2000 only, +0.02 (0.12) | +0.23 | open | hold; choose the size by the fall you can bear |

## The formula: what a switch must know, or avoid
A rule that is out a share q of the time has, before its trades, the yearly Sharpe **k·(√N·ρ·√q + S·√(1 − q))**, with k = √(1 − q + q·x²). S: yearly Sharpe held; ρ: correlation between being in (1 or 0) and the gain of the same period; x: volatility of the periods out ÷ volatility of the periods in; N: periods a year.
- **In one line, for any rule of size on something that gains:** it wins when the share of the gain it keeps is above the square root of the share of the squared moves it bears. Keep 90% of the gain, and the rule must avoid at least 19% of the squared moves.
- **Three terms:** the price of being out, −S·(1 − √(1 − q)); what the rule knows of the mean, √N·ρ·√q; the calm it buys when it leaves periods wilder than the rest. It is bookkeeping, not a forecast. Against the measure: correlation 0.998 on 3,561 cases of R576, 0.0001 of distance on the 200-day rule
  (`python scripts/learnability.py out`, printed in [the outputs](adaptive_policy_outputs.txt)). A critic found the third term missing in the first version, which was wrong by up to 0.2 on the stock market. Simple algebra; the nearest named works are William Sharpe, 1975, and Winfried Hallerbach, 2014 (neither read in full).
- **What a rule needs to gain nothing,** if it knows only one thing:

| | Out 10% | Out a quarter | Out half |
|---|---:|---:|---:|
| It knows the mean, not the wild days: ρ **a day**, yearly Sharpe held 0.2 | 0.002 | 0.003 | 0.005 |
| … Sharpe 1 | 0.010 | 0.017 | 0.026 |
| … Sharpe 3 | 0.031 | 0.051 | 0.078 |
| It knows the wild days, not the mean: they must be wilder by | 1.45 | 1.53 | 1.73 |

- Measured: the last month of a published strategy knew ρ = 0.08 **a month** before 2013 and 0.03 since (needed at a Sharpe of 0.2: 0.02), and nothing of the wild months: the charge took all of it. The 200-day rule on the stock market leaves days 1.4 to 2.2 times wilder than the others, and that calm is most of its gain
  before trades; it knew nothing of the mean in the United States and Japan, something in Europe and Asia-Pacific, and nothing or next to nothing anywhere since 2013.
- **So a rule that times the mean is cheap to try on a weak strategy and dear on a good one; a rule that leaves the wild days needs days that are 1.5 times wilder and no better paid.** Before a filter, a stop or a "stand aside" rule is tested here, its q, x and the book's S say what it must know. A book paid *because* the days are wild
  (the funding carry: R810, less size in wild months cost 0.72 bp a day) fails on both.

## Subjects this lab had never opened, with the names
The full notes (22 subjects, formulas, sources) are in [scout_names.md](../reviews/room_20261222/scout_names.md); the readings behind the table above in [reader_rules.md](../reviews/room_20261222/reader_rules.md).
*Read*, *summary*: as above; *computed*: by the scout, from files anyone can fetch. "Us": a French resident with 2,000 € and an ordinary broker.

| Subject | Who found it | The rule | What is left after publication | For us |
|---|---|---|---|---|
| Split-off exchange offers, holders of under 100 shares served first | no paper found; deals logged by the My Money Blog | swap 99 shares of the parent for about 107 $ of the subsidiary per 100 $ | +7.4% to +18.3% on three deals in 10 to 23 days (read; the blogger chose the deals) | **closed, by access:** in 2024 a holder outside America had to certify an exemption at home; the 2026 offer is not open to retail holders of the European Economic Area (prospectus and offer page read) |
| Rights issues: shareholders forget or sell cheap | Clifford Holderness, Jeffrey Pontiff, 2016; Massimo Massa, Theo Vermaelen, Moqi Xu, 2013; Elias Rantapuska, Samuli Knüpfer, 2008 | right = (S − K)/(N + 1); buy it below, subscribe | rights 15% too cheap in Finland, 1995-2002 (read); no later measure of the buyer's gain | open to us; needs the price history of French rights |
| Dividend in new shares at up to 10% off | Isabel Feito-Ruiz, Luc Renneboog, Cara Vansteenkiste, 2020 | take shares when S > K at the end of the window | 3% dividend × 10% off = 0.3% of the position (a guess) | open, small: 5 to 20 € a year |
| Catastrophe bonds | no paper; index makers | spread − expected loss − fee | a fund hedged in euros, 2021-2026: +4.2% a year over cash after its fee, 1.15 bp a day (error 0.6 on six years); 2023 to 2025 make it, the three other years average 0.5%; from now about 0.4 (computed from the fund's page and the ECB's rate; one surviving fund, picked today) | **closed at 2,000 €, by access:** the hedged classes start at 10,000 €; the one listed fund carries the dollar. Opens with more capital (CATB1, [register](../reviews/open_questions.md)) |
| Insiders who do not trade by the calendar | Lauren Cohen, Christopher Malloy, Lukasz Pomorski, 2012 | follow their buys, skip those who trade the same month each year | 0.82% a month, long and short, in the paper (summary); nothing found after | open to us; the scout expects zero |
| Big short sellers' public declarations | Charles Jones, Adam Reed, William Waller, 2016; Stephan Jank, Christoph Roling, Esad Smajlbegovic, 2021 | avoid a stock after a declaration | −5.2% over 90 days (summary) | as a filter for a holder only |
| Even weeks after a Federal Reserve meeting | Anna Cieslak, Adair Morse, Annette Vissing-Jorgensen, 2019 | hold shares in weeks 0, 2, 4, 6 | 2014-2016 +19 bp a day (t 3.0); **2017-2026 −4 bp (t −0.9)** (computed) | dead |
| Dollar before and after the currency fixings | Ingomar Krohn, Philippe Mueller, Paul Whelan, 2024 | buy dollars into the fixing, sell after | negative for whoever takes the price, in their own table (read) | closed |
| Treasury auctions | Dong Lou, Hongjun Yan, Jinfan Zhang, 2013; Michael Fleming, Weiling Liu, Giang Nguyen, 2026 | sell before, buy after | 0.7 to 1.2 bp of yield, shrinking (read) | too small |
| Payment day of dividends | Samuel Hartzmark, David Solomon, 2025 | hold the index on days when much is paid | about 6 bp gross on the 50 best days, 3 bp of cost (summary) | low |
| Prices on betting markets | Constantin Bürgi, Wanying Deng, Karl Whelan, 2025; Tobias Moskowitz, 2021 | sell the long shots | those who post prices lose 10%, those who take them 32% (summary) | closed, and Kalshi is not allowed in France |
| Trades of the American Congress | William Belmont, Bruce Sacerdote, Ranjan Sehgal, Ian Van Hoek, 2022 | copy them | no skill (summary) | dead |
| Bonds that announce shares | Aleksi Pitkäjärvi, Matti Suominen, Lauri Vaittinen, 2020 | hold shares when bonds went up over a year | Sharpe 45% above plain trend, 1980-2016 (summary); nothing after | open, slow to prove |
| First contract against second, in commodities | Martijn Boons, Melissa Porras Prado, 2019; Wenjin Kang, Geert Rouwenhorst, Ke Tang, 2020 | 12-month momentum of the first less that of the second | 18% a year in the paper (read); nothing after | eight futures: too big for 2,000 € |
| Stocks that catch the eye, or look like a lottery | Brad Barber, Xing Huang, Terrance Odean, Christopher Schwarz, 2022; Mathijs Cosemans, Rik Frehen, 2021; Nicholas Barberis, Abhiroop Mukherjee, Baolian Wang, 2016 | sell them | −4.7% over 20 days (summary) | needs a short sale |

**The cold shower:** of eleven famous stock rules, none leaves its buyer ahead of the market after publication with t of 2 or more (computed on Andrew Chen and Tom Zimmermann's release of October 2026). What survives is in the shares one must sell short.
