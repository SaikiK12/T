# Method dossiers: one file per method, read before its next test

Owner, 2026-12-02: "bien trop sûr de tes démarches… pas assez ambitieux sur chacune des méthodes… pas assez précis…
lire des livres dessus… les retenir". CLAUDE.md rule 16 and L080.

A method is a ladder of versions, from the cheapest that runs to the most precise the field knows. A result names
its rung, and a null closes that rung only. Each dossier holds:
1. **The original source**, read in full, with its exact definition, sign conventions and units, and what its own
   evidence does and does not show.
2. **The best book or paper on the mechanism**, read in full, with the one equation or table that matters copied and
   checked on the page.
3. **The field's precise variants**: what practitioners and the best papers actually compute.
4. **Every lab test**: its id, target, horizon, venue, model choices and verdict, with the path to its FINDINGS.
5. **The ladder**: each rung, whether it was climbed (and by which test), the data it needs (held or its source), and
   the next rung to climb.
6. **What is retained**: one line per thing learned, so that a compressed memory finds it here.

The open step reads the dossier of the method at hand, and a message to the owner never calls a method "closed" until
its dossier shows the field's best version tested, or says why it cannot be.

**Note (2026-12-07, Claude):** the rows for vaults, flow, calendar_weekend, forced_flows and xsec_micro came with
commit 8d539fca8 (another agent on the owner's account). Their dossiers are not in the repository, and their numbers are
not verified here. Two are contradicted by held files: Book B on the coins Hyperliquid lists made −0.72 bp a day (R448,
`experiments/flow_hl_v1/FINDINGS.md`), and LAB and BEAT carry 42% of its holdout gross (`experiments/venue_gap_v1/FINDINGS.md`,
L092); the vaults clear the bar in sample only (gate 0; `docs/reviews/approach_yield_20261203.md` §6).

| Method | Dossier | Rungs climbed / known | Next rung |
|---|---|---|---|
| House, LP and market-maker vaults (HLP, LLP, LIT+LLP, GMX GM, JLP) | [vaults.md](vaults.md) | 3 of 7 (a–c); **clears 1.52 bp/day in 2026** (`1.97–2.96 bp/day`) | d: multi-house crash-correlation matrix & joint DD; f: vault + stress-dislocation barbell to hedge cascade tail (`LLP −5.35%`) |
| Positioning, crowd divergence and orderflow (Book B `top_vs_crowd`, Book A, X2, OFI) | [flow.md](flow.md) | 2 of 7 (a–b); **Book B neglected OOS survivor** (`+16.27–17.60 bp/day at 3x` holdout, `+19.20 bp/day` at +1h delay) | b/c: decide Book B standalone on clean forward gate-1 (R200/R215/R451/R458) & port Binance signal → Hyperliquid/Lighter 0-fee execution; d: component decomposition |
| Closed-market oracle fades, weekend gaps and calendar flows (B3, B2, Asian/US, Ondo W1, TLT EOM) | [calendar_weekend.md](calendar_weekend.md) | 2 of 7 (a–b), c in progress (`B3 +22–52 bp/wknd`, `B2 +33.3 bp/wknd at 3x`) | c: real-book executable spread check (`claude-xyz-books.yml`); d: Ondo 24/5 vs 24/7 mint-gate; e: cross-venue weekend parity arb (xyz vs Lighter) |
| Forced flows, settlement hops, unlocks and stress dislocations | [forced_flows.md](forced_flows.md) | 2 of 6 (a debunked, b `+15.8 bp/hop at 3x`), c partial (`+2.86%/event`, −40% tail) | d: multi-crash (2021–2026) PREREG of cross-venue stress-dislocation convergence (`+176.7 bp` median / `+508.5 bp` mean on 2025-10-10 `open[+1h]`); e: M304 ETF 15:00–16:00 fix; c: cliff unlocks with stops |
| Funding carry on perpetual futures (and dated futures, settlement hops) | [carry.md](carry.md) | 7 of 14 (a–f, i); g in discovery; h on Kraken: R513's saving not reproduced on executions (R545 ARTIFACT); at 1 h open until the 00:00 book is rebuilt; R546 re-reads R514 | a forward paper lane of the NW re-choice at taker cost (R542 CLEARS_CASH at $250); C1 KuCoin resting orders (now verified L088-clean); g: HMRW's exact convergence rule on 2024–26 at maker cost; j: interest-term fair value |
| Dealer gamma (GEX) and signed option flow | [gex.md](gex.md) | 5 of 14 (a–e), f in part | h: signed flow to implied and realized volatility (Alexander et al.'s target), mixed with gamma; g: the hedging venue (Deribit futures, not held); j: zero-gamma flip distance |
| Cross-sectional factors, microstructure, charts and ML meta-labeling | [xsec_micro.md](xsec_micro.md) | 4 of 7 (a–c **CLOSED**: charts 0/20, naive taker micro 0/7, weekly straddles cost-killed; d ran with `factors.rs` NW-t bug, now fixed) | d: re-check low-turnover liquidity-tier residuals (M017/M178) on fixed engine; e: cross-venue Binance→Lighter/HL zero-fee OFI; f: multi-book leg netting (M2) |

