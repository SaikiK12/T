# Received sources: what was read, and where it went

[Repository home](../../README.md) · [Research guide](../README.md) · [Live methods queue](../../registry/methods.csv)

Each file here records a source that was read: what it is, how it was retrieved, and the exact scope read.
- **These are inputs, not results.** The live queue is [`registry/methods.csv`](../../registry/methods.csv), and a
  lane's result is in its own FINDINGS.
- **Some notes are frozen inputs of a lane** (their PREREG pins them by hash). The note says so; never edit one.
  Add a dated follow-up note instead.
- **New notes:** name them `<topic>_<yyyymmdd>.md` and add a row to the index below.
  - A reel or video the owner sent goes in a `reels_<yyyymmdd>.md` note and in the
    [owner table](#owner-sent-reels-and-videos).
  - Web searches are logged in [`registry/web_searches.csv`](../../registry/web_searches.csv), following
    [`docs/guides/WEB_SEARCH.md`](../../docs/guides/WEB_SEARCH.md).
- **Check before publishing:** run `python scripts/check_method_intake.py` and `python -m lab integrity`.

## Index, newest first

| Date | Note | What it is |
|---|---|---|
| 2026-12-26 | [harvest_20261226.md](harvest_20261226.md) | Collection run with the owner's fetch tool: 556 queries, 7,243 pages; what was kept (R944, the portfolio page's rules) and one bug found in the tool |
| 2026-12-23 | [method_atlas_traders_20261223/](method_atlas_traders_20261223/README.md) and its [catalog](source_catalog_atlas_traders_20261223.csv) | ATLAS-T method atlas, traders' canon and crypto anomaly zoo: 23 cards (Turtle rules, Kaminski-Lo, Fung-Hsieh, Hurst-Ooi-Pedersen, AQR tail hedging, Thorp, MacLean-Thorp-Ziemba, CPPI gap risk, BIS crypto carry, Liu-Tsyvinski(-Wu), Cong et al., 2026 replications, Galaxy/Kaiko 10/10, HSBC-IBM and its null-circuit test, Boyd MPC, Binance's 2025-10-11 depeg fix), exact pages and sha256, cited-only books listed; queue rows M930-M938; checks in `scripts/atlas_traders_checks.py` |
| 2026-12-22 | [method_atlas_econ_20261222/](method_atlas_econ_20261222/README.md) and its [catalog](source_catalog_atlas_econ_20261222.csv) | ATLAS-E method atlas, economic schools: 29 cards (limits to arbitrage, adaptive markets, carry and timing, microstructure, crypto structure, practitioners, econophysics), exact pages read, open copies only (NBER PDFs 403); aliases AE-*; queue rows M1230-M1240; checks in `scripts/atlas_econ_checks.py` |
| 2026-12-22 | [method_atlas_20261222/](method_atlas_20261222/README.md), with its [catalog](source_catalog_method_atlas_20261222.csv) | Method atlas, mathematical schools (ATLAS-M): 25 cards with exact read scopes (change points, regimes, DMA with forgetting, HAR, Hedge/Fixed Share, OLMAR, forgetting bandits, Gârleanu-Pedersen, no-trade band, OU stopping, fractional Kelly, RL, adaptive conformal, drift, EVT and ES backtests); ten equations checked in `scripts/atlas_checks.py`; queue rows M1200-M1208, aliases `MA22-*`; review `docs/reviews/method_atlas_math_20261222.md` |
| 2026-12-21 | [bls_schedule_20261221/](bls_schedule_20261221/) | BLS CPI and Employment Situation 2027 release schedules (bls.gov schedule pages via Wayback captures of 2026-12-13/14; bls.gov answers 403), the 24 dated 2027 releases and receipt; hashed by R753 |
| 2026-12-21 | [defi_rates_20261221/](defi_rates_20261221/) | Rate-model pages of Aave V3 (two-slope utilization curve, suppliers paid by borrowers net of the reserve factor), Compound III (supply/borrow kink models, APR formula), Morpho (AdaptiveCurveIRM, 90% target, supply = borrow x utilization x (1 - fee)) and Spark Savings (Sky Savings Rate set by Sky Governance, funded by borrowing fees and T-bills), text with receipt; hashed by R752 |
| 2026-12-21 | [deribit_fees_20261221/](deribit_fees_20261221/) | Deribit "Fees" (updated 2026-12-16), "Inverse Options" and "Standard Margin" articles read through the help-center API, with receipt: options 3 bp taker capped at 12.5% of the option, BTC/ETH daily options exempt from delivery, 0.015% delivery otherwise, short-option margin 0.15 + mark; hashed by R751 |
| 2026-12-21 | [macro_calendar_20261221/](macro_calendar_20261221/) | US CPI, payrolls and FOMC release calendar 2020-2027 (ALFRED first vintages, federalreserve.gov) and its receipt; hashed by R750 |
| 2026-11-25 | [oracle_frontiers_20261125.md](oracle_frontiers_20261125.md) | Seo et al., 24/7 equity-perpetual oracles (arXiv 2608.09188, read in full): closed-window marks are oracle-network fixed points; funding sets speed, not target; the reopen decomposition; OKX imports Hyperliquid's oracle (0.343); what it means for R530 and R466 |
| 2026-11-25 | [nagel_evaporating_20261125.md](nagel_evaporating_20261125.md) | Nagel, "Evaporating Liquidity" (NBER w17653, read in full): short-term reversal = return of liquidity provision, (1/γ)σx; about 40% of closing-price reversal is bounce; hedge conditional beta; common-factor reversals pay only at high VIX; what it means for the weekend fade |
| 2026-11-24 | [perp_fundamentals_20261124.md](perp_fundamentals_20261124.md) | He, Manela, Ross & von Wachter (arXiv 2212.06888, read in full): funding = cash rate under unlimited arbitrage; the gap is the price of leverage bounded by arbitrage capacity W/m; clamp-correct convergence at retail costs; our supply count for 2025-26 |
| 2026-11-24 | [venue_failure_20261124.md](venue_failure_20261124.md) | Venue failure base rates (Q3): 822 exchanges, 40% closed, about 10%/yr; hazard ratios by coins traded, fiat and US customers; 47% recovery where known; per-venue rates for `scripts/stake_kelly.py` |
| 2026-11-23 | [reels_20261123.md](reels_20261123.md) | Owner reels: an NQ order-flow day-trading funnel (caption only; tested families R349/R211/R226 NULL; R522 explains whale prints on thin books) and one post that would not open. No test |
| 2026-11-21 | [points_value_20261121.md](points_value_20261121.md) | What venue points programs paid per dollar of volume. **First figures wrong by about eight times (a division), measured again on 2026-12-22 (POINTS1):** Hyperliquid 24 bp, median of 13 others 4.6, the five since December 2025 between 0.4 and 2.5 |
| 2026-11-20 | [venue_yield_20261120.md](venue_yield_20261120.md) | Collateral yield and incentives on the owner's venues, read by Claude directly (M475, family V1): Hyperliquid portfolio margin pays 2.65%/yr on idle USDC (live, formula checked) above a $10k account; Aster USDF trading rewards need $50k weekly volume |
| 2026-11-20 | [reading_round_20261120.md](reading_round_20261120.md) | First round by the protocol: four Haiku readers at 85-89k tokens each (about 55% less than 2026-11-19); fills on thin books, funding persistence (no measured half-life found), venue failure base rates, EU retail rules (2:1 crypto cap checked on ESMA's site) |
| 2026-11-20 | [reading_protocol.md](reading_protocol.md) and [questions_20261120.md](questions_20261120.md) | How to read: question first, locate pages with `scripts/read_source.py`, mini-cards; the four questions the carry books need answered now |
| 2026-11-19 | [library_digest_20261119.md](library_digest_20261119.md), with the five readers' notes in [library_20261119/](library_20261119/) | Five Haiku readers, about 100 legally free sources in five domains (targeted reads, scopes in the notes); ranked against cost, sizing and inference |
| 2026-11-19 | [large_scale_inference_20261119.md](large_scale_inference_20261119.md) | Deep reading on large-scale inference (Efron's papers, Harvey-Liu-Zhu, deflated Sharpe), exact scopes; the 9.8M-trial bar as the wrong family for confirmations; R511's program-level posterior |
| 2026-11-19 | [anytime_valid_20261119.md](anytime_valid_20261119.md) | Deep reading on anytime-valid inference (Ramdas et al., Waudby-Smith & Ramdas, Howard et al., Ge & Liu), exact scopes; the HAC mixture monitor in `lab/anytime.py`, R512's rule |
| 2026-11-16 | [fee_map_20261116.md](fee_map_20261116.md), with its [venue](fee_map_20261116_venues.csv) and [book](fee_map_20261116_books.csv) tables | Fees from official pages; taker cost by zero-fee route; five cost levers; C14 re-priced. Frozen R497 input |
| 2026-11-16 | [reels_20261116.md](reels_20261116.md) | Owner reel: an ad for the LSE data vault. No test |
| 2026-11-13 | [hlp_llp_lit_20261113.md](hlp_llp_lit_20261113.md), its [folder](hlp_llp_lit_20261113/) and [catalog](source_catalog_websearch_20261113.csv) | HLP, LLP and LIT mechanics; large moves in R446/R447; M536, M537 |
| 2026-11-13 | [lit_hype_unlocks_20261113.md](lit_hype_unlocks_20261113.md) and its [catalog](source_catalog_linstart_20261113.csv) | LIT and HYPE unlocks against R265's rule; M538. Frozen R484 input |
| 2026-11-13 | [adl_venues_20261113.md](adl_venues_20261113.md) | Auto-deleveraging on 2025-10-10/11 by venue, for R487 (M534) |
| 2026-11-13 | [usde_flow_20261113.md](usde_flow_20261113.md) | USDe supply flow and perp funding: prior art for R488 (M535) |
| 2026-11-12 | [websearch_wave_20261112.md](websearch_wave_20261112.md) and its [catalog](source_catalog_websearch_20261112.csv) | Carry red team, and the passive-yield hurdle for R483 |
| 2026-11-12 | [m532_hedge_20261112.md](m532_hedge_20261112.md) | How to hedge the roll carry of M532 |
| 2026-11-12 | [idea_wave8_20261112.md](idea_wave8_20261112.md) | Three shelved rows (M521-M523) read again on the web |
| 2026-11-11 | [idea_wave4](idea_wave4_20261111.md), [5](idea_wave5_20261111.md), [6](idea_wave6_20261111.md), [7](idea_wave7_20261111.md) | Web-research lenses on edges reachable from France |
| 2026-11-11 | [hip3_venues_20261111.md](hip3_venues_20261111.md) | Hyperliquid HIP-3 dexes: fees, funding, listings |
| 2026-11-11 | [perp_vaults_20261111.md](perp_vaults_20261111.md) | Perp-DEX vaults beyond HLP and LLP |
| 2026-11-11 | [lp_pools_20261111.md](lp_pools_20261111.md) | JLP, GMX GM/GLP and Aster ALP pools |
| 2026-11-09 | [edge_loop_20261109.md](edge_loop_20261109.md) | The edge loop's first tick: one new row, three ideas dropped before any data |
| 2026-11-09 | [reels_20261109.md](reels_20261109.md) | Owner reels of 11-09, 11-10 and 11-12 |
| 2026-11-08 | [crash_data_access_20261108.md](crash_data_access_20261108.md) | M485 crash-data sources: documented, not acquired |
| 2026-11-08 | [treasury_benchmark_20261108.md](treasury_benchmark_20261108.md) | Treasury quotes are not cash-account returns |
| 2026-11-08 | [fred_scope_20261108/](fred_scope_20261108/README.md) | DTB3 source-scope plumbing |
| 2026-11-08 | [reels_20261108/](reels_20261108/REVIEW.md) | Three owner reels |
| 2026-11-07 | [reels_20261107.md](reels_20261107.md) and its [receipts](reels_20261107_receipts.json) | Two owner reels on spoofing (read by Codex) |
| 2026-11-07 | [atomic_v2_20261107/](atomic_v2_20261107/SOURCES.md) | Atomic on-chain route: source qualification |
| 2026-11-07 | [lighter_contract_20261107/](lighter_contract_20261107/SOURCES.md) | Lighter roles and a closed accounting hypothesis, for R427 |
| 2026-11-07 | [maker_pilot_20261107/](maker_pilot_20261107/SOURCES.md) | M474 maker pilot: restored source, not a new forward sample |
| 2026-11-07 | [rwa_funding_qualification_20261107/](rwa_funding_qualification_20261107/SOURCES.md) | M449: WTI/Brent funding history exists; its cash units are unqualified |
| 2026-11-04 | [market_inputs_20261104/](market_inputs_20261104/README.md) | Market input capabilities and the equation map |
| 2026-11-03 | [web_deep_20261103.json](web_deep_20261103.json), its [catalog](source_catalog_webdeep_20261103.csv) and cards SRC1103-* | Web-deep wave: 35 public sources, four lenses; M460-M467 |
| 2026-11-03 | [bls_schedule_20261103/](bls_schedule_20261103/) | BLS release-schedule capture and receipt |
| 2026-11-03 | [funding_notional_20261103/](funding_notional_20261103/README.md) | Funding settlement-value source check |
| 2026-11-02 | [m090_content_v2/](m090_content_v2/README.md) | M090 content-proof trust material |
| 2026-10-29 | [deep_leads_batch_20261029.json](deep_leads_batch_20261029.json) | Nine primary-source refinements (SRC26-032-040) |
| 2026-10-29 | [reels_tradingview_batch_20261029.json](reels_tradingview_batch_20261029.json) | Owner reels and three TradingView Pine sources (SRC26-041-046) |
| 2026-10-28 | [hft_corpus_20261028.md](hft_corpus_20261028.md) and its [catalog](source_catalog_hft_20261028.csv) | The owner's HFT corpus: 46 sources; M434-M439 |
| 2026-10-20 | [source_methods_20261020.json](source_methods_20261020.json) | The source-method bundle, checked by `scripts/check_method_intake.py` |
| 2026-10-20 | [owner_scope_20261020.json](owner_scope_20261020.json) | Four owner messages kept verbatim, with their concepts |
| 2026-10-20 | [providers](source_catalog_20261020.csv) and [tooling](source_catalog_tooling_20261020.csv) catalogs | Data providers and engineering tools reviewed |
| ongoing | [cards/](cards/) | Source cards, from [`templates/research_card.md`](../../templates/research_card.md) |

## Owner-sent reels and videos
Every link the owner sent, where it was read, and what came of it. "Not read" means Instagram showed a login page;
no login or workaround is used. The owner can paste the caption or the account name instead.

| Sent or read | Reel or video | Read in | Verdict |
|---|---|---|---|
| 2026-11-23 | [Df-njzUqrZn](https://www.instagram.com/reel/Df-njzUqrZn/) (@trademello) and [DgApQfVO-dy](https://www.instagram.com/reel/DgApQfVO-dy/) | [reels_20261123.md](reels_20261123.md) | Caption read for the first (an NQ order-flow funnel, grade D, no test); the second would not open |
| 2026-10-19 to 11-03 | About twenty Instagram reels | [`docs/REELS_TRANSCRIPT.md`](../../docs/REELS_TRANSCRIPT.md) | Each one is mapped to the queue there; several led to lanes (for example R306, R307, M320) |
| 2026-10-21 to 10-29 | The owner's TikToks | [`docs/archive/VIDEO_DIG.md`](../../docs/archive/VIDEO_DIG.md) | Led to R283 and R284, among others |
| 2026-10-29 | `DZvAMYZA1ae`, `DdTNtTLNSLU` (IV Walls, TradeX ORB) | [reels_tradingview_batch_20261029.json](reels_tradingview_batch_20261029.json) | Source refinements only; no test |
| 2026-11-07 | `DcLxgVqzv9T` (Sarao and the flash crash), `DbrjiwqT3FS` (spoofing) | [reels_20261107.md](reels_20261107.md) | Context: displayed orders are not trades. Already covered by M437 and M439 |
| 2026-11-08 | `DfVJWnfMysj` (prop-firm compounding), `DfdWYmkv6Cy` (QQQ options flow), `Dc7BZU2hqaC` (iFVG) | [reels_20261108/REVIEW.md](reels_20261108/REVIEW.md) | Grade D each: simulated or selected results |
| 2026-11-09 | `DcJ9DLDB9qr` (a direction bot from thousands of simulations) | [reels_20261109.md](reels_20261109.md) | Grade D: a sales funnel. The lab measured that pattern (R263 and R332, NULL) |
| 2026-11-09 | `DecTVbPop3a` (finding startup ideas) | [reels_20261109.md](reels_20261109.md) | Not about trading |
| 2026-11-10 | `Dfgamuvo3WE` (US personal finance) | [reels_20261109.md](reels_20261109.md) | Grade D: no trading method |
| 2026-11-10 | `Db-_4UqI_iq` | [reels_20261109.md](reels_20261109.md) | Not read |
| 2026-11-12 | `DfnLTPTCILu` (a tier list of quant models) | [reels_20261109.md](reels_20261109.md) | Grade C: education, no rule |
| 2026-11-12 | `DeoTlhAs0FE`, `DfnDCP9xLKi` | [reels_20261109.md](reels_20261109.md) | Not read |
| 2026-11-15 | Two TikToks (`ZN85sA5Qm`, `ZN85por96`) | Draft PR #100 (OpenHands), not merged yet | No rule; the second maps to M500 (Cboe SKEW) |
| 2026-11-16 | `Dft1L9kyuhA` (an ad for the LSE data vault) | [reels_20261116.md](reels_20261116.md) | Grade D: no purchase, no test |

## Pass history
The text below is the guide as it was written pass by pass, from 2026-10-20 to 2026-11-13. It keeps facts not
repeated elsewhere: counts at each pass, read scopes, and limits. Read it for history; the index above is current.


The [2026-11-04 market-input supplement](market_inputs_20261104/README.md) links
the existing discovery guide's fourteen cross-family observation/equation lenses to
ten bounded official-source capability records and R403's two-archive metadata
qualification. Documented, qualified and acquired inputs remain separate;
unknown clocks, historical availability and cash mechanics are not inferred.
No new method ID, predictive trial or strategy result follows from the map.

The operating panel is `docs/PANEL.md`; the live methods queue is `registry/methods.csv`. Files here are source-reading inputs, not another priority list or authority to run a study.

Current received scope: 439 source records/aliases and 174 catalog/tool entries; the queue holds 373 rows.

The [2026-10-29 deep batch](deep_leads_batch_20261029.json) adds nine bounded primary-source refinements
(SRC26-032–040), with source cards and existing queue aliases. It separates quarter-hour execution evidence
from long-horizon association, identifies both of M440's unnamed papers, and records funding cash/version limits.
Directly received PDF/HTML hashes and unread scopes are explicit. No strategy was registered or scored.


Web searches follow [`docs/guides/WEB_SEARCH.md`](../../docs/guides/WEB_SEARCH.md) and are logged in [`registry/web_searches.csv`](../../registry/web_searches.csv).

The [2026-11-13 HLP/LLP/LIT intake](hlp_llp_lit_20261113.md) (ledger WS0011-WS0019,
[catalog](source_catalog_websearch_20261113.csv), cards SRC1113-001/-006, bodies in
[`hlp_llp_lit_20261113/`](hlp_llp_lit_20261113/)) reads Lighter's LLP, fee and LIT mechanics and Hyperliquid's HLP
and assistance-fund pages, and describes the large moves in series R446/R447 already read (to 2026-11-10).
- Lighter's keyless `exchangeMetrics` gives daily LIT buybacks; February to September 2026 they equal maker plus
  taker fees within 1.8%.
- DefiLlama (secondary, UNVERIFIED) schedules a 3.194m LIT/week team and investor unlock from 2026-12-29.
- It adds M536 (LLP day return as the house's P&L signal) and M537 (LIT buyback flow), both UNTESTED.
- No trial and no cross-series statistic was computed.
- The [LIT and HYPE unlock follow-up](lit_hype_unlocks_20261113.md) (WS0020-WS0021, SRC1113-012) finds no event
  under R265's cliff rule in 2026-11-13..2027-03-31, queues M538 (insider linear-start short, UNTESTED) and reads
  what the 2026-12-29 LIT stream means for R447. The intake note itself is a frozen R484 input and stays unchanged.

The [2026-11-12 web search wave](websearch_wave_20261112.md) (ledger WS0002-WS0008,
[catalog](source_catalog_websearch_20261112.csv), cards SRC1112-001/-007/-008/-009/-010) red-teams the carry family
and fixes the passive-yield benchmarks for R483 (M478, M481).
- DefiLlama's free yield endpoints shut down on 2026-11-13. The sUSDe and Aave v3 Core USDC/USDT histories were
  captured unread with sha256 before that date.
- sUSDe is not offered to EU/EEA residents.
- Aave's `apyBase` is an APR.
- It adds M534 (ADL stress bound for 2025-10-10) and M535 (USDe flow and funding).
- No return or APY statistic was computed.

The [2026-11-03 web-deep wave](web_deep_20261103.json) ([catalog](source_catalog_webdeep_20261103.csv), cards SRC1103-*)
read 35 public sources through four lens agents (ledgers of winners, exchange rulebooks, forensic and Korean sources,
2025-26 papers and prediction markets). Independent verifiers re-fetched every queue-changing claim and contradicted
three (HL funding cap 4%/h, hyperp cap 10x, a never-reverting Binance hourly switch). It adds M460-M467: an unread
population for the settlement scalp (Binance 1 h-interval settlements), the forced-switch natural experiment, Lighter
roll steps, the ex-dividend funding atom, two Korean events, and two persistence tests that wait on the owner's pull
approval. M291 is BLOCKED because prediction markets are not legal in France. No price, return or trial was computed.

The [owner-reel and TradingView follow-up](reels_tradingview_batch_20261029.json) adds six source refinements (SRC26-041–046), including complete reading of three public Pine sources. It records exact code versions and costs/timing limits, distinguishes the unavailable IV Walls speech from the received ORB frames, and proposes one four-arm parent/filter comparison. No Pine code was compiled or republished, no market outcome was computed, and the existing queue statuses remain unchanged.

The owner's HFT/crypto-microstructure corpus (2026-10-28) adds 46 catalog entries in
[`source_catalog_hft_20261028.csv`](source_catalog_hft_20261028.csv) (3,347 known pages, 37 index-only, 7 bounded
page fetches, 2 abstract pages) and two queue rows, M434 and M435. [The intake note](hft_corpus_20261028.md) holds
the exact read scope, the venue-doc facts the fetches confirmed and the order of work. No book or paper body was
read, and no trial or market data was added. A targeted check of the owner's second paste adds 8 rows
(`SRC28-047` to `SRC28-054`: Binance's quantitative-rules FAQ fetched, six sources known from search summaries only,
one known by title) and notes on M427, M429 and M433; its pasted claims that could not be found are listed in the
note's addendum as unused. A third paste (Kraken, Bybit RPI, intra-second phase) adds `SRC28-055` to `SRC28-059` and queue rows M436-M439; it also corrects the earlier statement that the '125 million fills' figures were not found (Gatto, SSRN 7461901, simulated last-in-queue fills; seen in search results only). A fourth paste (BTC option expiry, Lighter WTI participant identity, a downgrade of the weekend-WTI direction idea, natural-gas EIA, wheat, 0DTE) adds `SRC28-060` and `SRC28-061` (live checks of the Deribit and Lighter public feeds) and queue rows M440-M446; its papers and numbers were reported in review and not read. A fifth paste (EIA second-stage drift, WTI venue disagreement and reopen re-anchoring, USDA, 0DTE, prop-wrapper arithmetic) adds `SRC28-062` to `SRC28-064` and queue rows M447-M453, updates M321 and M443-M446, and led to R368 (NULL, underpowered) on Binance TradFi perp minute bars; its papers and rules were reported in review and not read. A targeted M444 source pass on 2026-10-29 adds `SRC28-065` to `SRC28-068` and four source cards, plus a card for the already-catalogued EIA schedule `SRC28-064`: bounded sections of the 2021 natural-gas paper, the 2026 SSRN abstract, a pre-release Estimize snapshot and its data dictionary. A pre-release Trading Economics consensus snapshot adds `SRC28-069`; its 75 Bcf forecast is not directly comparable with Estimize’s 58.06 until Estimize’s unit is verified. R368 and frozen R369 remain unchanged. Cards for sources that do get read follow
[`templates/research_card.md`](../../templates/research_card.md).
The R329 source-only routing review and R330 owner conditional-level hypothesis are retained in [R330 sources](../../experiments/level_probability_v1/sources.json). One new M412 method differs from earlier exact MSNR/pivot/flow scopes; proper probability scores do not by themselves prove calibration or net profit. [R330 results](../../experiments/level_probability_v1/FINDINGS.md) retain zeroactivity for the preselected model, worse paired probability scores and negative2x/3x active controls. The original signguard audit failure and separate audit-only correction are explicit; no executable profit, prospective day or private institutional strategy is claimed.
The [R327/R328 dated-carry component](../../experiments/dated_carry_v2/FINDINGS.md)
supplements the existing M244 alias with 46 bounded Deribit contract/fee/settlement/API
scopes; these are mechanics, not new strategies. All 407 old method objects and alias
bytes stay intact. Seven sealed current responses support 162 conditional terminal
values; 54 depth failures and the original ratio-format driver failure remain.
Coin ownership, daily versus final settlement and terminal conversion are explicit;
unknown routing costs and actual payouts prevent a net-edge or prospective claim.
The bounded [R317 fee/crossing diagnostic](../../experiments/fee_routes_v1/FINDINGS.md) adds15 source refinements: nine fee/order/account scopes (including all received staking tiers and weak advanced/maker alternatives) and six protocol-state/index scopes. All352 earlier objects remain exact. Eight post-hoc conditional fee paths preserve the original reserve on already-seen R316 books; source schedules are not owner fees or net-return evidence. Prover tree ordering is not deployed/proof/API verification.
The bounded [R316 warm/cold comparison](../../experiments/warm_values_v1/FINDINGS.md) adds six exact engineering/value-source scopes in `warm_value_source_contract_20261025`, retaining all346 prior objects. Clockless Lighter REST prices, computed oracle policy, hourly perps marks, unspecified rate scaling and unproven snapshot age remain distinct. Worker readiness never freshens a market value; exact current receipt/cost results and limits are in the linked findings.
The bounded [R315 funding/value diagnostic](../../experiments/funding_values_v1/FINDINGS.md) adds nine mechanical records in `funding_values_contract_20261025`: linear/inverse cash, batch inclusion, hourly index notional, estimated/settled rate roles, REST system time, both weak ticker alternatives and session uncertainty. All 337 earlier method objects remain intact. Source-typed ledger fixtures pass; two delayed altcoin displayed-cost rows still have no jointly fresh fair/index publications. This is no return or new paper result.
The bounded 2026-10-24 primary-equation reading adds 20 records/aliases, two distinct blocked control/stopping methods and a tested book-consistency component; [the compact synthesis](../../docs/archive/PRIMARY_EQUATIONS.md) links exact source versions/read scopes. No new market outcome or prospective paper day was produced.
The owner's additional Instagram reel `Dec0l3vtE3f` is retained as received but unread: the normal public fetch was throttled and its exact-shortcode search returned no result. No speech, caption or method is attributed to it.
The bounded [R314 live depth measurement](../../experiments/depth_quotes_v1/FINDINGS.md) verifies the existing PR26-LIGHTER-SEQ scope: 43/144 full versus 9/144 same-state top-only cost rows, five delayed altcoin rows but none with both fresh fair/index references. `depth_contract_verification_20261025` retains the four official source identities and open session/clock mechanics; it adds no source-method row, alias, predictive trial or paper day.
The 2026-10-23 owner TikToks add 20 caption scopes and five method groups; M403 separately records the capital study.
All 279 earlier source records and their versions remain intact. Counts in older pass descriptions below refer
to historical snapshots. This is bounded extraction, not complete library coverage or strategy validation.

The two reels received 2026-10-23 add six caption/article process leads in `instagram_quant_process_delta_20261023`: falsifiable hypotheses, forecast-to-costed-portfolio evaluation, low-correlation breadth, horizon-matched validation, two-sided live-surprise learning and latency-tier context. They map to existing M167/M026/M088/M165; the reels were not transcribed, no queue row or trial was added, and the Jane Street interview speech was inaccessible.

The bounded `reels_delta_reconciliation_20261023` adds five source instances for reels 15–17 to the same JSON and alias table: MSNR→M323/R306, risk reversal→M174/R307, stress diagnostics→M324, post-stress reversal→M325/R308, and the unspecific incentives statement→CONTEXT. All market methods already had canonical rows/results; the delta adds no tests, queue rows or outcomes. Full-channel and external-source limits remain explicit.

Latest owner-video intake: `owner_tiktok_footprint_profile_20261023` in the existing JSON. Both complete public
ASR files were read, with hashes and exact timestamps; audio/frames were not inspected. Footprint definitions
are retained as features, and M404–M408 preserve profile reaction/reentry/breakout, POC bias and stateful variants
without treating R290's related NULL as complete exclusion. A two-history synthetic check shows that identical
OHLCV/quote-volume/count/aggressor totals can conceal different price-level POCs. Zero new market trials.

`source_catalog_20261020.csv` contains 30 provider or publisher entry points across market microstructure, options, on-chain lending/MEV, macro vintages, news, institutional data and practitioner media. Each row states the actual received scope, access boundary, existing queue relationship and unresolved verification. This is a source directory, not another methods queue: catalog discovery does not mean full-text extraction, possession of a dataset or a tested trading rule. No paid/private corpus was accessed, purchased or bypassed. Subscription prices, trial eligibility and MEXC-specific coverage are not assumed.

`source_catalog_tooling_20261020.csv` reviews 24 engineering tools from official capability/documentation excerpts.
Each records its role, overlap with qx/current code, a conditional disposition, material limitation and one open
validation question. Eighteen GitHub entries also retain a separately captured HEAD commit, README path and SHA-256;
six documentation-only entries remain explicitly unpinned. README hashes identify source versions, not a code audit
or proof that a mutable webpage excerpt was served from that exact commit. No tool was installed or benchmarked.
CCXT additionally has a narrowly scoped review of three named MEXC adapter functions, with a pinned code link/hash;
the remaining tool code was not audited.

The useful distinctions from this pass are:

- hftbacktest models queue/latency but its replay cannot simulate our own market impact; tick inputs remain required.
- cryptofeed's reviewed support list marks MEXC **spot**; neither that nor CCXT's exchange listing proves the needed
  perpetual channels, settlement clocks or fee path work.
- The pinned CCXT MEXC `fetch_funding_rate_history` function reads one requested page and filters `since` on the
  returned rows. Calling it once with an old `since` must not be treated as proof of a complete historical backfill.
  An explicit bounded page/interval-coverage check remains necessary; this is source inspection, not an API test.
- Polars/DuckDB/DataFusion share parts of the query role. Their speed is unmeasured here; choose one bounded
  comparison before adding multiple engines. Polars documents fallback to in-memory for some operations.
- Hypothesis/Proptest/Criterion can target accounting invariants, cross-language parity and performance regressions.
  Randomized tests do not replace explicit boundary fixtures; benchmarks do not establish a trading edge.
- MLflow/DVC/Prefect overlap tracking, versioning and orchestration already held in Git/manifests/the loop. They are
  optional mirrors or candidates, not replacements for the frozen registry or an authority to launch new studies.
- OpenTelemetry is instrumentation rather than storage; Prometheus is operational metrics rather than exact cash
  accounting. ECharts and Lightweight Charts are views; the latter has explicit attribution requirements.

Every row's `open_question` is unresolved research, not a task scheduled to run automatically. Still-unreviewed
families include durable orchestration alternatives, lake/versioned storage, Rust dependency/security tooling,
document/transcript extraction, desktop/table-grid alternatives and deterministic feed-recovery protocols. Future
passes should examine those gaps or specific library code/issues, rather than relabeling this catalog exhaustive.

`source_methods_20261020.json` preserves the original 164 atomic method/claim records from CLAIMS, ALTCOIN_LEADS, CONCEPTS, SOURCES, Quantpedia and coverage notes, then appends 37 records from the two earlier Instagram reels, the three owner-provided TikToks and 12 additional public video sources, followed by a second 34-record discovery batch. Every media record retains whether it came from captions, an official recap/transcript, a description or a secondary summary. Weak, incomplete and contextual methods remain visible. This is not full-book/full-paper reading or exhaustive internet coverage.

`owner_scope_20261020.json` preserves four owner messages verbatim with UTF-8 hashes and 21 distinct received concepts. The six optional-axis concepts retain shorter-horizon/scalping, MEXC/other-venue futures, order-book inputs, leverage and confidence sizing; the follow-up adds an implementation workflow request. Related aliases now include M264 (scalp), M265 (leverage) and M266 (confidence carry), while M267 (settlement-window carry) remains a separate Claude-selected operationalization. Exact queue mechanics are not attributed to the owner. Separate audit notes identify reusable sizing helpers and missing weighted-ledger/account mechanics; they establish no profitability or probability calibration. The first 14 extraction objects and earlier literal sources/hashes remain unchanged. Existing family aliases do not create executable rules or extra market trials. M027's static optimizer study is in `experiments/optimizer_v1/`.

The six original source hashes and extraction provenance remain unchanged. The original two-reel transcript version is preserved in Git history and identified by its prior SHA in the consolidated digest. The new video intake was reconciled against existing methods before originally adding M234-M251 (source-IV M234 is now M284 after an earlier R257 claim was verified); several source components map to existing rows and do not create new tests. R231/R232 evidence paths are verified on the current base; R233's gate-selection result is reconciled separately. The negative-sign ALT1 source rule remains distinct from R219's positive-sign test.

All 250 source records map through `registry/methods_aliases.csv` to the existing live queue or an explicit context entry. Feature code and creator examples are not completed portfolio tests. Missing mechanics require formalization; a weak prior does not exclude a method. Source/method counts are not measured-market trial counts. Freeze each new finite study before measuring, preserve NULLs and report 1x/2x/3x costs. This intake adds only methods-queue rows and aliases; it does not change experiment rounds, frozen studies or forward journals.

The owner-requested Aleks Rosme account follow-up adds eight AR26 records from seven enumerated page/link references, bringing the bundle to 243 records/aliases. The earlier three TikToks were already present. Vendor Net Drift applications are explicitly distinct from creator-attributed rules; brochures and tool capabilities stay contextual. Full account enumeration and new speech transcripts were unavailable. The compact assessment is in docs/REELS_TRANSCRIPT.md; no new queue ID or strategy outcome was added.

The bounded MEXC mechanics follow-up adds six XM26 records from seven official-page excerpts: MMR-versus-leverage events, tick-size treatment, trigger-reference comparison, rejected-cover state modeling, index-source health and venue-specific funding-frequency transport. This brings the current bundle to 249 records/aliases; earlier counts describe their earlier snapshots. These are our unregistered proposals, not exchange recommendations or outcomes. Three standalone scopes have BLOCKED canonical allocations; other parent aliases are explicitly related scope, and the IN publication/effectiveness conflict is preserved. Three BLOCKED canonical rows were added after a room claim (current IDs M400/M401/M282; historical source IDs M280/M281/M282 preserved in collision receipts); no frozen specification, journal or strategy result changed.

The three distinct MEXC scopes have canonical BLOCKED rows M400/M401/M282 after reconciliation; original source M280/M281 allocations are preserved, while the live lab retains its different M280/M281 methods. They are unregistered; six source records do not count as six measured strategies.

The library pass adds ten provider entrypoints (30 total, plus24 tools) and one pinned QC Dynamic Breakout II source, now M283. At the prior intake snapshot there were250 source records/aliases; the live queue has since gained Claude's M261/M262 and the intake rows M235–M251/M280–M284 (source-IV now M284; original M234 is reserved for R257). A bounded follow-up read one pinned third-party Dynamic Breakout II implementation in full and found it materially diverges from the official method; this is source-fidelity evidence, not a method result. Directory entries remain discovery inputs, not extracted strategy corpora. Public access, subscription boundaries and failed QuantStart fetches remain explicit. The existing hourly automation now prioritizes bounded source/code/data extraction; its enabled state does not guarantee every execution or delivery.

`registry/method_id_reassignment_source_iv_M234.json` preserves the source-IV row, original alias/provider targets and claim lineage. Historical source-intake ranges retain their original M234 allocation with an explicit reassignment notice; current targets use M284. Source versions remain retained, and a reviewed-history entry names each accepted current digest.

`coinmetrics_community_inputs_20261021` in the existing JSON supplement records four Community input definitions for M092/M093, pinned official source versions and two tiny BTC/definition metadata responses. It distinguishes interval labels, calculation completion and historical availability; revised current-vintage data does not become point-in-time through a fixed lag. Current and estimated market cap differ, and active addresses do not supply search attention or holder concentration. Original methods/statuses and all queue rows are retained; no strategy outcome or large dataset was acquired.

`mark_price_contracts_20261021` records the bounded Binance/Gate mark-price contracts and source versions for a future M265 extension. It separates ignored activity fields, UTC coverage, preceding mark anchors and unresolved Gate timestamp roles. Binance archive paths are declarations, not inspected data; M269/R282 already covers the related wick factor. Synthetic code checks establish no observed history, liquidation fill or new PnL.

`blueshift_expert_allocation_20261021` enumerates nine rules, controls and allocator variants from three pinned official QuantInsti files, bringing the source bundle to259 records/aliases while retaining all272 queue rows. The no-regret example supplies concrete M026 mechanics, but a seven-case synthetic audit finds that its advisor scores disagree with its own target weights and method0 emits NaN on flat history. Kelly and inverse-volatility siblings are enumerated, not independently validated. Two of the four signals retain prior positions when no new signal occurs; fifteen-minute evaluation is not a short holding-period guarantee. The focused reproducible audit is [draftPR42](https://github.com/SaikiK12/T/pull/42); no market result, new M/R-id or canonical verdict change.

`intake_collision_reconciliation_20261021` preserves the original pending source M280/M281 rows, aliases and source objects in two collision receipts and moves only their current allocations to M400/M401. Existing live-lab M280/M281 meanings remain intact; no historical claim precedence, method change or measured trial is inferred.

`cftc_positioning_inputs_20261021` records the actual TFF schema and report-family/clock/vintage requirements for existing M100/M220. Five bounded primary sources distinguish entity classifications, backcast history, corrections and delayed issuance from scheduled release. A zero-row query confirms schema access without position records; contract coverage remains unqueried. Two2023 announcements establish late issuance days, while the2025 backlog table remains an intended schedule. This supplies no new rule, alias, outcome or historical point-in-time dataset.

`financial_hacker_hft_code_20261021` extracts one article body/addendum and its seven code blocks into seven strategy/replay/diagnostic/adapter records (266 source records/aliases total). M402 retains the exact event-clock basis rule as BLOCKED; R219/R250 do not test that rule. [DraftPR43](https://github.com/SaikiK12/T/pull/43) has five synthetic cases that compile only its fingerprinted signal function and expose incomplete spread certification and event-count sensitivity. The private BBO/asset list, Zorro replay and claimed profits remain unreceived/unvalidated. Static replay-tail/tie issues and separate quote/fill clocks are explicit. Current queue:258 exact main rows atd901ac7,22 earlier source rows,plusM402; no frozen/journal/result change.

`hftbacktest_mbp_queue_fill_20261021` extracts selected pinned MBP queue/fill CODE that was previously unread; earlier documentation excerpts are acknowledged. Seven queue/probability definitions and two exchange alternatives map to M087/M227 (275 source records/aliases; all 281 queue rows unchanged). The original FIFO fixture in [draft PR44](https://github.com/SaikiK12/T/pull/44) preserves every public depth and per-match print while own fills differ 10 versus 0. It is not an installed-model test or venue calibration. Partial GTC forced residual fills, exact TIF/tick-band limits, event ordering, quantity units and missing L3/private evidence remain explicit.

`quantconnect_joint_roll_momentum_20261021` records pinned M251 mechanics and two source-mentioned one-factor controls, plus one preliminary annual-turnover equity rule. [Draft PR45](https://github.com/SaikiK12/T/pull/45) runs the exact first roll block on seven invented cases: quote-unit rank reversal, all-deferred-contract candidates and selection/data boundaries. The linked Method uses log yield but contradicts itself on reference/traded maturities; the full iframe algorithm remains unread. M251 stays BLOCKED. Current M170/R301 NULL is preserved. Official Binance endpoint/header sources also confirm that our generic COIN-M import names base-asset volume as quote volume; cache/consumer/result impact is unassessed. All 296 live-lab rows and 22 other source rows remain exact; only source-owned M251 note updates. Current Claude reel additions are preserved with explicit pending-review/drift warnings; old source digests remain in Git.

The dated engineering follow-up in that supplement links [draft PR46](https://github.com/SaikiK12/T/pull/46): corrected names and verified completion receipts apply to future `coinm_1h_v2` exports. A code-only audit found price-only quarterly/R301/R307 consumers and whole-file fingerprints in R306/R307, so legacy files retain their provenance. All 807 Python tests pass (3 skipped); no market cache, outcome or acquisition was used. Generic contract-volume denomination and adoption in a new panel remain open.

[Draft PR48](https://github.com/SaikiK12/T/pull/48) clarifies document authority and classifies the existing experiment catalog; it retains every original line in five dated notes. Its source-header changes need version reconciliation when integrated; pending source-review flags here remain. This intake's integrity reader now accepts the exact typed claim, method-list and reserved-round annotations used by current frozen specs while retaining full-value, duplicate and mismatch checks. Against lab `5bb9309`, it verifies all 119 local frozen digests, with 0 errors and 12 explicit legacy/import warnings; the one planned draft is still unfrozen. All 41 focused metadata/intake/lookup checks and 826 full-suite tests pass (3 skipped). This is bookkeeping validation, not evidence of source completeness or a trading edge.

`alfred_vintage_availability_20261023` narrows SRC26-007 to the existing M094 macro-input dependency using five fingerprinted official API v1 pages. It separates as-of levels, revision deltas, initial-release values and source-release calendars; none establishes intraday FRED availability. API credentials, series coverage, source clocks, expectations and the lambda_m formula remain unresolved. No new method, alias, dataset, trial or result; M094 stays BLOCKED. Prior M096/M194 contextual associations are preserved in the supplemental provenance.

`aave_v3_liquidation_event_contract_20261023` inspects three pinned Aave v3-core Solidity files for the existing SRC26-011 liquidation input. The event emits constrained actual debt and liquidator collateral, and may transfer aTokens; it does not prove an external sale. Exact 0.95 close-factor boundary, oracle/decimal/fee units and missing deployment/block/first-seen contracts are retained. This is static source knowledge, not executed Solidity, chain data or a DeFi-to-MEXC strategy. M176/R252 and all queue rows remain unchanged.

`kalshi_history_availability_20261023` reads four official guide/OpenAPI pages for M098: separate moving market/trade archive cutoffs, inclusive candle-end clocks, nullable trade prices, dollar/fractional-contract units and public trade pagination. Source hashes and unread/access limits are retained; no history, private fills or executable event-to-MEXC rule acquired. M098 stays BLOCKED; Polymarket M291 is unchanged.

`blueshift_pairs_control_20261023` extracts one complete pinned weekly pairs example under M045. A finite precommitted source-only audit executes just its signal/order functions on invented values: finite middle z values flatten rather than hold, and hedge-ratio2 produces gross target7.5 despite leverage5. Helpers/platform/fills and market PnL remain untested; R250 NULL is unchanged. Reproduce with `python -m research.audit_blueshift_pairs /path/to/pair_example.py`; source hash is mandatory.

`arch_har_forecast_contract_20261023` reads the pinned official arch forecasting guide and HARX docstring for M018/M185. It separates RV conditional-mean forecasts from model residual variance, origin/target clocks and horizon-specific from integrated variance; analytical/simulation/bootstrap and lag alternatives are enumerated. No package/model/data run or QLIKE result. R217 NULL is retained; M185 sizing improvement remains an unvalidated aspiration.

`spot_perp_input_contracts_20261026` supplements six existing M047/M134 aliases with five MEXC spot input/protobuf/clock/access mechanics, retaining all407original method objects and alias rows. Nine bounded static GETs118731bodybytes include three failed pages; exact received/read/unread and Git tree/blob identities remain explicit. Separately frozen R324 verifies24constructed spot/perp accounting paths and captures139new public messages for BTC/WIF/SKR; raw inputs were committed before calculations. Source clock/quantity/snapshot, lot/status, ownerfee and eventfunding remain unverified, so no executable market PnL or prospective strategy day is claimed. Original methods and old results remain unchanged.

`spot_quote_cost_contracts_20261026` adds eleven exact public metadata/depth/clock/access mechanics to those same aliases,6staticGETs184953bytes. R325 preserves0computed tiers from two mechanical input incompatibilities; `spot_quote_input_bridge_20261026`/R326 repairs Decimal wire types and explicit0minimum lower bounds on the SAME22committed public responses, with0newrequests.72/108conditional cost tiers and24account models are rationally audited;36depth failures remain, no resize. Full-depth public-rate1x hurdles are25.18bpWIF and88.68bpSKR on tiny snapshots; actual spot quantity/increments, ownerfees/sourceage/funding/exits remain unverified. No original strategy outcome,407oldobjects or alias bytes changed; no new method/queue/prospective strategy day.

The October 28 @aleks_rosme TikTok adds `SRC26-031` and blocked alias `TT26-04-QQQ-GEX-FAILED-BUYERS` under existing M235. Its caption track is partial and not checked against speech; “4R/75 points” is unverified. The earlier October 20 clip is corrected to daily VAH, with its legacy alias id retained. No new queue row, trial or outcome was added.
