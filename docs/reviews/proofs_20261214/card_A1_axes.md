# Card A1 (Kraken + Hyperliquid carry), proved axis by axis (2026-12-14)

**Why.** The owner, 2026-12-14 19:54: "vérifie empiriquement tes trucs… prouve tout sur chaque axe ; t'as maintenant
patchright comme MCP." Card A1 is the only card with a stake attached (`docs/strategies/STRATEGY_BOOK.md:63-78`, stake 1:
2,000 €). Each row below names the kind of proof (CLAUDE.md rule 14):
- `page`: the venue's own page, read in full in the patchright browser today;
- `record`: raw data or an API record, with its file;
- `run`: a command I ran, with its output (`proof_a1_run.txt`, from `scripts/proof_a1_axes.py`);
- `assumed`: none of these.

No forward data was read: every data file is cut at 2026-11-18, and the instruments record holds margin and listing
fields only, with no prices and no funding.

## Numbers table

| # | Axis | Claim on the card or in the lab | Proof | Evidence | Verdict |
|---|---|---|---|---|---|
| 1 | Mechanism, Kraken | Kraken's funding has no interest term, so it has no floor | page + record | EEA spec page (support.kraken.com/articles/perpetual-contract-specifications-for-clients-in-the-eea, "Last updated: November 13, 2026"): "the Funding Rate is computed as the time-weighted average premium, and standardized to a per-hour basis"; "there is no "dampening" of rates done in this model: if a 1 hour computed rate is near 0, then it will pay out non-0 value even if it is de minimis". Prints: 0.0015% of 1,430,533 within 1e-9 of 1.25e-5 (run §1) | **Proven.** Before today it rested on the absence of a word on a page (`docs/reviews/kraken_funding_check_20261208.md:4-6`) |
| 2 | Mechanism, Kraken detail | (not in the lab) | page | "The Average Premium is calculated as the average of the mid 30 values recorded from the above 60 observations", weighted by 1/8; premium of the Impact Mid against the index | New: a trimmed mean of minutely premia. It changes no test; it is how a one-minute spike is damped |
| 3 | Mechanism, Hyperliquid | HL pins at a floor of 0.01% per 8 h | page + record | hyperliquid.gitbook.io/hyperliquid-docs/trading/funding: "interest rate component is predetermined at 0.01% every 8 hours, which is 0.00125% every hour"; "F = Average Premium Index (P) + clamp (interest rate - Premium Index (P), -0.0005, 0.0005)". Prints: 51.84% of 4,997,466 sit exactly at 1.25e-5 (run §2) | **Proven** |
| 4 | Cap, Kraken | ±0.5% an hour | page + record | Page: "Permissible range per 1 hours: [-0.5%, +0.5%]***". Record: `maxRelativeFundingRate` is 0.005 or 0.01 on A1's contracts (run §4); prints reach 0.02 (run §1; DEXE, `kraken_funding_check_20261208.md`) | **Proven with an exception:** the cap is per contract, up to 1% in the API and 2% in the prints |
| 5 | Cap, Hyperliquid | ±0.5% an hour, the same for every asset | page vs record | Page: "Funding on Hyperliquid is capped at 0.5%/hour… The funding cap and funding interval do not depend on the asset." Prints: 613 above it, in 75 coins, the last on 2026-09-08, up to 2.94% (run §2) | **Contradicted by the prints, cause not shown.** Assumed cause: pre-launch "hyperp" markets, which use another formula. No A1 rule reads the cap |
| 6 | Data, Hyperliquid | Funding files hold live markets | run | 651,136 prints of exactly 0 (13.0%), mostly delisted coins whose files keep hourly zeros (STRAX, FRIEND, OX, NFTI, SHIA) (run §2) | **A trap for any census of HL funding** (the same as Q14 on HIP-3). For A1 it did not bite: of 238 R508 trades, none spent over 50% of its window at zero, one over 5% (CHILLGUY, 7.3%) (run §3) |
| 7 | Fees | Kraken taker 5 bp, HL taker 4.5 bp | page | kraken.com/pro/fees, tier 1: futures maker 0.02%, taker 0.05%. HL fees page, tier 0: taker 0.045%, maker 0.015% | **Proven** at the entry tier |
| 8 | Cost at size | 15-20 bp a side with fees on thin books | run (earlier) | `experiments/xfund_eea_v1/FINDINGS.md:79,85`, measured from Kraken books at $1,000 | Proven in R508; break-even about 79 bp (`docs/reviews/recost_20261130.md`, kraken+hyperliquid row) |
| 9 | Access, Kraken | Kraken PF_ perps are offered to an EEA retail client | page + record | Eligibility page (updated December 11, 2026): "Fully verified", an "on-platform questionnaire", a TIN. The EEA spec page lists all 111 A1 contracts. Record: `countriesBanned` holds only GB, never FR; "europa" is in `platformsPermitted` for all 106 A1 contracts listed today (run §4) | **Proven for the platform.** The geographic list itself was not found on any page; the owner's own account and the questionnaire decide |
| 10 | Margin, Kraken | Maintenance 5%, so 1.5x leaves a 59% distance | page + record | Margin page (updated October 30, 2026): Classes A-E start at 10% IM, 5% MM; Class F has no first level (5x, 10% MM). The EEA spec page puts A1's 111 contracts in A 16, B 33, C 11, D 30, E 21, F 0. Record: 83 A1 contracts carry an explicit "europa" retail schedule, all at 5% (run §4); 23 carry only the "dlt" schedule (50%/25%) | **Proven by the EEA page.** The API is incomplete for 23 contracts; the page, the EEA entity's own, wins. The page labels leverage "Max Pro Leverage"; a retail cap below 10x would not bind at 1.5x |
| 11 | Collateral | Euros as collateral on Kraken | page | Collateral page (October 30, 2026): "Euro EUR 0% 0.0%" (haircut, conversion fee); "Interest and auto-conversions can apply to unrealized losses uncovered by USD" | **Proven**, with a cost not modelled: interest on USD losses carried against euro collateral |
| 12 | Venue risk, Kraken | (not on the card) | page | FAQ (November 27, 2026): no claw-backs; an unfilled liquidation "goes through an orderly unwinding process that attempts to first assign it to a market maker and then terminate to avoid system losses as a last resort". Spec page: Kraken may "settle any contract at any time and without warning" | **New risk named:** a winning leg can be terminated, leaving the other leg naked. The card's exit rule covers a withdrawn contract, not a terminated position |
| 12b | Venue risk, Hyperliquid | (not on the card) | page | hyperliquid.gitbook.io/hyperliquid-docs/trading/auto-deleveraging ("Last updated 1 year ago"): when an account goes negative, "the users on the opposite side of the position are ranked by unrealized pnl and leverage used… Those traders' positions are closed at the previous mark price" | **New risk named, the same shape as row 12:** a winning HL leg can be closed by ADL, leaving the Kraken leg naked. Rank rises with profit and leverage, so a 1x leg ranks low but not out |
| 13 | Venue risk, delisting | (not on the card) | record | 5 of 111 A1 contracts are no longer listed on 2026-12-14: ACE, PEOPLE, PIXEL, PNUT, USUAL (run §4). The EEA page (November 13) still lists PIXEL and PEOPLE | Measured: about 5% of the universe in a year. The page lags the API |
| 14 | Access, Hyperliquid | Reachable from France | page + record | Terms (app.hyperliquid.xyz/terms §1.6): "Restricted Persons" are those in "the United States of America or Ontario, Canada" and sanctioned territories; France is not named. §1.3: neither the interface nor Hyperliquid is licensed by any regulator. AMF blacklist export of 2026-12-14 (data.gouv.fr, 3,578 rows): no row names Hyperliquid (run §5) | **Proven that no rule found bars it; not proven lawful.** §1.9 puts that judgment on the user |
| 15 | Name risk | The venues are not blacklisted in France | record | AMF export: Kraken 2 rows, both lookalikes ("Prénom.nom@kraken-ai.net", Usurpation; "www.krakenaccess.com", 2018); OKX 4 and Binance 4, all impersonations (run §5) | **Proven:** only impersonators are listed |
| 16 | Tax | 31.4% flat on the year's net, art. 150 ter CGI | page (earlier) + assumed | Art. 150 ter read in BOFiP on 2026-11-24 (`docs/reviews/answers_20261124.md:20-27`). The 31.4% rate comes from secondary sources. Légifrance answered with a Cloudflare human check today, which I did not try to pass | **Regime proven; rate assumed** (30% or 31.4%, 1.4 points of the gain) |
| 17 | Edge, decay | About −30% of the level a year | run (today) | The card's figure had no measurement behind it (critic, `docs/reviews/room_20261201/critic_quants_page.md:167-168`). Measured today on R525's daily nets by pair (run §6): on the 8 pairs with 4-6 years (Bitfinex and Deribit against Binance, Gate, HL, KuCoin), the linear slope is −1.1 to −5.3 points a year, a median of −33.6% of each pair's mean level. All four Bitfinex pairs are negative in 2026 (−1.8 to −7.6%/yr); the Deribit pairs sit at +2.7 to +4.0 | **Measured on the other floorless venues; not measurable on Kraken** (one year). A linear slope over 4-6 points per pair, in sample. It supports the −30% as a prior, no more |

## Another lane's fee, read the same way
- R555 (BNSOL/SOL forward read) charges 7.5 bp a side (`experiments/lst_fwd_v1/PREREG.md:109`). The earlier reader
  took it from a fetch tool's extraction (`docs/reviews/room_20261208/reader_binance_lst_fees.md:3`). Read today in the
  browser, binance.com/en/fee/trading: "Regular User < 1,000,000 USD or ≥ 0 BNB 0.100% / 0.100%", "BNB 25% off"
  "0.07500% / 0.07500%". **Proven by page.**

## What changed today
- Two links of the card's "weakest link" cell are closed: the Kraken formula (rows 1-2) and the EEA margin (row 10).
- Three risks enter the card: position termination on Kraken (row 12), ADL on Hyperliquid (row 12b), each of which
  can leave one leg naked, and delisting at about 5% a year (row 13).
- One data trap is named for every HL census: hourly zeros after delisting (row 6). A1 is not affected.
- One page is contradicted by the venue's own prints (row 5). It changes no A1 rule.

## What could invalidate this page
- Pages change. Each row quotes the "Last updated" line read today; the rule-watch item of the playbook re-reads them.
- Row 9 proves the platform offers the contracts to EEA clients. It cannot prove that this owner's account passes the
  questionnaire.
- Row 14 is the absence of a ban, not a permission.
- Rows 1-6 read data cut at 2026-11-18. The sealed forward window is not touched.

## Room
- Proofs were read by me in the browser; the critic's report is `docs/reviews/proofs_20261214/critic_card_A1.md`.
