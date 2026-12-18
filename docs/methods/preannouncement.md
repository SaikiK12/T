# Dossier: the pre-announcement premium on the S&P 500 future (FM1)

Started 2026-12-18 (CLAUDE.md rule 16). Register row FM1 in `docs/reviews/open_questions.md:81`. No lab test yet.
Quotes marked ✓ were checked by me on the authors' text (pdftotext of the MIT copy, line numbers of that text).

## 1. The original source
- **Lucca and Moench, "The Pre-FOMC Announcement Drift" (JF 2015; NY Fed Staff Report 512).** The S&P 500 rises
  in the 24 hours before scheduled FOMC statements, +49 bp, 1994-2011, the same in the E-mini. Read only through a
  scout's quotes (`room_20261215/breadth_sweep.md:112`); **not read by me.**
- **Hu, Pan, Wang and Zhu, "Premium for heightened uncertainty: Explaining pre-announcement market returns"
  (JFE 2022), authors' copy read for its definitions and tables** (https://www.mit.edu/~zhuh/HuPanWangZhu_preannouncement.pdf).
  - **Window:** "from 4 pm on the pre-announcement day to five minutes before the release time" ✓ (Table 1 note).
  - **Instrument:** the E-mini S&P 500 future, intraday trades; release times from Bloomberg time stamps ✓.
  - **Events:** FOMC, NFP, ISM, GDP (all three monthly GDP releases: "one preliminary announcement and two
    revisions" ✓). Releases at 8:30 (NFP, GDP) and 10:00 (ISM) ✓. "Macroeconomic announcement days that coincide
    with FOMC days are excluded for all non-FOMC macroeconomic announcements" ✓.
  - **Table 1, 1994-09 to 2018-05, bp per event (t):** FOMC 27.14 (5.95), NFP 10.10 (3.63), ISM 9.14 (2.10),
    GDP 7.46 (2.08) ✓. Others not significant: INC 1.56 (0.95), CPI −2.14 (−0.69), HST 2.46 (0.69) ✓. Non-announcement
    days, close to open: 0.69 (0.78), SD 62.1 ✓.
  - **Table 2, by period, bp per event (t):** non-FOMC three: 9.60 (2.17) in 1994-2000, 10.88 (3.16) in 2001-2011,
    **6.98 (2.27) in 2012-2018**; FOMC 35.81, 35.55, then **3.96 (0.74)** ✓. The FOMC drift faded after 2011; the
    three data releases did not, within their sample.
  - **Table 7, conditioning:** the rise in VIX over days −6..−1 predicts the pre-announcement return, +3.51 bp per VIX
    point for the three non-FOMC releases (t 2.34), +3.40 for all four (t 2.79), adj. R² 3.1-3.4% ✓.
  - **Mechanism (their model):** impact uncertainty rises before the release and resolves gradually through the
    morning (VIX falls in the window); the premium pays for bearing it. A risk premium, not a forced flow: no one is
    obliged to sell at a known price, so there is no barrier beyond the willingness to hold the risk overnight.

## 2. The decay paper
- **Kurov, Wolfe and Gilbert (FRL 2021), read in full on PMC on 12-16** (register row): the pre-FOMC drift with a
  press conference was +9.2 bp in 2016-2019 (SE 6.9, n 20), against +5.4 on other days; it scales with VIX. So the
  FOMC drift alone is near zero after its publication.

## 3. The field's variants
- Window: Lucca-Moench 14:00 the day before to 14:00 (FOMC, 24 h); HPWZ 16:00 to release − 5 min (shorter, overnight).
- Conditioning on VIX accumulation (HPWZ Table 7); on press-conference meetings (Kurov et al.).
- Instrument: E-mini front month (HPWZ), cash index (Lucca-Moench robustness).

## 4. Lab tests
None. The lab never tested a macro-release premium (`scripts/seen_rounds.py --pages announcement --all`, 12-18:
equity-event scouts and venue pages only).

## 5. The ladder
| Rung | Test | Data | Status |
|---|---|---|---|
| a | FOMC only, Lucca-Moench window, 2016-2026 | ES 1h; FOMC dates | not climbed; leaning NULL from Kurov et al. and HPWZ Table 2 |
| b | **HPWZ out of sample: NFP, ISM, GDP (and FOMC), 16:00 → release − 5 min, 2018-06..2026-11, ex FOMC days, against the same window on other days** | ES 1m or 1h around 8:30 and 10:00; release dates | **next**; about 300 non-FOMC events, SE about 3.6 bp at SD 62 (assumed from Table 1) |
| c | b conditioned on the VIX rise over days −6..−1 (Table 7) | VIX daily (CBOE, free) | after b |
| d | The tradeable overlay: MES or a US500 CFD held 16:00 → 8:25 at measured costs, yield per day over cash | the broker's spreads and overnight rate | after b passes |

Data on 2026-12-18: `data/` is empty in this container (the container change lost every folder). ES bars need a
Databento pull (the owner's yes and key). Release dates: NFP (132) and GDP (129) for 2016-2026 refetched from ALFRED
vintage dates (PAYEMS, GDP); ISM is not on ALFRED, so its dates follow ISM's rule (first business day, 10:00 ET),
to be checked on ISM's own calendar.

**Power of rung b (assumed inputs).** At 6.98 bp a true effect and SD 62 bp per event, 300 events give t ≈ 1.95:
power 50% for t ≥ 1.96, 62% at a one-sided 5%. Half the effect (the usual post-publication decay, McLean-Pontiff)
gives 16% and 25%. Before 2018-06 the events are in HPWZ's sample, so they add power only as a replication, not as
out-of-sample evidence. The yield if true is small: 7 bp × 36 events a year at 1x is about 250 bp a year gross, about 0.7 bp a day
of capital, before a round trip on each event.

## 6. Retained
- The premium is measured from 4 pm to five minutes before the release, on the E-mini, FOMC days excluded.
- FOMC's own drift fell to 3.96 bp (t 0.74) in 2012-2018; the three data releases held 6.98 bp (t 2.27).
- It is a risk premium paid for overnight impact uncertainty; its edge per day is small even if it survives.
