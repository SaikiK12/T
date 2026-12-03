# Reader report: Kan and Zhou (2007), "Optimal Portfolio Choice with Parameter Uncertainty"

Reader: Haiku room, 2026-12-03. One paper read in full, appendix included.

Page convention: "p.X" is the journal page (JFQA 42(3), pp. 621-656). The PDF index is journal page minus 620 (PDF 1 = p.621, PDF 36 = p.656). Quotes are copied from my OCR text of the scan (tesseract 5.3.4, 200 dpi), in double quotes. Where I checked the page image by eye, I say "image-checked". Quotes marked "OCR only" are copied from the OCR and not image-checked.

## What I read

| Source | Legal URL | Pages read |
|---|---|---|
| Kan and Zhou (2007), JFQA 42(3) 621-656, scanned published pages, hosted by Guofu Zhou | https://guofuzhou.github.io/KZ_JFQA_W07.pdf (linked from https://guofuzhou.github.io/zpublications.html) | All 36 PDF pages = journal pp. 621-656, including the Appendix (pp. 651-655) and the references. Image-checked: pp. 631 (Table 1), 635 (eq. 40-44), 642 (eq. 57-62). Others OCR only. |

Not used:
- The Rotman copy (https://www-2.rotman.utoronto.ca/~kan/papers/erisk8.pdf, a Dec 2005 draft) returned HTTP 404 from both the curl and WebFetch paths. Rotman's root and other paths also 404. I could not use it.
- https://guofuzhou.github.io/Appendix_OptPort.pdf is a different paper: Kan, Wang and Zhou (Nov 2020), "Optimal Portfolio Choice with Estimation Risk: No Risk-free Asset Case", internet appendix. I did not use it for the answers.
- The Cambridge Core page is paywalled. It gave the abstract only. No copy from ResearchGate or Scopus.
- DeMiguel, Garlappi and Uppal (2009) was not needed, since the target paper has a legal copy.

Local extracts (scratch, not in the repo): `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203b/reader_kan_zhou/corpus/kan_zhou_2007.txt` (OCR, with "===== PDF PAGE n =====" markers), and page PNGs in `.../reader_kan_zhou/ocr/`.

## A. Answers

### 1. Expected out-of-sample utility of the plug-in rule; role of N/T

Setup (p.624, PDF 4). Excess returns are i.i.d. normal with mean mu and covariance Sigma. Objective: U(w) = w'mu - (gamma/2) w'Sigma w. The plug-in weights are w_hat = (1/gamma) Sigma_hat^{-1} mu_hat (eq. 12). The out-of-sample performance is O(w) = w'mu - (gamma/2) w'Sigma w, and the risk is rho = U(w*) - E[O(w_hat)] (eq. 9, p.625).

Sufficient statistics and distributions (p.626, PDF 6, eqs. 10, 13, 14): mu_hat ~ N(mu, Sigma/T), and T*Sigma_hat ~ Wishart_{N}(T-1, Sigma). Quote: "they have the following exact distributions," and "Under the normality assumption, it is well known that ji and 5) are independent of each other".

Optimal utility (eq. 3, p.624, PDF 4): U(w*) = theta^2/(2 gamma), where theta^2 = mu'Sigma^{-1}mu. OCR only for the rendering of eq. 3; the value is consistent with eq. 43 and with the Table 1 check below.

Case of known Sigma, estimated mu (eq. 17, p.627, PDF 7): the risk is
- rho(w*, w_hat | Sigma) = N/(2 gamma T).
Quote: "which means that the investor expects to lose a certainty equivalent return of N/(2T) on average." The gamma in the denominator is in the OCR (it reads "2yT"). Eq. 17 OCR only.

Case of known mu, estimated Sigma (eq. 20-21, p.628, PDF 8): E[O(w_hat)] = (theta^2/(2 gamma)) (1 - k1), with k1 < 1, decreasing in N and increasing in T. Eq. 21 OCR only.

Both estimated (eq. 22-23, p.628-629, PDF 8-9): the loss is not additive. Quote from p.629: "Note that the second term of p(w*.#) is always greater than p(w*. |), so the effects of estimation errors of ji and 5 on the out-of-sample performance are not additive". Eq. 23 OCR is garbled, so I do not reproduce its full form. Its qualitative properties are stated on p.629: "As N or 62 increases, the loss increases, and as T or +¥ increases, the loss decreases."

Role of N/T:
- The paper's ratio is N/T, which governs the loss through the pair (N, T).
- Footnote 4 (p.627): "When @ < N/T, we have E[U(w)|2] < 0. ... the investor is better off not investing in the risky assets when" theta^2 < N/T. OCR only.
- Table 1 column 1 is exactly 100 * N/(T theta^2) (my check: N=1, T=60, theta=0.2 gives 100/(60*0.04) = 41.67, the printed value). Image-checked.

Summary: the plug-in expected loss in utility, for known Sigma, is N/(2 gamma T). The relative loss is N/(T theta^2). Both estimation errors together give a loss that is not additive, and the relative loss grows with N/T.

### 2. Optimal scaling c* of the plug-in tangency weights; comparison with the lab's one-asset c*

Two-fund class (eq. 40, p.635, PDF 15, image-checked): w = (c/gamma) Sigma_hat^{-1} mu_hat, with c a constant scalar. Quote: "where c is a constant scalar."

Expected utility (eq. 41, image-checked): E[U(c Sigma_hat^{-1} mu_hat / gamma)] = (c theta^2/gamma)(T/(T-N-2)) - (c^2/(2 gamma))(theta^2 + N/T) [T^2 (T-2) / ((T-N-1)(T-N-2)(T-N-4))], for T > N+4.

Optimal scalar (eq. 42, image-checked):

  c* = [ (T-N-1)(T-N-4) / (T(T-2)) ] * [ theta^2 / (theta^2 + N/T) ].

The first bracket accounts for the error in Sigma_hat. The second accounts for the error in mu_hat. Quote (p.635, OCR text, matches the image): "which is a product of two terms. If Sigma is known, then c* will consist only of the second term, which thus accounts for the estimation error in mu_hat. Similarly, the first term of c* accounts for the estimation error in Sigma_hat. Clearly, both terms are less than one."

Expected utility at c* (eq. 43, image-checked): E[U(w*_hat)] = (theta^2/(2 gamma)) [(T-N-1)(T-N-4)/((T-2)(T-N-2))] (theta^2/(theta^2+N/T)).

Note the bracket in eq. 43 has (T-2)(T-N-2), not T(T-2). Not a typo: it is the expected-utility factor, not c*.

Reduction to the lab's formula, N = 1 (my algebra, marked as my derivation):
- The first bracket of eq. 42 becomes (T-2)(T-5)/(T(T-2)) = (T-5)/T.
- The second becomes theta^2/(theta^2 + 1/T) = T theta^2/(T theta^2 + 1).
- So c*_KZ(N=1) = ((T-5)/T) * T theta^2/(T theta^2 + 1).

The lab's c = t^2/(t^2+1). If the lab's t is the sample t-statistic of the mean, t = sqrt(T) * mu_hat / sigma_hat, then t^2 = T * theta_hat^2 with theta_hat = mu_hat/sigma_hat. So the lab's c equals the second factor of eq. 42 with the true theta^2 replaced by the sample squared Sharpe ratio. The lab's c is the paper's mean-error factor evaluated at theta_hat.

Where it differs:
1. The first factor (T-5)/T is absent from the lab's c. It is the paper's Sigma-error factor. At T = 60 it is 55/60 = 0.917 (my arithmetic). The lab uses sample variance s^2 in the denominator, so the factor is absent only if the lab treats s^2 as known. The paper says it cannot be ignored (p.629, "the effects of estimation errors ... are not additive").
2. The paper's c* uses the true theta^2. Its feasible version replaces theta^2 with an adjusted estimator (eq. 51-53, p.639). Quote: "However, this estimator can take negative value so it is also an undesirable estimator of 9" (p.639, the unbiased estimator). The plug-in t^2/T is biased upward when T is small (p.637: "However, & can be a heavily biased estimator of 0^2 when T is small."). So the lab's plug-in t^2/(t^2+1) is not the paper's feasible rule.
3. Estimating theta^2 with t^2/T, the lab's plug-in, is one of the three classic-type shortcuts the paper compares. The paper's own estimated rule is in Table 2 and Table 3, row "Estimated optimal two-fund", and it is worse than its theoretical rule.

Quick check: N = 1 is not in the paper's tables except Table 1, which concerns the estimation loss.

### 3. Three-fund rule: weights and when it helps

Rule (eq. 57, p.642, PDF 22, image-checked): w_hat(c,d) = (1/gamma)(c Sigma_hat^{-1} mu_hat + d Sigma_hat^{-1} 1_N). The fund weights are proportional to Sigma_hat^{-1} mu_hat (sample tangency) and Sigma_hat^{-1} 1_N (sample global minimum-variance, GMV). The riskless asset takes the rest.

Optimal weights (eq. 59-62, p.643, image-checked on p.642 PDF 22):
- (59) c** = c3 * psi^2 / (psi^2 + N/T)
- (60) d** = c3 * ((N/T) / (psi^2 + N/T)) * mu_g
- (61) psi^2 = mu'Sigma^{-1}mu - (mu'Sigma^{-1}1_N)^2 / (1_N'Sigma^{-1}1_N) = (mu - mu_g 1_N)'Sigma^{-1}(mu - mu_g 1_N), and mu_g = (1_N'Sigma^{-1}mu)/(1_N'Sigma^{-1}1_N).
- (62) w** = (c3/gamma) [ (psi^2/(psi^2+N/T)) Sigma^{-1} mu + ((N/T)/(psi^2+N/T)) mu_g Sigma^{-1} 1_N ].

The constant c3 is the bracket of eq. 42, (T-N-1)(T-N-4)/(T(T-2)). I read this from the eq. 42 image, and the text of p.636 (OCR) says so; I did not image-check that line.

Quote, image-checked (p.642, PDF 22): "Since d** ≠ 0 unless μ_g = 0, this portfolio rule suggests the use of the sample global minimum-variance portfolio no matter what the true parameters μ and Σ are (except when μ_g = 0)." The "≠" symbol is from the image; the OCR reads "# 0".

Quote: "The higher N/T, the greater the investment required in the global minimum-variance portfolio." (PDF 22, image-checked.)

Quote: "Since c** > 0 whenever T > N + 4, investing in just the sample global minimum-variance portfolio is clearly suboptimal." (PDF 23, OCR only.)

Why it helps (PDF 21, p.641, OCR): quote "Intuitively, if there is parameter uncertainty, use of another risky portfolio can help to diversify estimation risk of the sample tangency portfolio. This is because, while both portfolios have estimation errors, their estimation errors are not perfectly correlated."

Expected utility of the three-fund rule (eq. 63, p.643, OCR only): the highest achieved so far under known-parameter formulas, unattainable in practice because psi^2 and mu_g are unknown. The feasible version (eq. 68, p.643) replaces psi^2 and mu_g by sample analogues with the unbiased correction (eq. 66-67). OCR only.

When it helps: the paper's Table 2 and Table 3 show it. The estimated optimal three-fund rule beats the estimated optimal two-fund rule for T >= 120 in the 25-asset case (Table 3, see §A5). In the 10-asset case, at T = 60 the two-fund rule is better than the three-fund rule (Table 2: -0.185 vs -0.343, OCR only). The GMV-only rule is the best at T = 60 in Table 3, which the paper reports on p.649.

### 4. Are correlated estimation errors across assets treated? Scope of the framework

Plain answer: the paper models estimation errors of the mean as correlated across assets, through Sigma/T. It does not model a separate common shock to all means. In particular, it does not consider a single shared level error with the covariance structure of a rank-one matrix.

Evidence:
- mu_hat ~ N(mu, Sigma/T) (eq. 13, p.626, PDF 6). The mean errors are correlated across assets with the same pattern as Sigma. This is the only correlation structure for the mean errors in the paper.
- The paper's expected-loss results (eq. 17, 23, 43, 63, 77) depend on the Wishart structure of Sigma_hat and on the normal structure of mu_hat with covariance Sigma/T. A shared level error with a different covariance is not covered.
- The paper argues the three-fund diversification works because the two funds' errors "are not perfectly correlated" (p.641, quoted in §A3). This claim is about the two funds, not about a common shock to means.

Perfectly correlated mean errors, my derivation (not the paper's):
- Suppose mu_hat = mu + delta * 1_N + e, with delta ~ N(0, v) a single level shock and e the usual noise with covariance Sigma/T. The noise e is still the paper's error. The shock delta is outside the paper.
- The plug-in weight error from delta is (delta/gamma) Sigma_hat^{-1} 1_N, which lies in the direction of the sample GMV portfolio. A shared shock moves the plug-in tangency weights along the GMV direction only.
- So the three-fund rule's d-component already loads on this direction, and the paper's d** (eq. 60) is the natural place where a shared shock would enter. I did not finish the algebra for the loss term with v > 0. I did not verify whether the paper's c** and d** formulas stay optimal when mu has a rank-one error. They do not follow from the paper's proof.
- The paper's Sigma-free mean error structure suggests the shrinkage factor psi^2/(psi^2 + N/T) would understate the error if all K books' mean errors share one level shock. The effective number of independent mean errors would then be smaller than K, and N/T is the wrong count. This is a hypothesis to test, not a result.

### 5. Numerical tables: one row, exact

Table 1 (p.631, PDF 11, image-checked). Column headers: N, T, mu_hat, Sigma_hat, Interaction, mu_hat and Sigma_hat. Panel A: theta = 0.2. Quoted row, exact:

  "10 60 416.67 42.99 387.46 847.12"

That is N = 10, T = 60, theta = 0.2. The columns are the percentage loss of expected out-of-sample performance due to mu_hat alone, Sigma_hat alone, the interaction, and the total. The check 416.67 + 42.99 + 387.46 = 847.12 holds. The paper's caption (p.631): "Panel A assumes the Sharpe ratio (θ) of the N risky assets is 0.2 and Panel B assumes θ = 0.4".

Table 2 (p.647, PDF 27, OCR only), 10 risky assets, gamma = 3, theta = 0.159 (p.646). Row "Estimated optimal three-fund", T = 60 to 240: "-0.343 0.053 0.051 0.107". Row "Estimated optimal two-fund", T = 60 to 240: "-0.185 -0.007 0.060 0.102". Row "Theoretical optimal two-fund": "0.044 0.088 0.122 0.150". Not image-checked.

Table 3 (p.650, PDF 30, OCR only), 25 risky assets, theta = 0.344 (p.646). Row "Estimated optimal three-fund", T = 60: "-0.022 0.600 0.849 1.002", T = 120 and 180 read within the same row. Not image-checked.

## B. What this means for sizing several books with a shared yearly level shock (my inference, not the paper's)

1. The paper's framework sizes a risky portfolio with a shrinkage factor on the mean, psi^2/(psi^2 + N/T) in eq. 59, and places weight on the GMV portfolio with d** in eq. 60. Both are derived under mean errors with covariance Sigma/T.
2. The lab's K books have well estimated covariance (median correlation 0.17, from the lab's context). Their mean errors are the paper's case, to the extent that each book's mean error has covariance proportional to Sigma/T. The shared yearly level shock is not that case. A rank-one error on all means is outside the paper's proof.
3. Working hypothesis to test (marked as hypothesis): the N in N/T should be replaced by the effective number of independent mean errors, which is at most K and may be near 1 when all books share a level shock. That would make the shrinkage factor psi^2/(psi^2 + K_eff/T) closer to 1 than the paper's formula, and the paper's formula would overstate the penalty. This runs against the intuition that a shared shock is worse. The sign is not settled by the paper. It needs a test with the lab's data, using a placebo that permutes years within books.
4. The lab's observed decay (about half in-sample level out of sample, shared by all books in the same years) is consistent with a common mean error. The paper says nothing about it. Its own remedy is the three-fund rule, which holds GMV. In the lab's setting, a GMV-like portfolio of the books is the natural analogue, since it does not use mean estimates.
5. Thorp's F* = C^{-1}(M - R) uses the sample mean M. The paper's eq. 62 is the analogue with shrinkage on M, and it says the shrinkage depends on the same psi^2 (eq. 61) that the lab does not estimate. Under a shared level shock, psi^2 is the squared distance between the mean vector and the GMV direction, so a level shock in the direction 1_N leaves psi^2 unchanged. This is a point worth testing.
6. Practical summary: do not apply the paper's N/T factor to the lab's K books without the effective-count argument. Use it as a benchmark, and test the shared-shock case with a placebo.

## C. What I could not find or verify

- The Rotman copy (erisk8.pdf) is 404 and not available. I used the Zhou-hosted scan of the published pages instead. Its pagination matches the JFQA pages (header on PDF 1: "Vol. 42, No. 3, Sept. 2007. pp. 621-656").
- OCR-only items: eq. 3, 17, 21, 23, 41-43 beyond the image check, 63, 66-68, and all Table 2 and Table 3 numbers. Image-checked items: eq. 40-44 (PDF 15), eq. 57-62 (PDF 22), Table 1 (PDF 11).
- The expression for c3 is read from the bracket of eq. 42. I did not image-check the sentence on p.636 that names it.
- The full loss formula with both estimation errors (eq. 23) is OCR garbled. I give its qualitative properties only.
- The one-asset reduction in §A2 uses the sample t-statistic t = sqrt(T) mu_hat/sigma_hat, which the paper does not state. My assumption, marked.
- The perfectly correlated case in §A4 is my own sketch. I did not complete the loss algebra and did not verify the optimality of c** and d** under a rank-one mean error.
- The paper's multivariate-t robustness (footnote 13, p.649) is stated but its results are "available from the authors", not in the paper.
- The Cambridge version was paywalled. I did not check whether the published pages differ from the scanned copy used here.
- The 2020 follow-up (Kan, Wang and Zhou, Internet Appendix) is a different paper. I did not use it.
