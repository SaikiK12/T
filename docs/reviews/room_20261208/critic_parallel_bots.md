# Critic: the "Bots en parallèle" paragraph (STRATEGY_BOOK §0), 2026-12-08

A Haiku critic read the paragraph before it reached the owner (read only; it wrote nothing under the repo). Its
table is below, condensed, with my verdict on each row. The paragraph was corrected before its first commit.

| Claim | Critic | Evidence it quoted | My verdict and change |
|---|---|---|---|
| A4 2.13 bp/day in sample | ok | `docs/reviews/yields_20261203.md` A4 row, "2.13 bp"; 7.77%/yr ÷ 365 | kept |
| A4 0.22 bp/day "sur 47 jours non vus" | wrong | `experiments/gap_breadth_ext_v1/FINDINGS.md:20`: the ten-pair row excludes "the seen pairs" (Kraken+HL, Deribit+HL) | accepted: "hors échantillon … deux des 12 paires déjà vues via R508 et R519" |
| Cash 1.13 bp/day | ok | yields table, Cash row | kept |
| "Ce qui fixe la taille de la mise est le saut" | unsupported as stated: true for Kraken + Hyperliquid only | `docs/reviews/reading_chain_20261203.md` §8, "The venue failure binds"; `docs/LESSONS.md` "for Kraken + Hyperliquid" | accepted (I had found the same and narrowed it before the report came back) |
| Citation `reading_chain_20261203.md:187` | ok, span 187-188 | the sentence runs over two lines | accepted |
| "cinq livres … passent par Hyperliquid" | incomplete: A4 also has Hyperliquid pairs | STRATEGY_BOOK A4 card, "× Binance, Gate, Hyperliquid, KuCoin" | accepted: "six livres … au moins une jambe sur Hyperliquid : A1, A2, A4 (en partie), B1, B3, HLP" |
| Same-venue bots do not reduce the jump | ok, citation missing | yields table, A1 at 1.5x: "a venue failure takes the whole deposit on that venue at once" | accepted: quote added |
| "Plusieurs livres multiplient un avantage, ils n'en créent pas" | unsupported (no measurement) | — | accepted in part: rewritten as the arithmetic identity it is (a portfolio's mean net is the weighted mean of its books' nets; parallel books smooth the curve and allow more leverage at equal risk, they do not raise the mean at equal leverage) |
| The owner's words in quotation marks | wrong: a paraphrase | `docs/OWNER_LEDGER.md`, 2026-12-08 19:01 UTC | accepted: quoted verbatim |
| 35 paper lanes: 16 flow, 12 carry, 7 others (bot commits 12-06..12-08) | ok, exact | `git log --since=2026-12-06 --author=github-actions`: flow (R200, R214-R225, R448, R449, R451) 16; carry 12; R371, R457, R459, R463, R467, R498, R530 | kept |

Weakest link (critic): the "non vus" framing and the venue count, both corrected.
