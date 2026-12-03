# Reader report: ESL ch. 7, CASI ch. 6-7 and CASI 20.3 (selection and shrinkage)

Reader: Haiku subagent, room 2026-12-03. Written only to this path; all scratch in the session scratchpad.

## Provenance and page maps

- **ESL**: Hastie, Tibshirani, Friedman, 2nd ed., 12th printing (Jan 2017), 764 PDF pages. The download page on hastie.su.domains/ElemStatLearn/download.html gives printings/ESLII_print12.pdf, which returns 404 on the server. The working copy came from the author's own stub (printings/ESLII_print12_toc.pdf.download.html), which redirects to the authors' Drive file. Printed page = PDF page minus 19 in chapter 7 (checked on headers: PDF 247 = p. 228, PDF 260 = p. 241, PDF 273 = p. 254).
- **CASI**: Efron and Hastie, 493 PDF pages, from the author's stub CASI_files/PDF/casi.pdf.download.html, which redirects to the authors' Drive file. The author's web page says the PDF is for personal use only (web page, not checked against the PDF). Printed page = PDF page minus 18 in chapters 3, 6, 7 and 20 (checked: PDF 51 = p. 33, PDF 95 = p. 77, PDF 109 = p. 91, PDF 121 = p. 103, PDF 427 = p. 409).
- Text: `pdftotext` without -layout. Plain-text equations below are my transcription of the text layer. Where the layer drops a symbol (>=, approx., hat) I say so. I did not compare equations with rendered page images.

## What I read

| Source | Pages read (PDF / printed) | Not read |
|---|---|---|
| ESL ch. 7 | 247-253 (7.4-7.7; p. 228-234); 260-266 (7.10-7.10.3; p. 241-247); 268-271 (7.11; p. 249-252); 273-275 (7.12; p. 254-256) | 238-246 (7.1-7.3, bias-variance); 254-259 (7.8 MDL, 7.9 VC dimension); 272 (7.11.1 example); 276-278 (end of 7.12, notes); exercises |
| CASI ch. 6 | 95 (6.1 Robbins), 98-99 (6.2 skim), 106 (6.4-6.5); 93 (heading only) | 94, 96-97, 100-105 (parametric gamma EB details) |
| CASI ch. 7 | 109-115 (7.1-7.2; p. 91-97); 120-122 (ridge end, 7.4; p. 102-104) | 116-119 (ridge detail), 123-126 (7.5 notes) |
| CASI ch. 3, 20 | 51 (3.4 winner's curse); 427-428 (20.3 Tweedie; p. 409-410) | rest of 20 |

## A. ESL 7.10.2, the wrong and right way to cross-validate

**Procedure of the wrong way.** Three steps: (1) "Screen the predictors: find a subset of “good” predictors that show fairly strong (univariate) correlation with the class labels" [ESL pdf264 p245]; (2) build a multivariate classifier on that subset; (3) "Use cross-validation to estimate the unknown tuning parameters and to estimate the prediction error of the final model." [ESL pdf264 p245] 

**Numbers of the example.** N = 50 samples in two equal-sized classes, p = 5000 standard Gaussian predictors independent of the labels, true error 50%. Screening keeps the 100 best by correlation; the classifier is 1-nearest neighbour on those 100. "Over 50 simulations from this setting, the average CV error rate was 3%." [ESL pdf264 p245] The book gives the reason: "The problem is that the predictors have an unfair advantage, as they were chosen in step (1) on the basis of all of the samples." [ESL pdf264 p245] Their correlations with the labels on a 10-sample fold "average about 0.28, rather than 0" [ESL pdf264 p245].

**The right way.** "Divide the samples into K cross-validation folds (groups) at random." [ESL pdf264 p245] Then for each fold, screen and fit using only the other folds, and predict the held-out fold [ESL pdf265 p246]. Rule: "samples must be “left out” before any selection or filtering steps are applied" [ESL pdf265 p246]. One qualification: "initial unsupervised screening steps can be done before samples are left out." [ESL pdf265 p246]

**Second example (7.10.3).** N = 20, p = 500 predictors, stumps as the classifier. Nominal CV error is about 50%, and the book says that "The average error rate is about 50%, as it should be." [ESL pdf267 p248] The mechanism it names: "in cross-validation, the model must be completely retrained for each fold" [ESL pdf266 p247].

**Implication for the 560 rules.** If the rule (lookback, threshold, slots, venue pair) was chosen as the best of 560 on the full sample, and its edge is then reported, the same blunder applies to the selection step. The book's words: "we have seen this blunder committed many times in published papers" [ESL pdf266 p247]. My inference, not the book's: the choice of rule must be inside every training window, and the test year must not influence it.

## B. ESL 7.10, 7.11, 7.12: what CV and the bootstrap estimate; K; .632

- **Targets.** CV "directly estimates the expected extra-sample error Err" [ESL pdf260 p241]. "cross-validation only estimates effectively the average error Err" [ESL pdf261 p242]. Bootstrap: "the bootstrap seeks to estimate the conditional error ErrT , but typically estimates well only the expected prediction error Err" [ESL pdf268 p249].
- **K-fold formula (7.48):** CV(f) = (1/N) sum_i L(y_i, f^{-k(i)}(x_i)), where f^{-k} is fitted without the fold of observation i [ESL pdf261 p242].
- **Recommended K.** "Typical choices of K are 5 or 10" [ESL pdf261 p242]. "Overall, five- or tenfold cross-validation are recommended as a good compromise" [ESL pdf262 p243]. Leave-one-out: "With K = N , the cross-validation estimator is approximately unbiased for the true (expected) prediction error, but can have high variance" [ESL pdf261 p242].
- **Conditional versus expected (7.12).** The simulation gives "both CV curves are approximately unbiased for Err, with 10-fold having less variance" [ESL pdf273 p254]. And "This negative correlation explains why neither form of CV estimates ErrT well." [ESL pdf273 p254]
- **Bootstrap.** Leave-one-out bootstrap (7.56) keeps only bootstrap samples that do not contain observation i. The bootstrap-sample inclusion probability is 1 - (1 - 1/N)^N, about 0.632 [ESL pdf270 p251, eq. 7.55]. Why the naive bootstrap is biased low: "dboot is about 0.5 × 0.368 = 0.184, far below" the true 0.5 in the example [ESL pdf270 p251].
- **.632 estimator (7.57):** Err^(.632) = 0.368 · err + 0.632 · Err^(1), where err is the training error and Err^(1) the leave-one-out bootstrap [ESL pdf270 p251]. The book says: "The .632 estimator works well in “light fitting” situations, but can break" down when overfitting [ESL pdf270 p251]. Its improvement, .632+, "by taking into account the amount" of overfitting, is in [ESL pdf271 p252].

## C. ESL 7.4-7.7: optimism, effective parameters, AIC and BIC

- **Optimism (7.19):** op = Err_in - err, "the difference between Errin and the training error err" [ESL pdf248 p229].
- **Average optimism (7.20-7.21):** omega = E_y(op) = (2/N) sum_i Cov(yhat_i, y_i). Quote: "For squared error, 0–1, and other loss functions, one can show quite" generally this holds [ESL pdf248 p229].
- **Linear fit (7.22-7.24):** "is obtained by a linear fit with d inputs or basis functions" [ESL pdf248 p229] (the expression in (7.22)-(7.23) then simplifies). Then sum_i Cov = d sigma^2 (7.23), so E(Err_in) = E(err) + (2d/N) sigma^2 (7.24) under additive error [ESL pdf248 p229].
- **Adaptive choice breaks the formula.** "if we have a total of p inputs, and we choose the best-fitting linear model with d < p inputs, the optimism will exceed" (2d/N) sigma^2 [ESL pdf250 p231]. The consequence the book draws: "the effective number of parameters fit is more than d" [ESL pdf250 p231].
- **Effective number (7.32):** df(S) = trace(S), where yhat = S y for a linear smoother [ESL pdf251 p232]. "the effective number of parameters is defined as" trace(S) [ESL pdf251 p232]. Cp uses it: "trace(S) is exactly the correct quantity to replace d as the number of parameters in the Cp statistic" [ESL pdf252 p233].
- **Cp (7.26):** Cp = err + 2(d/N) sigma-hat^2 [ESL pdf249 p230]. **AIC** (7.27, 7.29, 7.30): for log-likelihood loss, AIC = -(2/N) loglik + (2d/N); for a tuning family, AIC(alpha) = err(alpha) + 2(d(alpha)/N) sigma-hat^2 [ESL pdf250 p231]. The Gaussian case: "For the Gaussian model (with variance" sigma^2 known) AIC is equivalent to Cp [ESL pdf250 p231].
- **BIC (7.35):** BIC = -2 loglik + (log N) d [ESL pdf252 p233]. "BIC tends to penalize complex models" more than AIC when N > e^2 [ESL pdf252 p233].

## D. CASI ch. 7: James-Stein

- **Setup (7.1-7.3).** theta ~ N(M, A), x | theta ~ N(theta, 1), posterior shrink factor B = A/(A+1) [CASI pdf109 p91, eq. 7.2 with "A=.A C 1/"]. The Bayes estimator is M + B(x - M), eq. 7.3 [CASI pdf109 p91].
- **James-Stein (7.13) and B-hat (7.11-7.12).** The James-Stein estimate is "the plug-in version of (7.3)" [CASI pdf111 p93], with M-hat = xbar and B-hat = 1 - (N-3)/S, S = sum (x_i - xbar)^2 [CASI pdf110 p92, eq. 7.12]. The text: "unbiasedly estimates B, as long as N > 3." [CASI pdf111 p93]. The estimate is the shrinkage factor times the MLE, each MLE "shrunk by factor" B-hat toward the grand mean [CASI pdf114 p96]. In the text layer the symbol before N in the theorem is missing; the sentence just before it gives N > 3 [CASI pdf111 p93].
- **Theorem (7.15-7.16).** Under x_i | theta_i ~ N(theta_i, 1) independent, the risk of the MLE is larger than that of James-Stein "for all choices" of theta, for N >= 4 [CASI pdf111 p93]. The MLE is "inadmissible: its total squared error risk exceeds that of" the James-Stein estimate [CASI pdf111 p93].
- **Risk (7.14).** E||theta-hat_JS - theta||^2 = N B + 3(1 - B). "If, say, N D 20 and A D 1, then (7.14) equals 11.5, compared with true" Bayes risk 10 and MLE risk 20 [CASI pdf111 p93].
- **Baseball (Table 7.1).** 18 players, batting average in first 90 at bats (MLE), rest of season (TRUTH). "Sum of squared errors for predicting TRUTH: MLE .0425, JS .0218." [CASI pdf113 p95]. The total fell by about half: "reduced total predictive squared" error [CASI pdf114 p96]. Estimated shrinkage 0.34: "BO D 0:34 in (7.20)" [CASI pdf114 p96].
- **Simulation (7.4).** 1000 simulated seasons: "Total mean square errors" .0384 (MLE) and .0235 (JS) [CASI pdf121 p103]. JS is worse for 4 of 18 players, the two highest and two lowest TRUTH: "Shrinkage estimators work against cases" [CASI pdf121 p103] that are "genuinely outstanding" [CASI pdf121 p103]. "Of course the James–Stein estimates were more accurate for 14 of the" 18 players [CASI pdf121 p103].
- **Limited translation (7.47).** Shrinkage capped at one standard deviation: "a limited translation version of" JS [CASI pdf122 p104].
- **Ridge (7.43-7.44).** The risk bound is "the James–Stein Theorem guarantees that" risk below p - 2 [CASI pdf120 p102], "no matter what" beta is [CASI pdf120 p102], for p >= 3 (the symbol is missing in the text layer; the book says "as long as p" [CASI pdf120 p102]). "There is no such guarantee for" ridge regression [CASI pdf120 p102], and "no foolproof way to choose the ridge parameter" [CASI pdf120 p102].
- **Learning from others.** "The use of indirect evidence amounts to learning from the experience" of the other 17 batters [CASI pdf122 p104]. The book's question: "“Which others?” is a key question in applying computer-age methods." [CASI pdf122 p104]

## E. CASI ch. 6: Robbins, empirical Bayes, large effects

- **Robbins (6.5).** E{mu | x} = (x+1) f(x+1) / f(x), where f is the marginal of the counts [CASI pdf95 p77]. The formula "came as a surprise" to statisticians in the 1950s [CASI pdf95 p77].
- **Empirical version (6.6-6.7).** f-hat(x) = y_x / N, so E-hat{mu | x} = (x+1) y_{x+1} / y_x, "the final expression not requiring N" [CASI pdf95 p77]. Example: "customers who made zero claims in one year had expectation 0.168" of a claim next year [CASI pdf95 p77].
- **Meaning of empirical Bayes.** "The terminology empirical Bayes is apt here: Bayesian formula (6.5) for a single subject is estimated empirically (i.e., frequentistically) from a collection of similar cases." [CASI pdf95 p77]. Large parallel data sets "carry within them their own Bayesian information" [CASI pdf95 p77].
- **Indirect evidence.** "Empirical Bayes removes the Bayes scaffolding." [CASI pdf106 p88]. Robbins (1956) introduced the term: "Robbins (1956) introduced the term" [CASI pdf106 p88].
- **Largest effect (selection bias).** The book's example: 6033 genes, the largest z is 5.29. "Gene 610 has won a contest for bigness among 6033 contenders." [CASI pdf427 p409]. "This is the essence of selection bias." [CASI pdf427 p409]. A general version in ch. 3: "“the winner’s curse” are three names for this phenomenon" [CASI pdf51 p33].
- **Tweedie (20.37).** Model z | mu ~ N(mu, sigma^2), mu ~ g. Then E{mu | z} = z + sigma^2 l'(z), with l(z) = log f(z) and f the marginal density of z [CASI pdf427 p409]. "The especially convenient feature of Tweedie’s formula is that" [CASI pdf427 p409] E{mu|z} "is expressed directly in terms of the marginal density" [CASI pdf427 p409]. With f estimated from all z (20.38), it is an empirical Bayes estimate.
- **Link to James-Stein.** With a normal prior in (20.35), "is assumed to be normal, Tweedie’s formula (20.38) gives (almost) the James–Stein estimator" [CASI pdf428 p410], a straight line through the origin "at slope 0.22" [CASI pdf428 p410].
- **Gene 610 corrected.** "Tweedie’s estimate is 4.03" for z = 5.29, against the raw 5.29 [CASI pdf428 p410].

## F. My proposal (mine; built only from the quoted material)

1. Each year Y, using data up to the end of Y-1 only, rerun the whole pipeline: 560 rules, gates and choice of book. Nothing from year Y enters (ESL: "samples must be “left out” before any selection or filtering steps are applied" [ESL pdf265 p246]).
2. Take the 560 in-sample edges x_i and their sampling variances sigma^2 from each rule's own returns; treat them as N = 560 parallel estimates (CASI 7.1 setup, pdf109 p91).
3. Shrink the chosen rule's edge toward the mean of the 560 by the James-Stein factor B-hat = 1 - (N-3)sigma^2/S (CASI eq. 7.12, pdf111 p93). N >= 4 holds. The assumptions of independent normal estimates fail for overlapping variants, so run this on shuffled-return placebo data first.
4. As a second estimator for the chosen rule alone: Tweedie E{mu|z} = z + sigma^2 l'(z), with f estimated from all 560 z-values (CASI eq. 20.37-20.38, pdf427 p409). It corrects the selection effect the book describes: the top gene "has almost certainly been lucky" [CASI pdf427 p409].
5. Expected bias: adaptive selection makes the in-sample optimism exceed the nominal term (ESL pdf250 p231), so the raw edge of the chosen rule is an overstatement. Shrinkage is the correction.
6. Score: each year compare the shrunk prediction with the realized next-year edge of the chosen rule, against the unshrunk edge and against the full-sample choice; pool over years.
7. Not in these sources: stake size (Thorp, not read), and time-ordered validation. My own addition: keep folds in time order (walk-forward), because the quoted K-fold formula (ESL pdf261 p242) assumes exchangeable folds.

## What I did not do

- I did not read the ESL 7.1-7.3, 7.8-7.9 and 7.11.1 pages, nor the CASI ridge derivations or 7.5 notes.
- I did not verify equations against rendered page images; symbols missing from the text layer are flagged above.
- I did not search for other sources. The ESL copy is the 12th printing (2017). I did not compare it with the 2009 first printing, so any printing-to-printing change is unchecked.

## Quotes to verify

Each quote was matched by script (whitespace-normalised) against the cited PDF page of the .txt files in corpus/.

- "Screen the predictors: find a subset of “good” predictors that show fairly strong (univariate) correlation with the class labels" -- ESL PDF 264, printed p. 245
- "Use cross-validation to estimate the unknown tuning parameters and to estimate the prediction error of the final model." -- ESL PDF 264, printed p. 245
- "Over 50 simulations from this setting, the average CV error rate was 3%." -- ESL PDF 264, printed p. 245
- "The problem is that the predictors have an unfair advantage, as they were chosen in step (1) on the basis of all of the samples." -- ESL PDF 264, printed p. 245
- "average about 0.28, rather than 0" -- ESL PDF 264, printed p. 245
- "Divide the samples into K cross-validation folds (groups) at random." -- ESL PDF 264, printed p. 245
- "samples must be “left out” before any selection or filtering steps are applied" -- ESL PDF 265, printed p. 246
- "initial unsupervised screening steps can be done before samples are left out." -- ESL PDF 265, printed p. 246
- "The average error rate is about 50%, as it should be." -- ESL PDF 267, printed p. 248
- "in cross-validation, the model must be completely retrained for each fold" -- ESL PDF 266, printed p. 247
- "we have seen this blunder committed many times in published papers" -- ESL PDF 266, printed p. 247
- "directly estimates the expected extra-sample error Err" -- ESL PDF 260, printed p. 241
- "cross-validation only estimates effectively the average error Err" -- ESL PDF 261, printed p. 242
- "the bootstrap seeks to estimate the conditional error ErrT , but typically estimates well only the expected prediction error Err" -- ESL PDF 268, printed p. 249
- "Typical choices of K are 5 or 10" -- ESL PDF 261, printed p. 242
- "Overall, five- or tenfold cross-validation are recommended as a good compromise" -- ESL PDF 262, printed p. 243
- "With K = N , the cross-validation estimator is approximately unbiased for the true (expected) prediction error, but can have high variance" -- ESL PDF 261, printed p. 242
- "both CV curves are approximately unbiased for Err, with 10-fold having less variance" -- ESL PDF 273, printed p. 254
- "This negative correlation explains why neither form of CV estimates ErrT well." -- ESL PDF 273, printed p. 254
- "dboot is about 0.5 × 0.368 = 0.184, far below" -- ESL PDF 270, printed p. 251
- "The .632 estimator works well in “light fitting” situations, but can break" -- ESL PDF 270, printed p. 251
- "by taking into account the amount" -- ESL PDF 271, printed p. 252
- "the difference between Errin and the training error err" -- ESL PDF 248, printed p. 229
- "For squared error, 0–1, and other loss functions, one can show quite" -- ESL PDF 248, printed p. 229
- "is obtained by a linear fit with d inputs or basis functions" -- ESL PDF 248, printed p. 229
- "if we have a total of p inputs, and we choose the best-fitting linear model with d < p inputs, the optimism will exceed" -- ESL PDF 250, printed p. 231
- "the effective number of parameters fit is more than d" -- ESL PDF 250, printed p. 231
- "the effective number of parameters is defined as" -- ESL PDF 251, printed p. 232
- "trace(S) is exactly the correct quantity to replace d as the number of parameters in the Cp statistic" -- ESL PDF 252, printed p. 233
- "For the Gaussian model (with variance" -- ESL PDF 250, printed p. 231
- "BIC tends to penalize complex models" -- ESL PDF 252, printed p. 233
- "A=.A C 1/" -- CASI PDF 109, printed p. 91
- "the plug-in version of (7.3)" -- CASI PDF 111, printed p. 93
- "unbiasedly estimates B, as long as N > 3." -- CASI PDF 111, printed p. 93
- "shrunk by factor" -- CASI PDF 114, printed p. 96
- "for all choices" -- CASI PDF 111, printed p. 93
- "inadmissible: its total squared error risk exceeds that of" -- CASI PDF 111, printed p. 93
- "If, say, N D 20 and A D 1, then (7.14) equals 11.5, compared with true" -- CASI PDF 111, printed p. 93
- "Sum of squared errors for predicting TRUTH: MLE .0425, JS .0218." -- CASI PDF 113, printed p. 95
- "reduced total predictive squared" -- CASI PDF 114, printed p. 96
- "BO D 0:34 in (7.20)" -- CASI PDF 114, printed p. 96
- "Total mean square errors" -- CASI PDF 121, printed p. 103
- "Shrinkage estimators work against cases" -- CASI PDF 121, printed p. 103
- "genuinely outstanding" -- CASI PDF 121, printed p. 103
- "Of course the James–Stein estimates were more accurate for 14 of the" -- CASI PDF 121, printed p. 103
- "a limited translation version of" -- CASI PDF 122, printed p. 104
- "the James–Stein Theorem guarantees that" -- CASI PDF 120, printed p. 102
- "no matter what" -- CASI PDF 120, printed p. 102
- "as long as p" -- CASI PDF 120, printed p. 102
- "There is no such guarantee for" -- CASI PDF 120, printed p. 102
- "no foolproof way to choose the ridge parameter" -- CASI PDF 120, printed p. 102
- "The use of indirect evidence amounts to learning from the experience" -- CASI PDF 122, printed p. 104
- "“Which others?” is a key question in applying computer-age methods." -- CASI PDF 122, printed p. 104
- "came as a surprise" -- CASI PDF 95, printed p. 77
- "the final expression not requiring N" -- CASI PDF 95, printed p. 77
- "customers who made zero claims in one year had expectation 0.168" -- CASI PDF 95, printed p. 77
- "The terminology empirical Bayes is apt here: Bayesian formula (6.5) for a single subject is estimated empirically (i.e., frequentistically) from a collection of similar cases." -- CASI PDF 95, printed p. 77
- "carry within them their own Bayesian information" -- CASI PDF 95, printed p. 77
- "Empirical Bayes removes the Bayes scaffolding." -- CASI PDF 106, printed p. 88
- "Robbins (1956) introduced the term" -- CASI PDF 106, printed p. 88
- "Gene 610 has won a contest for bigness among 6033 contenders." -- CASI PDF 427, printed p. 409
- "This is the essence of selection bias." -- CASI PDF 427, printed p. 409
- "“the winner’s curse” are three names for this phenomenon" -- CASI PDF 51, printed p. 33
- "The especially convenient feature of Tweedie’s formula is that" -- CASI PDF 427, printed p. 409
- "is expressed directly in terms of the marginal density" -- CASI PDF 427, printed p. 409
- "is assumed to be normal, Tweedie’s formula (20.38) gives (almost) the James–Stein estimator" -- CASI PDF 428, printed p. 410
- "at slope 0.22" -- CASI PDF 428, printed p. 410
- "Tweedie’s estimate is 4.03" -- CASI PDF 428, printed p. 410
- "samples must be “left out” before any selection or filtering steps are applied" -- ESL PDF 265, printed p. 246
- "has almost certainly been lucky" -- CASI PDF 427, printed p. 409
