# Scout: payers that exist because the holder is small (room, 2026-12-22)

Status: PARTIAL. Lab search done; 6 families looked at, 4 with a primary or near-primary page read, 2 only by search snippet. Every number not read on a primary page is labelled **assumed**. Cash hurdle used: 1.13 bp/day = 0.226 EUR/day on 2,000 EUR (from the brief).

## 0. What the lab already has (seen_rounds.py --pages, not repeated below)

| Words | Hits (file) | Bearing on this scout |
|---|---|---|
| odd lot, tender offer, SPAC, closed-end, rights issue, warrant, merger | none (merger: docs/reviews/room_20261201/miss_151_a.md, options only) | none: the small-capital corporate-action families are untouched |
| Euronext | scout_eu_retail.md, scout_eu_etps.md, scout_rates_plumbing.md, breadth_sweep_20261209.md | closing auction blocked for data; PEA and French retail access "not found" (scout_eu_etps.md:45) |
| PEA | scout_eu_etps.md | eligibility of ETPs not found; not re-searched here |
| turbo | breadth_sweep_20261209.md, docs/archive/SOURCES.md | not relevant |
| bonus, airdrop | many crypto hits (reader_okx_hodler, scout_supply, scout_defi_*) | crypto bonus/airdrop families are covered; not repeated |

**Stale number found in the lab (fix before any money read).** docs/archive/breadth_sweep_20261209.md:15 and scout_eu_retail.md:25 use a Livret A of **1.7%**. The rate for 1 Feb 2026 onward is **1.5%** (search result of economie.gouv.fr, "de nouveaux taux pour le livret A et le LEP au 1er février 2026"; the same results say the 1.7% applied 1 Aug 2025 to 31 Jan 2026). The brief's 1.13 bp/day hurdle equals about 4.1% a year, which matches the stale 4.13% in STRATEGY_BOOK.md:74, not any current French cash rate. **The cash hurdle in the lab is inconsistent with the Livret A.** Using Livret A 1.5%: 0.411 bp/day = 0.082 EUR/day on 2,000 EUR (assumed from a search snippet; the page itself was not opened, service-public returned 404).

## 1. Candidate table (summary)

| # | Family | Who pays / rule | Primary read? | Events per year (2,000 EUR holder) | EUR per event (2,000 EUR) | bp/day vs 1.13 cash | Verdict |
|---|---|---|---|---|---|---|---|
| A | US tender offer, odd-lot priority | Issuer's proration rule pays large holders less | Rule text read (Cornell LII); company filings read as snippets | assumed 3-10 accessible per year | assumed +50 to +150 when oversubscribed and tender price above market | assumed 5-17 bp/day while the trade is open; 1-3 bp/day annualised on idle capital | Best structural payer; counting is the gap |
| B | SPAC redemption at trust value | Sponsor and holders who do not redeem subsidise the redeemers (assumed mechanism; trust value rule in SPAC prospectus, not read) | Search summaries only (SPACInsider Q1 2026, Rimon Q4 2025) | assumed 10-30 deals per year | assumed +10 to +30 if stock trades 0.5-1.5% below trust | assumed trust yield ~3-4%/yr (~8-11 bp/day) is cash-like, excess over cash small | Real but thin excess; access doubtful |
| C | Reverse-split fractional shares, "rounded up" | Issuer pays cash-in-lieu | Two SEC DEF 14A snippets (AIM ImmunoTech, FY2026) | 2026 reverse splits: many; assumed | 0 (no rounding up found) | 0 | **Refuted as a payer** |
| D | French bank promotional savings rate | Bank marketing budget | Not searched | assumed 1-3 per year reachable | +40 EUR/yr for +2 pt over 12 months | ~5.5 bp/day while promoted (assumed) | Highest score per hour; small absolute |
| E | Closed-end tender-offer funds (Rule 13e-4) | Manager narrows a discount with a tender | Snippet of Mayer Brown/ICI summaries; SEC proposal S7-2026-34 (Fed. Reg. 5 Oct 2026) | assumed 5-20 tenders per year on US funds | assumed +40 to +100 (discount narrowing 2-5%) | assumed 2-5 bp/day | Access is the blocker: most are not listed |
| F | Euronext IPO retail tranche (IPOgo, OPO) | Issuer allocates up to 100% to retail (IPOgo page) | Euronext IPOgo page (snippet); EU Listing Act brochure (snippet) | 2026 French OPOs: a few; assumed | unknown; first-day return not measured | unknown | Not a payer until the return after day 1 is measured |

Not searched this round (named, not claimed): rights-issue oversubscription, exchange fee tiers for new accounts, staking per-wallet caps (covered by lab DeFi scouts), preferred and bond call mispricings, royalty trusts.

## 2. Family A: US tender offers, odd-lot priority

**Who pays and which rule.** The 17 CFR 240.13e-4 tender rule lets an issuer accept odd-lot holders before prorating others.
- Primary read: https://www.law.cornell.edu/cfr/text/17/240.13e-4 (read 2026-12-22 via WebFetch). Quote, paragraph (f)(3) proviso (i): "Accepting all securities tendered by persons who own, beneficially or of record" (under 25 words). Also: "before prorating securities tendered by others" (quoted from the same page). The page does not define "odd lot holder"; the fewer-than-100-share test comes from issuers' filings.
- eCFR redirected to federalregister and was not followed.
- Company filings (SEC EDGAR, primary): Tredegar Industries SC 13E4/A, 1998, https://www.sec.gov/Archives/edgar/data/0000850429/000091664198000035/0000916641-98-000035.txt/seq-2 . Quote: "Odd Lots will be accepted for payment before proration." (search snippet, not opened in full; date 1998).
- Eligibility limit (from search summaries of Vicorp 1999 and United Foods 1997 filings, not opened): partial tenders do not qualify; holders of 100 or more shares split across accounts do not qualify; the holder must tender all shares.

**Why small holders only.** The preference is for fewer than 100 shares. At 2,000 EUR, a stock priced above about 20 USD already has a position near the cap, so the rule itself sets the size. Large funds cannot use it. This is the structural barrier the brief asked for.

**Worked arithmetic (assumed inputs).** Position 2,000 EUR at market. Tender at a 10% premium (tender price 2,200 EUR). Proration factor p = 0.5.
- Odd-lot holder: all 2,200 EUR paid, +10%.
- Prorated holder: 0.5 x 2,200 = 1,100 paid, the other 1,000 EUR of shares returned and sold at market, about 1,000 EUR: total 2,100, +5%.
- Extra for odd lot: about +100 EUR (+5 pt) per oversubscribed event.
- Per year: if 3 accessible oversubscribed events a year, +300 EUR gross; at a 0.5 hit rate on "oversubscribed and above market", about +150 EUR a year (assumed).
- Capital tied per event: about 30 days. Annualised on idle capital: about 7.5% on the 2,000 EUR, which is 2% per year after an unknown hit rate. Compare with cash 4.1% (the brief's hurdle). Assumed.

**Costs and tax.** US broker fees and FX (assumed 0.2-0.5% round trip for USD); a French PFU 30% on gains (CGI, not read here); US withholding does not apply to a capital gain of a non-resident on a US tender (assumed; check W-8BEN). Dividends are not part of the tender.

**What goes wrong.** The offer is cancelled; the price falls before expiry (tender price fixed, market price drops, so the premium evaporates); the broker does not process the voluntary corporate action (assumed common for EU-facing retail brokers); a conditional tender loses the preference (search summary, Credit Acceptance SC TO-I 2006 style text).

**Access for a French resident.** Needs a broker that offers US stocks and processes voluntary corporate actions (assumed: IBKR-type brokers do; many French CTO brokers do not). Not read.

**Cheapest measurement this week (free data).** EDGAR full-text search for "odd lot" in SC TO-I and SC TO-T filings, 2023-2026; list each offer with premium and the final proration factor from the closing press release; compare the odd-lot tender price with the prior close (free daily closes from stooq or Yahoo where not blocked). Target: 30 offers, to count events and the premium.

## 3. Family B: SPAC redemption at trust value

**Who pays.** The mechanism (assumed, the SPAC prospectus was not read): a holder who redeems gets trust value per share (about 10 USD plus interest). A holder who stays bears the sponsor's promote and dilution. When the stock trades below trust, redemption is a free put at trust value.

**Redemption rate data (search summaries, not opened).**
- SPAC Research letter (June 2025): average redemption rate "above 95%", about a quarter of live deals trading above trust (search summary of files.spacresearch.com letter).
- Rimon Law PDF (Q4 2025): average rate about 69% in Q4 2025, down from above 90% in the first half (search summary).
- SPACInsider Q1 2026 (via a search summary of a Lab-cited note): median 90.2% vs a three-year median 95.7%.
- These differ in date and source. The trend (falling redemption) is indicative only.

**Events and EUR.** Assumed 10-30 deals a year with a redemption window in which the stock trades 0.5-1.5% below trust. Gain per event on 2,000 EUR: +10 to +30 EUR. Per year at 10 accessible deals: +100 to +300 EUR (assumed). Trust yield itself (assumed 3-4% a year on the trust, US T-bill linked, not read) is cash-like; the excess over cash is what the arbitrage adds.

**Costs and tax.** US broker fee per trade; redemption processing (DTC) can take days; a French CTO may not support the redemption election (assumed). Tax: PFU 30%.

**What goes wrong.** Holder misses the redemption deadline (set in the proxy, before the vote); the deal closes and the holder keeps a stock that falls (de-SPAC stocks down 56% on average through 2025, per a Money Crashers summary of Ritter data, not read); trust value delayed on a liquidation; redemption fails for a fraction of shares.

**Access.** US-listed SPACs through a US-capable broker; redemption election must be made through the broker (assumed).

**Cheapest measurement this week.** EDGAR DEFM14A / proxy filings for 2025 SPAC votes: redemption amount and trust per share, plus daily closes around the deadline. Target: 40 SPACs, the pct of deals trading below trust in the 10 trading days before the deadline.

## 4. Family C: reverse splits, fractional shares rounded up

**Refuted as a payer.** Searched for a rule that rounds fractions up on a reverse split. The SEC DEF 14A filings found say the opposite: AIM ImmunoTech FY2026 DEF 14A, https://www.sec.gov/Archives/edgar/data/0000946644/000149315226030043/formdef14a.htm . Quote: "No fractional shares of common stock will be issued as a result of any Reverse Stock Split." (search snippet). Cash-in-lieu is the norm (SCYNEXIS, MariMed, Marqeta: pay the fraction times a reference price; no interest). Nothing found on any rounding-up rule. Escheat risk (SCYNEXIS). **Verdict: 0 EUR; closed.** A closure of the idea only; it does not rule out an issuer that chooses to round up, which the search did not find.

## 5. Family D: French bank promotional savings rates

**Who pays.** The bank's acquisition budget. A promotional rate is a time-limited rate on one savings account per person, sometimes with a cap.

**Rule.** Not searched; the Livret A itself is set by the formula in the Code monétaire et financier (assumed). Current Livret A 1.5% (1 Feb 2026, search result).

**EUR.** A +2 pt promotion for 12 months on 2,000 EUR is +40 EUR a year, i.e. 0.11 EUR a day, about 5.5 bp/day, above the Livret A (assumed; the promo has to exist).

**Events and access.** Assumed 1-3 reachable promotions a year; each bank allows one per person. A French resident can open such accounts with an online bank. The cap is the constraint.

**What goes wrong.** Promotion ends in 3-12 months and the rate falls to base; a minimum deposit or a cap of 5,000-10,000 EUR; the bank deducts a fee or requires salary domiciliation (assumed).

**Cheapest measurement this week.** Read the rate pages of 5 French online banks (primary: the bank's own rate sheet) and record the promo rate, cap and duration. Free, one hour.

## 6. Family E: closed-end tender-offer funds

**Who pays and which rule.** Tender offer funds repurchase under Rule 13e-4 (discretionary), priced at NAV or at a discount (Mayer Brown summary, snippet). Interval funds repurchase 5-25% of shares on a schedule under Rule 23c-3 (ICI guide, snippet). The SEC proposed changes to 23c-3 (File No. S7-2026-34, Federal Register 5 Oct 2026, snippet; not adopted as far as found).

**Scale.** ICI: closed-end fund assets 791 bn USD at year-end 2025 (snippet).

**EUR.** Assumed discount narrowing of 2-5% on a tender; per event on 2,000 EUR: +40 to +100 EUR. Pro-rata allocation (the small holder is prorated like others, unless the fund's offer copies the odd-lot rule) was not verified.

**What goes wrong.** Most tender-offer funds are not exchange-listed; they are sold through the fund's distributor (assumed), often US-only, so a French resident usually cannot buy them. This is the blocker.

**Cheapest measurement.** List US-listed closed-end funds with a tender in 2025 (EDGAR SC TO-I for funds); compare the tender price with NAV and the pre-tender discount. Free.

## 7. Family F: Euronext IPO retail tranche (IPOgo, OPO)

**Rule.** Euronext's IPOgo page (snippet, https://www.euronext.com/fr/cotation-en-bourse/financement/sector-focused-listing-solutions/sme/ipogo) says an SME may allocate "jusqu'à 100 % de votre offre aux investisseurs particuliers". A Euronext brochure (ENX2509 IPO retail kit, June 2026) says the EU Listing Act streamlined IPO preparation from June 2026 (snippet, not opened). Euronext says it has 1.5 million new retail investors since 2020 (snippet).

**EUR.** Unknown. The return after day one for OPO allocations was not measured. A 2026 OPO at 53.45-58.30 EUR was seen on a tracking page (snippet, issuer not identifiable, not used).

**Verdict.** Not a payer until the post-listing return is measured: the allocation is a free option only if the day-one pop beats the cost. Blocked for data (no list of French OPOs 2019-2026 held).

## 8. Ranking

Score = (EUR a year on 2,000 EUR) x (P real) / (hours of work). All EUR figures are assumed ranges; P is my own judgement, not a base rate.

| Rank | Family | EUR/yr (2,000 EUR, assumed) | P real | Hours | Score |
|---|---|---|---|---|---|
| 1 | D French bank promo rate | 40 | 0.7 | 3 | 9.3 |
| 2 | A US odd-lot tender | 150 | 0.5 | 40 | 1.9 |
| 3 | B SPAC redemption | 150 | 0.3 | 30 | 1.5 |
| 4 | E closed-end tender | 60 | 0.2 | 30 | 0.4 |
| 5 | F Euronext OPO | 0 (unknown) | 0.2 | 20 | ~0 |
| - | C reverse-split rounding | 0 | 0 | - | closed |

Read: the score rewards cheap, certain payers, so D wins on hours while A is the only structural candidate with a rule behind it. Score A is the one to test first in the lab's terms (rule, not feel), but its frequency is unmeasured.

## 9. Cheapest measurements this week (free)

1. EDGAR "odd lot" SC TO-I / SC TO-T 2024-2026: count events, premium and proration factor. (A)
2. EDGAR DEFM14A / proxy 2025: SPAC redemption % and trust per share; stooq closes around the deadline. (B)
3. Five French bank rate sheets: promo rate, cap, duration. (D)
4. Re-read the lab's Livret A number (1.7% -> 1.5%) and the 1.13 bp hurdle, then fix scout_eu_retail.md:25 and breadth_sweep_20261209.md:15 and :20. (lab bug)

## 10. What could invalidate this

- Odd-lot preference is an offer-level term; the premium-above-market and oversubscription are assumed, not counted.
- SPAC trust value and redemption mechanics were not read from a prospectus.
- The Livret A value is from a search summary, not the Banque de France page (404 this session).
- The 1.13 bp hurdle may be the wrong cash comparator; the lab should decide which cash rate governs the owner's account.
- No broker's access to US corporate actions was checked; this is the single largest risk to A, B and E.

## 11. Sources read or seen (for the lab's citations)

- https://www.law.cornell.edu/cfr/text/17/240.13e-4 (read; 17 CFR 240.13e-4)
- https://www.sec.gov/Archives/edgar/data/0000850429/000091664198000035/0000916641-98-000035.txt/seq-2 (snippet, Tredegar 1998)
- https://www.sec.gov/Archives/edgar/data/0000946644/000149315226030043/formdef14a.htm (snippet, AIM ImmunoTech 2026)
- https://www.economie.gouv.fr/actualites/epargne-reglementee-de-nouveaux-taux-pour-le-livret-et-le-lep-au-1er-fevrier-2026 (snippet)
- https://www.euronext.com/fr/cotation-en-bourse/financement/sector-focused-listing-solutions/sme/ipogo (snippet)
- files.spacresearch.com letter 25 (3 June 2026) and Rimon Law SPAC PDF (snippets)
- https://www.federalregister.gov/documents/2026/10/05/2026-20360/interval-fund-modernization-expansion-of-multiple-share-class-to-registered-closed-end-management (snippet)
- Failed: service-public.gouv.fr Livret A (404), banque-france.fr Livret A (404), eCFR (redirect).

Word count: about 240 lines.
