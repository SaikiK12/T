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

| Method | Dossier | Rungs climbed / known | Next rung |
|---|---|---|---|
| Dealer gamma (GEX) and signed option flow | [gex.md](gex.md) | 5 of 14 (a-e), f in part | h: signed flow to implied and realized volatility (Alexander et al.'s target), mixed with gamma; g: the hedging venue (Deribit futures, not held) |
| Funding carry on perpetual futures (and dated futures, settlement hops) | [carry.md](carry.md) | 7 of 14 (a-f, i); g in discovery; h on Kraken: R513's saving not reproduced on executions (R545 ARTIFACT); at 1 h open until the 00:00 book is rebuilt; R546 re-reads R514 | a forward paper lane of the NW re-choice at taker cost (R542 CLEARS_CASH at $250); g: HMRW's exact convergence rule on 2024-26 at maker cost; j: the interest-term fair value |
