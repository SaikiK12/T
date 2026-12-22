# What the Gemini agent's work is for: its candidate rules, sorted (2026-12-08)

The owner, 2026-12-08: "Donc là y a réellement rien à faire, tout ce que gemini a fait sert à quoi".

**How this was made.**
- Two Haiku readers listed every candidate rule in the Gemini agent's seven reviews and five scripts (commits 8d539fca8
  and f61fafd80).
- They quoted rules and parameters only. No performance figure was read or quoted: those figures were computed on data
  inside the forward windows the lab keeps unread until 2026-12-22 (`docs/guides/ROOM.md`, Gemini rule 6).
- I checked the lines that matter myself: `scripts/five_family_extension_lab.py:131-135` and `:1316-1321` (LST
  discount), `scripts/live_paper_trader.py:371-372` (Pendle filter). Room claims not re-checked are marked R.

**What it is not.** It is not evidence for money yet:
- none of the rules has a registry row or a frozen PREREG;
- the windows that chose them run to 2026-12-07/08, so their own "out of sample" is the data that picked them
  (room GC01, GC02);
- trial counts are typed constants (GC12), and some missing yields are replaced by fixed values (GC06).

The lab's base rates say what that is usually worth: outside carry, in-sample passes have rarely survived here
(charts 0 of 20 decided, options 0 of 14, `scripts/base_rates.py`).

## The sort

| Group | Rules (reader ids) | Verdict |
|---|---|---|
| **New payers the lab has not tested** | LST discount on Binance (F4_T1 WBETH/ETH, F4_T2 BNSOL/SOL); Pendle PT held to maturity (D); Gains gUSDC deposit (the non-GMX leg of C); AHJ residual filter on carry (lit 3) | **worth registering** (below) |
| Variants of the lab's own carry (Kraken, Hyperliquid, Lighter, Binance) | A1-A3, E (PERSIST-FBC), F-G (deepened D3-D5), F1_T1-T6, J (Binance clamp band), I (Omega overlay) | same payer as R508-R515, which run now; their data overlaps the sealed windows. After the December reads, as variants of a confirmed family, with the maker-fee assumption (2.5 bp, `proprietary_edge_lab.py:2223`, R) replaced by measured costs |
| Re-tests of mechanisms the lab found NULL | M005/M030/M012 TA (R243, R247, R306, R246); M010 8 AM fade (R246); M011 round numbers (R249); M001-M013 xsec (R234, R236, R240, R242, R245, R260, R281); M042/M040 ML rankers (R299, R304, R332); F2 short variance (R209, R408-R410); F3 calendar (R432, R289, R223, R256); F4_T3 flush bounce (R303); M004 TradFi lead (R261, R368); B2/B3 (R382, R232) | no new test without a new reason (R ids from the readers) |
| Already running in the lab | F4_T4 Boros lock (R412, R413); vault throttles on HLP/LLP/GM (R446, R447, R449) | nothing to add |
| Not specified enough to freeze | E038, E037, E050, E042, E041, E008, E009, E030, E024; E025 ETF-flow window (no threshold) | ideas only |
| Portfolio allocators | H (D7/D8), F5_T1-T3, C+B, C+B+A3 | only once their sleeves pass on their own |

## The four worth registering

1. **LST discount, Binance WBETH/ETH and BNSOL/SOL** (family LST).
   - The lab's own check of 2026-12-01 closed stETH on Curve but left exactly this open: "thinner LSTs (rETH, cbETH,
     wBETH, weETH), whose redemptions are slower or gated. data.binance.vision serves WBETHETH hourly klines"
     (`docs/archive/lst_queue_check_20261201.md:42-44`).
   - The Gemini code is the rule, fully coded and causal: fair rate from a 90th-percentile envelope over the past 168
     hours, long the LST and short the underlying below the entry discount, out above the exit
     (`five_family_extension_lab.py:131-145`, `:1316-1321`).
   - Data: public Binance hourly klines. History to 2026-11-18 for a gate-0 test, and paper from now on.
   - Against it: the 12-01 lens, "count the chances": stETH gave one touch in 3.3 years.
   - **Update, same day:** a count and a taker-fill pilot leave it open but fee-limited: as an overlay it adds
     +0.16 to +0.48 bp a day before fees, and the code's close fills book the bid as a buy price
     (`docs/archive/lst_discount_count_20261208.md`).
2. **Pendle PT held to maturity** (family fixed yield).
   - The filter is `liq >= 2_500_000 and imp >= 8.0 and dtm >= 30` (`live_paper_trader.py:371`).
   - Held to maturity, the yield is fixed at purchase in the underlying's units. What a test measures is the marks,
     the exit liquidity and the tail (depeg, hack). The mean is not in question.
   - The lab was blocked here for want of PT price history: "112 of 668 Ethereum factory markets return 404"
     (`docs/reviews/room_20261203/scout_defi_rates.md:23`). A forward paper lane on the live API needs no history.
   - **Update, same day:** the API does keep daily history for listed markets, expired ones included; what it
     drops is the failed ones (M508). The daily recorder `claude-pendle-recorder.yml` starts the
     survivorship-free forward record on 2026-12-09.
3. **Gains gUSDC deposit.** It is a vault: the lab's vault family is 0 of 2 decided, and the code has no counterparty
   term (GC10). It enters as a forward lane only, beside R446/R447.
4. **AHJ residual filter on carry** (lit 3). A refinement of the lab's confirmed family. It waits for the December
   reads, and for its clamp-band inputs to be defined (`verify_literature_edges.py:43-66`, R).

## Also of use
- **The live paper trader, the parallel arena and the dashboard** are the parallel bots the owner asked for on
  2026-12-08, with a live view the lab's GitHub lanes lack. They need their four defects fixed first (audit plan P0-2
  step 4), and they should run registered rules only.
- **The engine changes** (NaN-safe ordering, a stricter reserved-path check, funding summed per bar) are a candidate
  engine v2 on a branch.
- **Its arrival forced the guards.** The append-only and frozen-input checks now protect both agents
  (`docs/archive/repo_audit_plan_20261208.md`).

## Room conduct
- Reader B made one stray message call with a placeholder; it was denied and nothing was sent.
- Neither reader opened `paper_ledger/`, a journal or a reserved folder, by their reports.
