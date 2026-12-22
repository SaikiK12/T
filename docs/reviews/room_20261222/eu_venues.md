# Room of 2026-12-22: three reports on One Trading and Bitstamp (Haiku), and what I verified

**Verified by me:** the funding rule of One Trading and its halving (recomputed from the venue's own index and mark), the
AMF decision (read in full; the access reader did not find it), and every blocking point of the R566 critic (fixed before
the freeze, see `experiments/eu_carry_v1/PREREG.md`). The access rows marked "press" were not checked on a venue's page.

## 1. Critic of ONEX1, against Binance (before the funding rule was known)
ONEX1 attack. Own code in scratch/room/onex (load.py, tab.py, an1-an5.py). Judged the current scripts/measure_onex_gap.py (read onetrading binance 3.0). No One Trading data after 2026-09-30 opened (pyarrow filter at cutoff); Kraken filtered likewise. Not opened: journal, reserved, paper_ledger.

NUMBERS (bp a day of one leg's notional unless noted)
| Quantity | Value | Where |
| Gap, mean of 10 coins, 250 days | +7.64 | an1/an2.py; reproduced |
| Long OT pays, mean over coins | -7.3 | an1.py |
| Short Binance gets, mean over coins | +0.4 | an1.py |
| Short Kraken gets, 9 coins | -0.1 | an5.py (Kraken loader: hourly fraction, lab/kraken.py:62-68) |
| Monthly OT pays Feb..Sep | -10.8,-8.2,-9.6,-6.8,-9.4,-9.7,-3.3,-1.9 | an2.py B; match claim. Jan -3.9 (claim -4.8) |
| Price leg mean / sd per day | +0.08 / 9.5 | an3.py E |
| Cumulative price leg, portfolio, min / max | -19 / +39 | an3.py E |
| Month-cluster t (9 means), crit 2.31 | 8.4 (script 8.88; not reproduced) | an2.py A |
| Leave-one-out gap (drop BTC/ADA/LTC) | 7.6 / 7.2 / 7.0 | an3.py F |
| Per-4h OT rates, floor 0.179 bp | 7143 of 15010 | an3.py C; ot_hist.md example 0.0000179 |
| Formula premium P=2fr-5, median (days below floor) | -8.9 | an3.py C |
| Mark vs Binance close basis, mean | -4.35 | an3.py D |
| Corr of daily basis with OT rate | 0.13 | an3.py D |
| Gap Aug / Sep | +5.0 / +3.5 (Aug-Sep 4.27) | an2/an3 |
| Cost: fees 13 + half-spreads 6 = 19 bp, /90 days, 2x | 0.42 a day | an3.py G |
| Net Aug-Sep at 2x costs | +3.85 (Aug +4.59, Sep +3.06) vs bill 1.21 | an3.py G |
| Kraken-short gap, 9 coins; Aug / Sep | 7.39; 4.69 / 4.11 | an5.py |

REPRODUCED: gap 7.64, OT monthly pays (8 of 9), price leg about 0, unit per 4h. NOT reproduced: Jan, and the t-statistic (my 8.4 vs 8.88; I cannot see the lab's clustered_t). The 1.90 design term is a constant (line 33), never measured.

FINDINGS, by severity
1. The gap is One Trading's premium, not the design difference. Binance and Kraken pay the short about 0 to 0.4 bp a day, against the 3.0 bp a day its 10.95% implies. The OT long collects -OT rate, about 7.3. The claim's "design" story is not what the data show. Quote line 33: `DESIGN = {"onetrading": 1.90, ...}`, a constant that the output prints beside the measured gap.
2. The formula does not match the observed discount. Inverting the formula gives a premium near -8.9 bp (median), against a mark discount to Binance of -4.35 bp, and their daily correlation is 0.13. The index is not Binance, and the index-price endpoint (ot_idx.md) is not held. So the funding is paid on a discount whose source is unverified. Rate unit is per 4h (confirmed).
3. Price risk is outside the t-statistic. Daily sd of the portfolio price leg is 9.5 bp, and per coin 12 to 37. TAO shows -295 bp on 2026-04-11 and +328 the next day, probably a mark or close glitch. Quote line 164: `whole = (gap + price.fillna(0)).mean(axis=1)`, which hides missing legs. The counts line (170) tests only the mean.
4. Statistics: nine months is the effective n. Aug-Sep alone is two months, so the script's own n<3 rule makes it untestable. The gap falls from about 10 (Jul) to 3.5 (Sep), a regime shift to watch.
5. Costs missing (sizes assumed, not measured): inter-account rebalancing after adverse moves, 0.3 to 1 bp a day. EUR collateral unhedged: FX sd of about 0.5% a day on the margin share, with hedge carry about 0.5 bp a day. Custody and withdrawal fees: unknown. Fees (line 38) and the 90-day amortisation assume no rebalancing. OT's taker 1.5 bp is the lab's own assumption.
6. Code: no bug found in the day assignment (no duplicate t; a 5-settlement day is dropped, as intended). Line 123 keeps only full days. The coin set changes over January (ADA, DOGE join late), so the portfolio mean drifts in composition. Line 179 `FLOOR` used in the flat-zone share is only a rough test. The cap (-10 bp per 4h) binds on 90 of 15010 periods.
7. Eligibility and capacity: appropriateness test, 10x max, euro collateral; 0.3 to 3.1 million a day on alts (from the ONEX1 row). Retail size is not capacity-bound, but the premium is set by OT's own order flow, so size would move it. Binance access from France is not verified.

Bottom line: the gap is real in the data but it is One Trading's own premium, not the interest design. Unexplained by any index I hold. Before any money: fetch the index-price history (public, before 2026-10-01), decompose premium vs index, and price the basis risk.

## 2. Reader: can a retail client in France trade there?
**Venue access from France, read 22 Dec 2026. No account, login or captcha was touched. Scratch only: scratch/room/access/**

Lab check: the 10 Nov note (docs/reviews/venue_access_fr_20261110.md) covers MEXC, KuCoin, Gate, Binance, Hyperliquid, Lighter and OKX, not these five. seen_rounds "One Trading" hits: open_questions.md, OPERATIONS.md, options_archive.md only.

**Answer: no venue's own page says France is served for perpetuals, and none names France as excluded. Revolut's France exclusion is press only.**

| Venue | France served? | Retail / pro | Leverage | Collateral | Min deposit | Fees (retail) | Withdrawals free? |
|---|---|---|---|---|---|---|---|
| **One Trading** | Not named. "Customers in eligible EEA markets can now trade futures 24/7" (page) | Appropriateness test before first futures trade (page) | "Up to 10x", "subject to product & client category" (page) | Unknown | Unknown | Futures taker 0.20%, maker 0.10% at lowest tier; liquidation 3% (page) | Unknown: "vary" with no amounts (page) |
| **Revolut X futures** (via One Trading) | Press: excluded at launch, with BE, DE, ES, IT (search snippets, Cryptoast and The Paypers). Own FR disclosure returned 403 | Retail natural persons, per a regional disclosure snippet (press, not fetched) | Up to 10x (page) | USD futures margin balance (page) | Unknown | Maker from 0%, taker capped 0.04% (page) | Unknown |
| **Bitstamp by Robinhood** (Bitstamp Financial Services, Slovenia) | Not named. Help page: "Restrictions and eligibility requirements apply" (page) | "Investisseurs spéculatifs de détail" (KID, page) | KID gives "effet de levier" with no figure (page) | USD: P&L, margin and collateral (KID, page) | Unknown | 1.5 bps maker and taker (KID, page); funding periodic | Unknown |
| **Robinhood Europe perps** (Robinhood Europe UAB, Lithuania) | Not named. "Des restrictions et des critères d'éligibilité s'appliquent", no country list (page) | "Investisseurs de détail avertis"; appropriateness test required (KID, FAQ) | "Jusqu'à 10x" (FR page); KID leaves it to Robinhood Europe | Contract in USD; buys in EUR with FX conversion; margin shown in USD (KID, FAQ) | Unknown | Entry and exit 0.04%; liquidation 0.05% (KID); FAQ says 5 bps (page) | Unknown |
| **Kraken EEA** (Payward entities) | Derivatives article: "for clients residing in the EEA"; France not named, no exclusion (page, updated 11 Dec 2026). Licence page lists France in EEA (page, 1 Dec 2026) | Personal clients: "Fully verified". Futures need a questionnaire and tax ID (page) | Unknown | Unknown | Unknown | Unknown | Unknown |

**AMF rule for crypto perpetuals (all five):** press only (Finance Magnates, Cryptoast, Cryptoactu, 3 Dec 2026). It reports an amended CFD decision covering retail crypto perpetuals, with leverage limits, margin close-out, no negative balances, risk warnings and an incentive ban. It also reports 2x default, up to 10x, and a MiFID licence needed in France. The AMF text was not found. The AMF PDF I could read is the 11 Dec 2025 ETN doctrine. The 2x and 10x figures conflict between sources.

**Sources (page, read):**
- One Trading blog, 9 Dec 2026: https://onetrading.com/blog/revolut-partners-with-one-trading-to-expand-revolut-x-with-regulated-futures-for-traders
- One Trading fees: https://onetrading.com/fees ; home: https://onetrading.com/ ; terms index: https://onetrading.com/terms
- Robinhood KID (Robinhood Europe, 1 Jul 2026): https://cdn.robinhood.com/assets/robinhood/legal/crypto_perpetual_futures_kid_fr.pdf
- Robinhood FR page: https://robinhood.com/eu/fr/perpetual-futures/ ; FAQ: https://robinhood.com/eu/en/support/articles/perpetual-futures-frequently-asked-questions
- Bitstamp KID (27 Nov 2026): https://assets.bitstamp.net/docs/key-information-documents/KID-fr.pdf
- Bitstamp-by-Robinhood help: https://robinhood.com/eu/en/support/articles/connect-bitstamp-to-robinhood-app/
- Kraken EEA article (11 Dec 2026): https://support.kraken.com/fr/articles/derivatives-eligibility-requirements-eea ; licence page (1 Dec 2026): https://support.kraken.com/en-us/articles/360001368823

**Sources (press, search snippets or secondary):** Finance Magnates https://www.financemagnates.com/forex/frances-amf-brings-crypto-perpetual-futures-under-retail-cfd-rules/ ; Cryptoast https://cryptoast.fr/amf-contrats-perpetuels-crypto-levier-france/ ; Cryptoactu https://cryptoactu.com/amf-quels-contrats-perpetuels-crypto/ ; Revolut launch, Cryptoast https://cryptoast.fr/revolut-x-futures-crypto-effet-levier-europe/ and The Paypers https://thepaypers.com/crypto-web3-and-cbdc/news/revolut-x-launches-regulated-crypto-futures-in-europe-via-one-trading

**Unknown, and the page that settles it:**
1. One Trading's country list and exclusions: the GTC v1.7 (effective 15 Jun 2026) and derivatives terms (23 Apr 2026) are linked from onetrading.com/terms as PDFs I could not read. support.onetrading.com returned 403.
2. Revolut France: revolut.com/fr-FR/legal/futures-tied-agency-disclosures/ returned 403. help.revolut.com returned 403 or 404. The FR disclosure's country list settles it.
3. Robinhood EU country list and "Tarifs" fee schedule: linked from robinhood.com/eu/fr/perpetual-futures/, not reached. Bitstamp Financial Services eligibility page: not located. bitstamp.net/derivatives returned empty.
4. AMF text of the Dec 2026 amendment: not found on amf-france.org. The page settles the 2x vs 10x question and whether France is in scope.
5. Kraken EEA leverage, collateral and fees: kraken.com/features/futures/eea returned 404. The article read was silent on these.
6. Minimum deposits and withdrawal fees for all five: on no page read.

Not legal advice. Each statement is a page or press label as above. Nothing was fetched from a page behind a login.

## 3. Critic of R566's protocol, before the freeze
R566 critic report (scratch: scratch/room/r566/chk*.py). Verdict: not ready to freeze. Three blocking items, all cheap to fix.

NUMBERS
| item | PREREG | recomputed (how) |
|---|---|---|
| monthly gap §2 | 3.6 … 7.2 | mean of coin monthly means: Jan 3.61 (8 coins), Apr 6.67, Jun 9.90 match. Day-pooled: Jan 2.90, Jun 10.04 (chk.py) |
| "every coin positive" F520 | yes | ADA Feb gap −0.94 bp (chk.py) |
| 16 settings, 2x | 4.8–7.3 | frozen rule 4.37–7.25 (chk2.py); scratch eu_dev.py 4.77–7.31 (different min_periods, 6.5 bp cost, no close charge) |
| frozen setting L14 b2 | plateau middle | 7.04, t 9.8, 36 weeks |
| half-excess counterfactual (OT rate = r+0.5(rate−r), Jan–Sep) | not in PREREG | frozen book 3.51 (t 5.54); 16 settings 1.23–4.14; months 0.12, 0.80, 0.42, 2.87, −0.28, 3.74, 6.85, 8.23, 5.86 |
| `run_eu_carry.py power` | 1.00/0.77/0.39/0.22/0.02, HARM 0.046 | reproduced exactly (run) |
| power on half series, own variance | not in PREREG | mean 3.54 → PASS 0.90; 2.65 → 0.60; 1.77 → 0.26; 1.24 → 0.12; null PASS 0.017, HARM 0.050 (chk3.py, 4000 draws) |
| OT rule residual (settled − r − excess) | "about 0.02 bp" | 104 settlements, ADA/BTC/LTC only: sd 0.015, median 0.004, max 0.087 (ot_rule_*.txt) |
| switch | 2026-09-24 12:00 | LINK 1.000 at 08:00, 0.499 at 12:00; XRP shares 0.40–0.76 after, not in PREREG (ot_when_*.txt) |
| price leg | — | dev book mean 0.0 bp/day vs funding 7.3; price sd 12–129 bp/day; TAO 2026-04-07 BS close 300.10 on volume 0.08 vs OT mark 335.88 = 1039 bp (chk5, chk6) |
| look-ahead days | — | 41 spanned price days, 1 coincides with a position change (chk4.py) |
| unit tests | — | 10/10 pass |

BLOCKING
B1. run_eu_carry.py:143 `net[2.0].mean(axis=1)` after `g[keep]` (l.136–137). PREREG §4 "one ninth of the capital", §5 "mean over the nine coins". With 8 kept, the mean is inflated 9/8, which moves the 1.21 bill test. §4 and §5 also contradict on coins under 90%. Fix: `net[2.0].sum(axis=1)/9`, excluded coins earn 0.
B2. run_eu_carry.py:124–125 guards only decision.json. INCOMPLETE (l.131–134) writes nothing, so `run` can be called again; a crash before l.161 likewise. Fix: write results/attempt.json as the first line of run(), refuse if present, record INCOMPLETE in it.
B3. PREREG §6 "2 to 6 bp likely range": under its own halving the mean is 3.5 (range 1.2–4.1), so 6 is unreachable. F520 0.55 is the family base rate; the rule P = π·power + (1−π)·α is not written and no π is stated. Fix: put the half-counterfactual and half-series power in §6, write π and the formula.

SHOULD FIX
S1. Thin print: lab/eu_perps.py:90–91 with run_eu_carry.py:36 (`volume > 0`) accepts 0.08 units. Add a volume floor or a cross-check against the OT mark. The dev book is unaffected only because TAO was flat then.
S2. Look-ahead: basis.diff() spans a missing day into d+1, which is earned with pos[d+1] (1 flip case in dev). Fix: NaN the price on the day after a gap.
S3. §6 F520 "every month and coin positive": ADA Feb −0.94 bp. Delete or correct.
S4. HARM null α is 4–5% (nominal 2.5%), PASS 1.7–2%. State both in §5 and F521.
S5. §2 "4.8 and 7.3" comes from scratch eu_dev.py, not the frozen code (4.37–7.25). Cite the frozen code.
S6. §2 monthly figures are means of coin monthly means (Jan over 8 coins). Say so.
S7. §3 "about 0.02 bp" rests on ADA/BTC/LTC only, max 0.087. State n and max.
S8. run_eu_carry.py:131 `same < 200` is an undeclared INCOMPLETE rule. Declare it.
S9. overlap (l.119) checks gaps only, days 09-02 to 09-29; §5 says "over September". Say so.

MINOR
M1. Entry at the 00:00 settlement that closes d−1 (l.52, l.135): "before day d starts" is strict; the late variant covers it.
M2. §3 "from January to late September" vs the 09-24 switch; drop XRP or report it.
M3. r = 0.179 vs 1.04^(1/2190)−1 = 0.183 bp.
M4. END 01:00 Dec 22 includes an unfinished Bitstamp candle, outside the window.
M5. Bitstamp OHLC timestamp taken as candle open: assumed, not checked.
M6. Pandas4Warning on concat (l.46–47): harmless.

NOT CHECKED: the 1.21 bp bill and the 55% base rate; any Oct–Dec data (not opened); the Bitstamp candle convention; the new download. Sandbox note: I installed pyarrow and scipy globally to read parquet and run `power`; imports may have written gitignored __pycache__ under scripts/, lab/, tests/. Nothing tracked was changed by me. `M scripts/measure_crash_fill.py` in git status is not mine.

## Two scouts on the venues not yet compared (2026-12-22, 09:40 UTC)

Haiku; "page" is the venue's page as the scout read it, "press" anything else. None of it is a decision yet.

| Venue | Perp for EU retail | Funding rule | Short's pay when the premium is zero |
|---|---|---|---|
| OKX EEA X-Perps | five-year futures, up to 10x, 15 April 2026 (press) | page: interest 0.03% / (24 / interval), clamp ±0.05%; a second page says "no funding" for one EEA entity: unresolved | 3.00 bp a day, or 0 |
| Backpack EU | perps since September 2025 (press) | global page: premium + clamp(0.01% − premium, ±0.05%), over 8, paid hourly | 3.00 |
| Coinbase EU | five-year futures, 26 countries with France, 9 March 2026 (press) | hourly; US rule from a snippet: smoothed premium, no interest term; page 403 | 0 if the EU rule is the same |
| Robinhood Europe | yes (already in the lab) | no formula published | unknown |
| D2X | five-year futures, 12 November 2026 (one aggregator) | not reached | unknown |
| Bybit, Gate, KuCoin, Bitget, Bitvavo, Bitpanda, Eurex | none found | | |

- **None pays a short more than Hyperliquid's 3.00 bp a day at zero premium.** A venue at 0 is a candidate long leg, as Kraken is.
- **Rows of December 2026 came back** on calls without a bound (OKX, Backpack, Bitget, Gate, Crypto.com). Both scouts say they did not use or keep them.
- **Next:** the X-Perps contract page and its history endpoint, and Coinbase's EU contract terms, on the venue's own page.

## Settled on the venues' own pages (read by me in the browser, 2026-12-22, 12:30 UTC)

| Venue | What its page says | Short's pay at zero premium |
|---|---|---|
| **Coinbase, Europe** | [Launch note](https://www.coinbase.com/blog/futures-contracts-europe), 9 March 2026: "26 European countries, including Germany, France, and Netherlands", through its MiFID entity, crypto and equity index futures, 10x at most. [Contract page](https://help.coinbase.com/en-gb/coinbase/derivatives/us-perpetual-futures-overview): the same contracts as in the US, expiry 20 December 2030, funding every hour = 0.75 × (average of 20 premiums ÷ 24) + 0.25 × the last rate. **No interest term.** Fees "as low as 0.02% per contract", clearing and exchange fees on top (0.12 $ a contract, M488) | **0** |
| Coinbase, global (the old Deribit rule) | [Funding page](https://help.coinbase.com/en-gb/coinbase/derivatives/global-derivatives-funding): the premium, less a dead zone of ±0.025% per 8 hours, no interest term | 0 |
| **OKX, Europe** | [X-Perps guide](https://www.okx.com/en-gb/help/x-perps-guide), 18 December 2026: "a funding fee mechanism identical to that used for perpetual futures", three times a day, five-year expiry. So the interest term applies | 3.00 bp a day |
| OKX, Europe, shares and metals | [Page](https://www.okx.com/help/how-do-stock-and-commodity-x-perps-work): 13 markets (7 US shares, SPY, QQQ, gold, silver, two oils), up to 10x, sold by OKX Europe Markets Ltd (Malta). The text speaks of the premium only | not stated |

- **Coinbase Europe is a venue without a floor that names France, like Kraken.** The lab had met it on 7 November (`registry/methods.csv` M488): fees 2 bp + 0.12 $ a
  contract a side, and a carry against **Kraken** negative in all four arms over 28 days (R424). Two venues without a floor were compared with each other; it was never put
  against a venue that pays the floor. Kraken already holds that place in the lab's book with lower fees and more coins, so a second one is worth little: a spare
  if Kraken's access fails, not a new yield. No new row.
- The conflict on OKX ("no funding" on a second page) was about another entity; the Europe guide is plain.
- Still not read: D2X, and Robinhood's formula (none published).
