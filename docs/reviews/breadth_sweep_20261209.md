# Breadth sweep of 2026-12-09: four families, and what they change

The owner, 2026-12-09 15:53: "continue but try to have the same mind as gemini if it indeed gave you more ideas for
lanes". Gemini's way was breadth: many candidate lanes at once, several bots running in parallel. The lab's way to get
that without the 0-for-10 record of price patterns is CLAUDE.md rule 7: one breadth sweep a day, Haiku scouts in four
families of structural payers, each candidate with a primary source, the data and the cheapest observation.

Four scouts ran in parallel (DeFi credit, EU retail plumbing, prediction markets, crypto exchange plumbing), plus a
reader for R550's dates. Each first listed what the lab already has (`seen_rounds.py --pages`, `methods.csv`). All
sizes below are theirs and **assumed**; no yield was measured. Their rule quotes are fetch-extracted by a small model
and must be read on the page before they move anything, except where "verified" says I read it myself.

## The one finding that changes something now: the owner's cash is not 4.13 %
- **Verified** (the Banque de France release of 15 July 2026, text saved by the scout): "€STR moyen à 1,95 % de
  janvier à juin 2026, le taux du livret A ressortant de la formule est de 1,7 %. Celui-ci est en légère hausse par
  rapport au taux actuel de 1,5 %"; the LEP stays at 2.5 %.
- The lab's cash line, 4.13 % a year (1.13 bp a day, 0.23 € on 2,000 €), is a **US T-bill**
  (`docs/reviews/yields_20261203.md:8`, which already says the owner's euro cash earns less). The strategy book called
  it "le livret" (`STRATEGY_BOOK.md:74`); corrected today.
- **For the owner in euros:** Livret A 1.7 % (tax-free, capped) is **0.47 bp a day, 0.09 € on 2,000 €**; €STR 1.95 %
  is 0.53 bp a day. A USD-earning book held by a euro investor earns about the T-bill minus the €/$ rate gap if hedged.
- **What does not change:** the frozen bars (1.13 and 1.52 bp a day) inside PREREGs already registered. From now on,
  a message to the owner gives both cash lines, the dollar one and the euro one.

## The candidates, triaged (value × probability ÷ cost; probabilities assumed, from the family base rates)

| # | Candidate (family) | Payer and rule | Data | Cheapest observation | Size (assumed) | Triage |
|---|---|---|---|---|---|---|
| 1 | Launchpool / HODLer airdrop first-day sell flow (crypto plumbing; extends M297) | farmers who receive a new token on a schedule and sell it | Binance announcement catalogue, keyless (catalog 48: HTTP 200, 2,315 articles); `data/events/listings` held | the airdrop-listed tokens' first 1, 7, 30 days against the lab's matched new-listing shorts (R188/R189 NULL) | 1-4 events a month; squeezes | **Queue, P low.** New only in the airdrop split; the listing short it refines was NULL twice |
| 2 | OKX and Binance quarterly settlement window, 30-min index average at 08:00 UTC (crypto plumbing) | expiring-futures holders and hedgers | OKX instruments keyless (HTTP 200; expiries at 08:00 UTC); Binance dapi geo-blocked (451) | 8 past OKX expiries before 2026-11-18, perp return 07:30-08:00 against non-expiry Fridays | 0-0.2 € an event on 2,000 € | **Queue, P low.** Deribit's version was NULL (M303); the rule texts conflict (30 min against 1 h) and must be read first |
| 3 | Euronext rebalancing-day closing auction (EU plumbing; M222 was skipped for data) | index trackers trading the net weight change at the close | none held: no EU close series; Yahoo 429, stooq refused | 20 review dates, close-to-next-open of adds and deletes against a sector control | 0-0.5 bp a day on 2k-50k € | **Blocked for data.** Euronext's playbook (read by the scout): closing auction weight 25 % on standard days, 54 % on rebalancing days; imbalance €713m a day against €315m |
| 4 | Polymarket longshot bias against event grouping (prediction; refines M291) | equal-weight longshot buyers | data-api v2/trades (HTTP 200), gamma (200); nothing held | per-contract against per-event return of trades under 10c on resolved markets | 0.5-5 bp a day, if real | **Research only.** France is close-only on Polymarket and the ANJ calls such sites unauthorised; the paper's own sign flips with grouping (abstract only, body unread) |
| 5 | Kalshi maker-taker transfer net of its fee formula (prediction) | immediacy takers | trades endpoint 200; fee schedule 429 | taker gross and net by price bucket | a few bp a trade | **Research only.** Kalshi restricts France; the lab's "72M trades" figure has no source in the lab |
| 6 | Aave v3 utilisation-kink supply spikes (DeFi credit) | leveraged borrowers paying slope 2 | Aave GraphQL 200; the lab's DefiLlama capture of 2026-11-12 | hours above optimal utilisation and the supply rate then, against cash, after a deposit's lag | 10-60 h a year | **Drop for now.** A rate capture, not a forced payer; vaults rebalance first |
| 7 | crvUSD peg-linked rate; Morpho liquidation incentive; Sky PSM fees (DeFi credit) | debt holders; liquidated borrowers; arbitrageurs | none held | — | near zero for the owner | **Drop.** The forced side is a debt holder, a bot or a governance fee |
| 8 | Amundi CAC 40 2x daily reset; turbo knock-out hedges (EU plumbing) | swap dealer; issuer | none held | prospectus first | negative for holders | **Drop.** Mechanism assumed; known flow |

**R550's dates** (reader): UST first fell below $0.90 on 2022-05-09 (secondary sources agree on the Monday; the run's
length is not established); USDN printed $0.83 on 2022-04-04 and $0.88 on 2022-05-11 (CoinDesk, citing Messari).
DefiLlama lists UST as "TerraClassicUSD" (id 3, gecko_id `terrausd`, the id its price code hard-sets to 0) and USDN as
id 12. Neither date settles a seven-day run: R550's coverage table must use the daily series, and Liu, Makarov and
Schoar (NBER w31160) is the source to read in full (the reader's fetch timed out).

## What this sweep says about the search itself
- **Four families, no candidate above "queue".** Each family's best idea is either a refinement of a NULL (1, 2), blocked
  for data the lab cannot fetch keyless (3), or out of the owner's reach (4, 5). This matches the lab's base rates:
  structural payers are found by reading one venue's rule closely (R507/R508), not by listing many.
- **The breadth that pays here is not more candidates but more forward lanes on rules already read.** Gemini's useful
  instinct was "many bots running". The lab has 30 workflows; the new Pendle recorder can carry a forward PT book with
  no new robot (R552, next).
- **The next sweep** should go deeper in one family a day rather than four shallow ones: read the venue rule pages in
  full (OKX settlement, Binance HODLer), which the scouts could only quote from search snippets.

**Correction (2026-12-09, later):** the USDN line above dates a 2-day dip (2022-04-04), not a failure under R550's
rule. USDN's run below $0.90 for 7 days or more starts 2022-12-01, and UST's by 2022-05-11
(`docs/reviews/room_20261209/reader_ust_usdn.md`, with the paper's quote checked on the PDF).
**R552 not opened:** R551 read OPEN, and R549's PREREG gives a forward lane to PROMISING only. The recorder keeps
running as a survivorship-free record, with no lane attached (`experiments/pendle_pt_fix_v1/FINDINGS.md`).
