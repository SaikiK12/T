# Scout: prediction and betting market plumbing, 2026-12-09

Read-only. No accounts, orders or credentials. No venue was accessed from France. Scratch: /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/sweep1209/pred/ (empty).

## 0. What the lab already holds (searched first)

- `seen_rounds.py --pages` for Polymarket, Kalshi, prediction, betting, longshot, rebate, Betfair, negative risk, settlement. Hits are dominated by room_20261125d/scout_prediction.md (28 and 21 Polymarket/Kalshi hits) and room_20261207 literature_edges_verified.
- The 11-25 scout already covered three candidates: maker rewards (Q1), cross-venue gap (Q2), ticket-size fee rounding on the longshot tail (Q3). Those are not re-proposed here.
- registry/methods.csv:99 (M098): prediction-market prices as signals, BLOCKED ("not legal for the owner").
- registry/methods.csv:263 (M291): Polymarket No-bias and favourite-longshot rows, BLOCKED (venue, region and wallet need the owner's yes).
- registry/methods.csv:59 (M058): Kalshi market making, BLOCKED (live recorder needs the owner's yes).
- docs/archive/literature_edges_verified_20261207.md:25 ("CRITIC KILL #2"): NegRisk multi-leg arbitrage named, status BLOCKED_FR_ACCESS. No registry row for NegRisk; no test.
- docs/archive/LEADS.md:104: "Prediction markets are not legal for the owner."
- grep of registry/methods.csv and docs/reviews/open_questions.md for "negrisk", "neg.risk", "multi-outcome", "betfair", "exchange": no prediction-market test row. M164 and M165 are marketing and tool rows only.
- Not searched in depth: ANJ promotional-strategy decisions (only met via search results, see candidate 2). I did not grep the registry for "promo" or "bonus".

## 1. Access for a French resident (the binding constraint)

- ANJ page, dated 25.02.2026, https://anj.fr/prediction-market-platforms-illegal-france-and-potentially-risky-users: "In France, these sites are not authorised and are considered illegal gambling services." The page names Polymarket as a probable unauthorised service ("could be regarded as unauthorised gambling"). For Kalshi it says only that it "has also implemented such a system" (geoblocking), not that it is illegal. No penalty on users is named; the ANJ "is calling on users to exercise caution."
- Polymarket geoblock page (per 11-25 scout, primary): France is "Close-Only" ("Users can close existing positions but cannot open new ones").
- Kalshi: lab card SRC1103-028 says France is a "Restricted Jurisdiction" in the member agreement. I did not read the PDF (the Kalshi fee-schedule PDF returned HTTP 429 twice, and I did not retry more).
- Betfair exchange: no evidence found that its exchange holds an ANJ licence. My search returned only unrelated Betfair news. Unverified; the ANJ operator list was not fetched. Treat as not available until the list is read.
- ANJ-licensed sports operators do exist (e.g. decisions on bet365/Hillside, Betsson, NetBet, Betclic in search results), but they are fixed-odds bookmakers, not exchanges.

## 2. Candidate questions

### Candidate 1. NegRisk conversion: does the sum of outcome prices in a multi-outcome event stay at 1 after conversions?

- Question: in a NegRisk event, does the sum of Yes prices across outcomes deviate from 1 by more than fees and conversion friction, and for how long?
- Mechanism: the rule that forces the link. Primary: https://docs.polymarket.com/advanced/neg-risk, quote: "A **No share** in any market can be converted into **1 Yes share in every other market**"; and "Conversion is atomic." It does not state a fee or a reversal, so the reverse conversion is unknown. Who must trade: a holder of No in one outcome who wants Yes in the others, or an arbitrageur when the sum is off. Constraint: capital and gas at conversion; the rule sets the peg, the book sets the price.
- Lab coverage: literature line only (docs/archive/literature_edges_verified_20261207.md:25), BLOCKED_FR_ACCESS. No registry row, no test, no rung climbed.
- Data needed: Polymarket gamma market list with outcomePrices and the event grouping (tested 11-25 by the prior scout; endpoint https://gamma-api.polymarket.com/markets?limit=100&active=true&closed=false returned HTTP 200). Book depth: CLOB, not tested.
- Cheapest decisive observation: from the gamma snapshot already in the 11-25 scout's method, compute for each NegRisk event sum(Yes) - 1 across 50 events, at several times of day. Read-only, no trade. Cost: under one hour of code.
- Fermi size (assumed, range): the arbitrage the paper describes is in the USD 40M range over one year (Saguillo et al., quoted in docs/reviews/room_20261201/quants_small.md:22). For a 2,000 EUR stake the net share is assumed at 0-1% of the year, i.e. 0-20 EUR/yr before fees. Market size assumed; not measured here.
- Kill result: sum deviations, net of fees and conversion, are within the bid-ask spread on at least 90% of snapshots.
- Value for the owner: zero while France is close-only (the rule cannot be traded). Useful only as a benchmark of how efficient the peg is.
- Probability it is worth a test: low (about 20%, assumed), because the lab's owner cannot trade it and the peg is widely arbitraged.

### Candidate 2. ANJ promotional rules: is a licensed French bookmaker's promotion (free bets, boosts) a rule-set payer that a retail client can use legally?

- Question: do ANJ-approved promotional strategies of licensed operators (bookmaker, not exchange) create a fixed-value payment that a French client can collect net of wagering requirements?
- Mechanism: the operator's own promotion, governed by an ANJ decision. Primary: the ANJ decisions for promotional strategy, e.g. https://anj.fr/sites/default/files/2025-12/Décision n°2025-187 stratégie promotionnelle BETCLIC.pdf and the BETSSON one (n°2025-188), both found by search and NOT yet read. Who must trade: the operator pays a promotional credit to win turnover; the client must meet a wagering rule. Constraint: the rollover and the odds floor set in the decision.
- Lab coverage: M164 (docs/archive/METHODS_QUEUE.md:228) covers "comment-gated guides, prop-firm promo, 'liquid prediction markets'" as marketing only; no row tests the ANJ promo rule. Not fully checked beyond that.
- Data needed: the two ANJ decisions (read them; PDF, not yet fetched), the operator's published odds for one week (public pages, not tested).
- Cheapest decisive observation: read the wagering and odds rules in the two decisions; compute the expected cost of the rollover at the published odds for one reference bet. Desk work only.
- Fermi size (assumed): a promotion of about 20-50 EUR per client, a few per year. For a 2,000 EUR stake the value is about 0.5-2% a year at best, assumed; not measured.
- Kill result: after the wagering turnover at the published margin, the expected cost is at or above the credit for every reading of the decision.
- Value: low to modest, but it is the only candidate in this family a French client can legally use. Probability it pays net: low (about 15%, assumed); bookmaker margins are typically larger than promo credits.

### Candidate 3. Resolution-dispute timing: is the 2-hour UMA challenge window a forced-flow clock that a non-trading observer can measure?

- Question: after a Polymarket proposal, does the 2-hour challenge window create a predictable price move, and is the bond size (about 750 pUSD per the resolution page) enough to deter disputes?
- Mechanism: the settlement clock. Primary: https://docs.polymarket.com/concepts/resolution, quotes: "After a proposal, there's a 2-hour challenge period where anyone can dispute the outcome."; bond "typically $750 pUSD". Who must trade: holders who need to exit before a disputed outcome; the constraint is the clock and the bond.
- Lab coverage: nothing found in registry or open_questions (grep for "challenge", "UMA", "resolution" and "dispute" was not run in full; the 11-25 scout quotes the page, so the page is known to the lab).
- Data needed: resolution-proposal timestamps from the public gamma or CLOB endpoints (not tested).
- Cheapest decisive observation: list 30 resolved markets and their proposal-to-finalisation times and price path, read-only.
- Fermi size (assumed): settlement windows are a few hours per event; the flow is small. 0-0.5% a year for a 2,000 EUR stake, assumed.
- Kill result: no price move in the challenge window beyond the spread on at least 90% of events.
- Value for the owner: zero while France is close-only. Probability of a usable effect: low (about 15%, assumed).

## 3. Ranking (value x probability / cost, all assumed)

1. Candidate 2 (ANJ promo rules): the only one a French client can use legally; cost is reading two PDFs (about 1 hour). Value small, probability low.
2. Candidate 1 (NegRisk sum): higher value as a benchmark and a rule the lab has only seen in a blocked line; cost about 1 hour of code on gamma data already known to work. Not tradeable for the owner.
3. Candidate 3 (resolution clock): cheap but low value and low probability; the owner cannot trade it.

Bottom line: under the ANJ position, no prediction-market trade is available to a French owner with 2,000 EUR. Only candidate 2 is legal, and it is an unread decision.

## 4. What I could not check

- The Kalshi fee schedule PDF (HTTP 429) and the Kalshi member agreement PDF; the Kalshi France restriction rests on the lab's card.
- The ANJ operator list for Betfair (not fetched; search gave nothing).
- The two ANJ promo decisions (found by search, not read).
- Polymarket CLOB book, prices-history and proposal endpoints (not tested).
- All market-size figures are assumed; none was measured in this scout.
