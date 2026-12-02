# Reader report: is the lab's 1/(1-kappa) the classic feedback result?

Read from legal copies. Equations checked on page images where the text layer was garbled. Not seen: the 1997 Mathematical Finance version of Frey-Stremme and the 1998 Applied Math Finance version of Sircar-Papanicolaou (only the earlier preprints were read). Schonbucher-Wilmott not read (see failures).

| Paper | Formula (copied) | Eq. no. | Sign convention | URL |
|---|---|---|---|---|
| Frey & Stremme (1995/97), Bonn SFB 303 DP B-310 | v·eta = [(1 - rho·phi) / (1 - rho·phi - rho·x·phi_x)]·eta; phi = hedge demand, rho = market weight | (3.15), p.12; from (3.13), p.11 | Amplified when hedge demand rises with price (phi_x > 0) against a normally sloped reference demand. Paper: "requiring the investor to sell shares of the underlying asset when its price declines and to buy when its price goes up" (p.2) | https://www.wiwi.uni-bonn.de/sfb303/papers/1995/b/bonnsfb310.pdf |
| Sircar & Papanicolaou (1996 rev. 1997 preprint) | v = -(D_y + rho·Phi_y) / (D_x + rho·Phi_x) | (2.10), p.8 | Same as above: amplified when rho·Phi_x > 0 against D_x < 0 | https://math.stanford.edu/~papanico/pubftp/feedback.pdf |
| Platen & Schweizer (1998, Math. Finance 8, 67-84, printed copy) | sigma(t,s) = -v / (gamma + xi'(t, log s)) | (1.7), p.6; (1.15), p.7 | Paper chooses gamma > 0 (1.19, p.9). Amplification needs gamma < 0 with xi' > 0 (writers' hedges) | https://people.math.ethz.ch/~mschweiz/Files/smile_sfb373.pdf |

All three multiply the diffusion coefficient (volatility), not the variance. A variance form would square the multiplier.

Checks: I rederived (3.13) to (3.15) by hand (G = D*f/x + rho*phi, clearing G = 1) and it matches. The printed (3.13) is -(dG/df)/(dG/dx)·(F/X)·eta.

## Agreement with the lab's form
- **Same algebra in all three.** Each gives 1/(1 - kappa) exactly within its own model. Mapping to the lab (lab price response dP(1/lambda + Gamma_d) = flow): Frey-Stremme and Sircar-Papanicolaou have lambda = -1/D_x and Gamma_d = -rho·phi_x (or -rho·Phi_x), so kappa = -rho·Phi_x/D_x. Platen-Schweizer has lambda = -1/gamma and Gamma_d = -xi', so kappa = -xi'/gamma.
- **Frey-Stremme differs in one place.** Its kappa is rho·x·phi_x / (1 - rho·phi). It uses the price elasticity x·phi_x, not raw gamma, and the hedgers' share rho·phi enters through the reference share (1 - rho·phi). The lab's kappa has neither.
- **Sircar-Papanicolaou matches after mapping.** It keeps the D_y term (income-to-price response), which the lab's F shock plays. No squared term.
- **Platen-Schweizer has no hedger-share term.** Its own sign choice (gamma > 0) gives damping, because its hedge sizes are nonnegative: "far more option writers than buyers will hedge their positions" (p.7). So its own model never reaches the kappa -> 1 regime.
- **The blow-up is not in these papers.** Frey-Stremme bounds the multiplier: "bounded below by the 'reference volatility' eta and bounded above by eta/K" (p.12). Its assumption (2.11) keeps equilibrium stable (p.8). The lab's divergence at kappa = 1 lies outside these assumptions.

## What the theory says about direction vs volatility
- All three predict volatility only (Platen-Schweizer also an implied-volatility smile). Each writes a drift: Frey-Stremme in the SDE (3.12), Sircar-Papanicolaou alpha in (2.11), Platen-Schweizer mu in (1.8) and (1.16). None interprets its sign as return direction. Platen-Schweizer remove the drift by Girsanov (p.7, after (1.16)).
- Frey-Stremme's "dynamic hedging is likely to have a destabilizing effect on prices" (p.2) concerns volatility, not direction. The lab's H = -Gamma_d dP is a volatility mechanism; any directional claim needs a separate argument.

## Empirical calibration of the impact parameter
- Frey-Stremme: no fit. Figures use rho = 10% (p.17). Footnote 8 says roughly 5% was formally insured before October 1987 (p.17).
- Sircar-Papanicolaou: no fit. Conclusions: estimating the fraction traded for portfolio insurance, "We are studying this at present." (p.34).
- Platen-Schweizer: no fit. It suggests fitting gamma to at-the-money implied volatilities (p.14). Its example uses v = 0.2, gamma = 0.5 (p.9), illustrative only.

## Hosts that failed
- core.ac.uk/download/198237948.pdf: HTTP 403 (not used).
- people.math.ethz.ch/~schweizer/: HTTP 404. The working copy is at ~mschweiz (used).
- Princeton collaborate record for Sircar-Papanicolaou: no PDF link.
- Schonbucher & Wilmott (2000): SIAM paywall. A Scribd copy exists but has no provenance; not used, not read.
- Frey-Stremme (MF 1997) and Sircar-Papanicolaou (AMF 1998): journal pages not used (paywall).
- Optional Frey (1998) "Perfect option hedging for a large trader" (WU PDF, legal) was read only briefly: eq. (2.2), psi = f·exp(lambda·alpha), with lambda < 0 attributed to Platen-Schweizer (1995). Page numbers not checked.
