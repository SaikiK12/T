# Rights that come with a take-over (CVR)

**The thing.** The buyer of a company pays cash at once and adds a *contingent value right*: a fixed sum per share if a drug is approved, a sales
figure reached, a lawsuit or an asset sold, before a date. Nearly all of them cannot be sold: a right that can is a security and must be registered
([Cleary Gottlieb, May 2024](https://www.clearygottlieb.com/-/media/files/clearys-pharma-bites/clearys-pharma-bites-contingent-value-rights-in-pharma-deals.pdf), p. 19).

**The trade.** Buy the target's share on its last day. Within days the cash comes back and the right stays. What was paid above the cash is its price.
Price of the right = last close − cash − value of the buyer's shares, if any. A small sum lost often, a large one won sometimes.

## What the field has counted (read 2026-12-25)
| Source | Count | What it leaves out |
|---|---|---|
| Julian Klymochko, Accelerate, [2 November 2025](https://accelerateshares.com/research/alpharank-merger-spac-monitor-cvrs-unlocking-hidden-upside-in-ma-deals/) | about 15 cents per dollar promised on the last day; 54 cents paid on average | the average takes only the lines with a known payment; most old blank lines are likely zeros |
| Cleary Gottlieb, May 2024, p. 6 and 16 | 63 completed deals since 2008: 4 paid in full, 6 in part, 20 ended with nothing, 30 open, 3 unknown | no price, and the part paid is not given |
| SRS Acquiom 2023, quoted by Cleary p. 16 | private deals: of the goals due by mid-2023, about 22 % paid | private companies |
| Sidley Austin, [October 2026](https://corpgov.law.harvard.edu/?p=183828) | 28 of the 59 public life-science deals of 2025 carry a right; the most it can pay: median 24 % of the cash (2021 to June 2026, seven outliers out) | no payout, no price |
| Sris Chatterjee and An Yan, *JFQA* 43 (2008), 1001-1035 | why buyers offer a right: a signal under unequal knowledge. Abstract only read | older rights, tied to the buyer's share price |

No page gives the return of buying on the last day (four searches). That was the question of [R1413](../../experiments/cvr_price_v1/PREREG.md).

## What the lab has measured
**R1413, read 2026-12-25: PAYS, on 23 deals of one manager's list** ([findings](../../experiments/cvr_price_v1/FINDINGS.md)). Mean +2.42 % of a whole stake (t 2.42), median +0.72; the right cost 20.9 cents per dollar
promised and has paid 33.3. Undecided once three weak payments are set to zero. The list may lack about 14 deals that paid nothing, and the 21 deals without a price were the poorer ones. A fresh list decides (R1414).

## Can a French resident hold one?
Interactive Brokers: a symbol ending in ".CVR" "represents a non-tradable Escrow entitlement … for which there is no ETA on a payment (if any)"; it
"cannot be removed or closed" and stays "until the position is removed as worthless by the Depository"
([page](https://www.interactivebrokers.com/support/faq/content/escrow-position-86692584), 2026-12-25). Not checked: the tax on the payment, and other brokers.

## Rungs
1. History at the last close, one manager's list (R1413, read 2026-12-25: PAYS, fragile). 
   **1b, paused 2026-12-25, nothing frozen, no price read:** the same rule on the deals that list does not hold. The SEC's full-text search gives them without anyone choosing: `efts.sec.gov/LATEST/search-index?q="contingent value rights"&forms=SC TO-T&startdt=…&enddt=…&from=900`
   returns only the names (`entity_filter`); same with `DEFM14A` and "contingent value rights agreement", "contingent payment right(s)". To check one by one: Simtek, Targanta, Indevus, Neurogen, Metabasis, Voyager Learning, Clinical Data, Adolor, American Medical Alert, Allos, New Frontier Media,
   NextWave, Westway, Trius, Chelsea, Prosensa, Synergetics, Campus Crest, Alexza, GenVec, Innocoll, Miramar Labs, NewStar, DS Healthcare, A. Schulman, SteadyMed, Corium, Birner, Aratana, TheStreet, Aevi, Tetraphase, Progenics, Neos, Applied Genetic Technologies, CinCor, Surface Oncology, Acer.
   Judge the union with R1413's 23 deals: that list holds one part of the population and this one the rest. Why paused: the money is locked about two years, and no answer on new deals can come before 2028.
2. Deals closed from January 2024: prices not read, payouts falling due to 2030. The reserve.
3. The choice between rights: approval already near, sales figure, asset sale; only after rung 1, on the reserve.
4. The price a day or a week earlier, and rights outside medicine.

## The class it belongs to
**What cannot be sold tomorrow is sold today.** The same forced seller should appear whenever a share turns into something nobody can trade: units of a
liquidating trust, escrow shares, a share about to leave every market. Each is a separate count ([register](../reviews/open_questions.md), LIQTRUST1).
