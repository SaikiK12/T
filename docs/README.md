# Documentation

[Accueil et calepin](../README.md) · [Every document, by role](#every-document-by-role)

**Open these first:**

| Need | Start here |
|---|---|
| What is true now | [STATUS](STATUS.md), rewritten in place |
| Understand the project without running code | [Guide en français](guides/START_HERE.fr.md) |
| Install, inspect, test or run the software | [Operator guide](guides/OPERATIONS.md) |
| The research rules | [GATES](GATES.md), [FOUNDATION](guides/FOUNDATION.md) and [AGENTS.md](../AGENTS.md) |
| Get everything back without Claude | [HANDOVER](guides/HANDOVER.md) |
| Any other note, audit or review | [The grouped index](#every-document-by-role) |

**How this folder is laid out:**
- **The top level holds only what is read now** (15 files since 2026-12-31): the status, the lessons, the owner's
  words, the gates and their addenda, the playbook, the method library, the strategy book, the reels table, the two
  generated views (PANEL, EDGE_MAP), and two pages that frozen files hash (VENUE_STRUCTURE,
  QUANTPEDIA_RESEARCH_REVIEW). The [index below](#every-document-by-role) groups every page by role.
- **Four working subfolders and one archive** (owner 2026-12-14: "rester minimaliste… il est nested"):
  - `guides/`: how-tos for people, in French and English, the handover, the scheduled checks, the carried-over rules
    (FOUNDATION), the agents' room (ROOM), the data sources and the web-search protocol;
  - `methods/`: one dossier per method;
  - `reviews/`: dated reviews and the Haiku room's reports, named `<topic>_<yyyymmdd>.md`;
  - `provenance/`: dataset identities;
  - and [`archive/`](archive/README.md): one flat folder for pages no longer maintained, with the table of every
    old path (frozen files still name some of them).
- **A new page goes into an existing file or folder.** A new folder needs a reason that it removes more than it adds.
- **Authorities:**
  - [`registry/methods.csv`](../registry/methods.csv) for current methods;
  - [`registry/rounds.csv`](../registry/rounds.csv) for registered rounds;
  - each lane's own PREREG and FINDINGS for its exact result.
  - This guide does not copy their status.

## The project in five lines
A pre-registered strategy-discovery lab for crypto perpetual futures.
- **Goal:** the best net PnL the owner can trade, proven on data the search never saw, and handed over through the
  gates in [`docs/GATES.md`](GATES.md).
- **Scope:** on 2026-11-16 the owner put MEXC, Binance, Gate and KuCoin back in scope, at their own access risk. These
  venues do not serve French residents with perps ([status](STATUS.md)).
- **What counts as an edge:** nothing does until it survives:
  - pre-registration;
  - its family's reality check;
  - an unread sample or forward paper days;
  - costs at 1x, 2x and 3x.

## Start here

| I want to… | Open |
|---|---|
| Understand the project and the identifiers | [Human reading guide](guides/START_HERE.fr.md) |
| See what is true now and what is next | [Status](STATUS.md), then the [live methods queue](../registry/methods.csv); [direction](archive/DIRECTION.md) keeps dated owner decisions |
| See the whole lab in one screen | `python scripts/lab_board.py` (repo health, stale labels, data end dates, recorders, open forecasts, refresh queue) and the [refresh queue](../registry/refresh_queue.csv) |
| See the strategies, their evidence and the money calendar | The owner's [notebook](CALEPIN.md) (French, one page, `python scripts/calepin.py`), the [strategy book](STRATEGY_BOOK.md) and the [December decision](archive/december_decision_20261125.md) |
| See every research plan's answer and next step | [Family ledger](reviews/family_ledger.md) and [Method dossiers (all 13 families)](methods/README.md) |
| See how the work is done after a discovery | [Quant playbook](QUANT_PLAYBOOK.md) |
| Read an experiment's actual scope and result | [Experiment catalog](../experiments/README.md), then its PREREG and FINDINGS |
| Find a source, a reel or a research design | [Research folder guide](../research/README.md) and the [intake guide](../research/intake/README.md) |
| Set up, inspect or run the software | [Operator guide](guides/OPERATIONS.md) |
| Make a change | [AGENTS.md](../AGENTS.md), then fresh writer claims in [issue #7](https://github.com/SaikiK12/T/issues/7) |
| See how Claude chooses, reads and improves | [CLAUDE.md](../CLAUDE.md) (its working chain) and [docs/LESSONS.md](LESSONS.md) (one lesson per session); [docs/METHOD_LIBRARY.md](METHOD_LIBRARY.md) (method passages from Feynman, Hamming, López de Prado and the queue) |

## Current status

**What is true now is one page: [docs/STATUS.md](STATUS.md).**
- It covers money, what runs, dates, and the charter of 2026-11-16 for how the project runs.
- It is rewritten in place; check its date.
- Why it exists: [the 2026-11-16 step-back review](reviews/stepback_20261116.md).
- The plan it follows to 2027-05: [plan of 2026-11-17](reviews/plan_20261117.md), revised the same evening after
  the [Haiku room](archive/room_haiku_20261117.md).
- Every experiment by family, in French: [CARTE.fr.md](guides/CARTE.fr.md) (generated by `scripts/carte.py`).

Coordination:
- [Issue #7](https://github.com/SaikiK12/T/issues/7) holds writer claims and handoffs.
- [Room #71](https://github.com/SaikiK12/T/issues/71) held Codex's subagent triage (historical).
- Codex has been unavailable since 2026-11-09. Its R420 runtime ends its dispatch by design on 2026-11-19, and
  [Operations](archive/OPERATIONS.md) keeps its details.

Process success, complete on-time data, and admission through the [research gates](GATES.md) are separate
states. This page does not copy changing returns, observation counts or process-health claims.

## Where things are

The tree of folders is at the foot of the [front page](../README.md).

Folder guides: [docs](README.md) · [registry](../registry/README.md) · [experiments](../experiments/README.md) ·
[research](../research/README.md) · [archive](archive/README.md) ·
[lab](../lab/README.md) · [scripts](../scripts/README.md) · [engine](../engine/README.md) ·
[dashboard](../dashboard/README.md) · [templates](../templates/README.md) · [tests](../tests/README.md).

## Use

Reading documents on GitHub needs no environment setup. After following the
[operator setup](guides/OPERATIONS.md#setup-inspection-and-explicit-execution),
these commands inspect existing metadata without starting a research run:

```sh
.venv/bin/python -m lab find funding
.venv/bin/python -m lab find --trace M290
.venv/bin/python -m lab find R400
.venv/bin/python -m lab status --state-dir /absolute/external/paper-runs --strict
.venv/bin/python -m lab integrity
```

Zero-dependency stdlib structural and empirical checks (run in any Python 3.11+ checkout, including partial snapshots):

```sh
python3 scripts/repo_audit.py
python3 scripts/edge_scan.py
python3 scripts/basis_dislocation_audit.py
python3 -m unittest discover -s tests -t . -v
```

- **The operator guide** holds environment installation, the complete test commands, explicit execution,
  paper-account examples and dashboard publication.
- **Before writing:** read [AGENTS.md](../AGENTS.md). Run the relevant checks, and the full suite before a code commit.
- **Generated catalogs** come from `scripts/catalog.py`. Stage intended registry and source changes before
  regenerating; `python scripts/catalog.py --check` reports stale views without rewriting them.

## Every document, by role

Read by task, not the whole list.
- **Authorities:**
  - [`docs/STATUS.md`](STATUS.md) for what is true now;
  - [`registry/methods.csv`](../registry/methods.csv) for ideas and their state;
  - [`registry/rounds.csv`](../registry/rounds.csv) for registered rounds;
  - each lane's PREREG and FINDINGS for its exact scope and result.
- **Marks:** documents marked **live** are kept current. Everything else is dated reference or history. Check its date,
  and check STATUS and the registry, before acting on it.
- **Why files do not move:** frozen PREREGs, pinned inputs and the source intake link to these paths. Moving a file
  would break a frozen link, so `docs/` stays flat and this index groups it instead.

**Where new writing goes**
- What is true now: rewrite [`docs/STATUS.md`](STATUS.md) in place.
- A lane's result: its own FINDINGS.
- A source, a web search, or a reel or video the owner sent: a dated note in [`research/intake/`](../research/intake/README.md),
  listed in that folder's guide.
- A dated review or audit: `docs/reviews/<topic>_<yyyymmdd>.md`.
- A how-to: `docs/guides/`.

### 1. Live: status, rules and operations
- [`STATUS.md`](STATUS.md) **live**: money, what runs, dates, and the charter of 2026-11-16.
  Its entries of 2026-11-17 to 2026-12-18 moved to [`archive/status_entries_202612.md`](archive/status_entries_202612.md) (2026-12-23).
- [`methods/README.md`](methods/README.md) **live**: ladder dossiers covering all 13 research families (`vaults`, `flow`, `calendar_weekend`, `forced_flows`, `carry`, `gex`, `xsec_micro`).
- [`QUANT_PLAYBOOK.md`](QUANT_PLAYBOOK.md) **live**: 30 steps before, right after and while a discovery lives, each tied to a check.
- [`CALEPIN.md`](CALEPIN.md) **live**, generated: the few methods that gained, month by month, with their state and next check, in French.
- [`STRATEGY_BOOK.md`](STRATEGY_BOOK.md) **live**: every strategy card, in French.
- [`reviews/family_ledger.md`](reviews/family_ledger.md) **live**: each research family's answer and next step.
- [`guides/START_HERE.fr.md`](guides/START_HERE.fr.md) **live**: the owner's reading guide, in French.
- [`guides/PASSATION.fr.md`](guides/PASSATION.fr.md) **live**: the handover of 2026-12-09, in French: what runs without Claude after 12-10, the calendar, how to read and restart.
- [`guides/CARTE.fr.md`](guides/CARTE.fr.md) **generated**: every registered experiment by family, in French.
- [`guides/OPERATIONS.md`](guides/OPERATIONS.md) **live**: operator guide: setup, tests, explicit runs.
- [`guides/CAMPAIGN_WORKFLOW.md`](guides/CAMPAIGN_WORKFLOW.md) **live**: how a research campaign runs in parallel waves: units, standards of evidence, time limits, integration.
- [`guides/REPO_HYGIENE.md`](guides/REPO_HYGIENE.md) **live**: the repo hygiene pipeline: audit, check, plan,
  enhance, verify, review, with a command, subagent and CI job per stage, and what never moves. First audit:
  [`reviews/repo_hygiene_20261221.md`](reviews/repo_hygiene_20261221.md).
- [`GATES.md`](GATES.md) **live**: the gates from an idea to the owner's money, and the reserved samples.
- [`FOUNDATION.md`](guides/FOUNDATION.md) **live**: conventions carried over from project S.
- [`DIRECTION.md`](archive/DIRECTION.md) **live**: the owner-approved direction and their dated decisions.
- [`ROOM.md`](guides/ROOM.md) **live**: how Claude and the other agents coordinate on issue #7.
- [`OPERATIONS.md`](archive/OPERATIONS.md): the durable paper runtime and Codex's R420 runtime, which ends its dispatch on
  2026-11-19.
- [`HANDOVER.md`](guides/HANDOVER.md) and [`handover/SCHEDULED_CHECKS.md`](guides/SCHEDULED_CHECKS.md): how to get
  everything back without Claude: what is in git, the data manifest, key names, scheduled checks.
- [`WEB_SEARCH.md`](guides/WEB_SEARCH.md) **live**: the web search protocol; searches go in
  [`registry/web_searches.csv`](../registry/web_searches.csv).
- [`PANEL.md`](PANEL.md): a generated snapshot; check its build time.
- [`loop/PROMPT.md`](archive/LOOP_PROMPT.md) and [`loop/STATE.md`](archive/LOOP_STATE.md): the edge loop's instructions and
  memory. The loop has been paused since 2026-11-13.

- **Not yet sorted into the groups above (added 2026-12-09, titles from each page):**
  - [Dossier: adaptive policy, a strategy that keeps learning, and how the large firms earn (DYN1)](methods/adaptive_policy.md)
  - [Rulebook: for each decision (size, hold, stop, share, execute), the best rule somebody measured, with the names, and the subjects never done here](methods/decision_rules.md)
  - [Dossier: dealer gamma (GEX) and signed option flow](methods/gex.md)
  - [Dossier: funding carry on perpetual futures (and its cousins)](methods/carry.md)
  - [Dossier: following announced sliced orders on Hyperliquid (closed 2026-12-31)](methods/announced_orders.md)
  - [Dossier: The return of a price when its outside reference comes back (dossier, opened 2026-12-25)](methods/calendar_weekend.md)
  - [Dossier: fund shares sold under the value of what they own (UK trusts, German property funds, French SCPI; started 2026-12-23)](methods/fund_discounts.md)
  - [Dossier: rights that come with a take-over (CVR)](methods/takeover_rights.md)
  - [Dossier: selling a coin before insiders receive their tokens (UNLOCK1, UNLOCK2)](methods/token_unlocks.md)
  - [Dossier: Pendle principal tokens held to maturity (GE2)](methods/pendle_pt.md)
  - [Dossier: redeemable tokens (LSTs, LRTs) sold under their redemption value, bought from sellers in a hurry and redeemed after the queue (started 2026-12-24)](methods/redemption_discounts.md)
  - [Dossier: selling volatility, an option sold and its price hedged away (VOL1; started 2026-12-24)](methods/volatility_sale.md)
  - [Dossier: twin prices, one company with two listed shares (TWIN1; started 2026-12-23)](methods/twin_prices.md)
  - [Dossier: the pre-announcement premium on the S&P 500 future (FM1)](methods/preannouncement.md)
  - [Dossier: passive (maker) execution at latency and cross-venue leads, Track C (M1000-M1002)](methods/c_micro_maker.md)
  - [Dossier: same-day and multi-week trend](methods/same_day_trend.md)
  - [The owner's messages, verbatim (the ledger that survives my context compressions)](OWNER_LEDGER.md)
  - [Master Repository Catalog, Completeness Audit & Open Gap Tracker (2026-12-08)](archive/MASTER_REPO_CATALOG_20261208.md)
  - [GitHub Sync Readiness & Conflict Resolution Report (2026-12-08)](archive/GITHUB_SYNC_AND_CONFLICT_REPORT_20261208.md)
  - [Brief for the Gemini agent: a long session of work, 2026-12-08](archive/GEMINI_BRIEF.md)
  - [GATES addenda: dated amendments and the reserved-sample reads table](GATES_ADDENDA.md)
  - [Mode d'emploi du carry Kraken + Hyperliquid (CARRY_KHL)](guides/MODE_EMPLOI_CARRY.fr.md)
  - [Le portefeuille vivant : les paris en lice, leurs gains par jour, et quand les changer](guides/PORTEFEUILLE.fr.md)
  - [Découverte : trouver un nouvel edge en six questions (qui paie, pourquoi, quelle règle, quel frottement, les deux côtés, la prochaine copie)](guides/DECOUVERTE.fr.md)
  - [Lectures de 2027 : quelles lectures, quand, et ce que tu verras (R877, R878, R922, R923, R924, R926)](guides/LECTURES_2027.fr.md)

### 2. Venues, costs and execution
- [Fee map and cost method, 2026-11-16](../research/intake/fee_map_20261116.md):
  - fees from official pages, and the taker cost of each zero-fee route;
  - five cost levers, in the order they pay;
  - C14's Binance + Gate carry, re-priced with venue fees.
  - Its lever, a hedged maker order on Gate, is tested by [R497](../experiments/gatemaker_v1/FINDINGS.md) and
    [R498](../experiments/gatefill_fwd/README.md).
- [Venue access from France, 2026-11-10](reviews/venue_access_fr_20261110.md):
  - Binance, Gate, MEXC and KuCoin do not serve French residents with perps;
  - OKX Europe X-Perps and the DEXs do.
  - Since 2026-11-16 the owner keeps the first four in research scope, at their own access risk.
  - The lanes this led to (R441-R482) are listed with their state in STATUS section 1 and the
    [experiment catalog](../experiments/README.md).
- [`VENUE_STRUCTURE.md`](VENUE_STRUCTURE.md): venues and their fees (Lighter's zero-fee API, Paradex,
  Hyperliquid), and the prop trader's three edges.
- [`MEXC_EDGES.md`](archive/MEXC_EDGES.md): what MEXC, the owner's first venue, changes.
- [`PERP_EXECUTION_AND_RISK.md`](archive/PERP_EXECUTION_AND_RISK.md): execution and account risk on perps.
- [`PERP_CARRY_ACCOUNTING.md`](archive/PERP_CARRY_ACCOUNTING.md): carry forecasts, settlements and exact PnL.
- [`OPERATIONAL_API_RISK.md`](archive/OPERATIONAL_API_RISK.md): how an edge can fail before the trade.
- [`PAPER_REFINEMENT.md`](archive/PAPER_REFINEMENT.md): what forward paper trading can and cannot show.
- [`SIZING_EVIDENCE.md`](archive/SIZING_EVIDENCE.md): what the evidence supports for confidence-scaled sizing.
- [`CAPITAL_GATE_REVIEW.md`](archive/CAPITAL_GATE_REVIEW.md): the gap between paper evidence and an owner decision.
- [`PROP_FIRMS.md`](archive/PROP_FIRMS.md): prop firms' rules and economics, and their fit with the lab's books.
- [`INFRA_GAP.md`](archive/INFRA_GAP.md): why fast firms win, and a ledger of edges only their scale would flip.

### 3. Data
- [`DATA_SOURCES.md`](guides/DATA_SOURCES.md) **live**: every data folder, its source and its digests.
  `docs/provenance/` holds the records.
- [`DATA_PROVENANCE_AUDIT.md`](archive/DATA_PROVENANCE_AUDIT.md): the provenance and gap-coverage audit.
- [`BENCHMARK.md`](archive/BENCHMARK.md): the lab against open-source quant projects and free data.
- [`FREE_AI_AGENT.md`](archive/FREE_AI_AGENT.md): running a coding agent from a phone through GitHub Actions.

### 4. Evidence summaries (dated)
- [PnL ranking, 2026-11-11](archive/pnl_ranking_20261111.md): every method ranked by net return and evidence,
  with France access.
- [`EDGE_MAP.md`](EDGE_MAP.md): every method, round and book strategy in one of 34 families, each with who pays, when it wins and loses,
  and which family gains then. Generated by `scripts/edge_map.py`; `python scripts/edge_map.py --ask WORDS` answers at once.
- [`EDGE_SCOREBOARD.md`](archive/EDGE_SCOREBOARD.md): the evidence for each edge (2026-11-04).
- [`MAP.md`](archive/MAP.md): what is known, lane by lane (2026-10-22).
- [`LEADS.md`](archive/LEADS.md): the owner's digest of the best leads (2026-11-02).
- [`OLD_SESSION_EDGES.md`](archive/OLD_SESSION_EDGES.md): the edges of the owner's old session, and their replications.

### 5. Methods, sources and topic notes
- **Sources:**
  - [`SOURCES.md`](archive/SOURCES.md) and [`CLAIMS.md`](archive/CLAIMS.md);
  - [`PRIMARY_EQUATIONS.md`](archive/PRIMARY_EQUATIONS.md): bounded primary reading and exact equations;
  - [`QUANTPEDIA_RESEARCH_REVIEW.md`](QUANTPEDIA_RESEARCH_REVIEW.md);
  - [HFT corpus intake](../research/intake/hft_corpus_20261028.md): 46 indexed sources, exact read scope.
- **Concepts and inference:**
  - [`CONCEPTS.md`](archive/CONCEPTS.md);
  - [`FORECAST_EVALUATION_PLAYBOOK.md`](archive/FORECAST_EVALUATION_PLAYBOOK.md);
  - [`ADAPTIVE_SELECTION_AND_DRIFT.md`](archive/ADAPTIVE_SELECTION_AND_DRIFT.md);
  - [`CONFIDENCE_AND_SIZING_AUDIT.md`](archive/CONFIDENCE_AND_SIZING_AUDIT.md): forecast confidence and sizing are
    different questions.
- **Topic briefs:**
  - [`ALTCOIN_LEADS.md`](archive/ALTCOIN_LEADS.md);
  - [`CRYPTO_CROSS_SECTION_EVIDENCE.md`](archive/CRYPTO_CROSS_SECTION_EVIDENCE.md);
  - [`FOREX_AND_INDICES.md`](archive/FOREX_AND_INDICES.md);
  - [`MARKET_DIRECTION_AND_REGIME.md`](archive/MARKET_DIRECTION_AND_REGIME.md);
  - [`VOLATILITY_AND_TAIL_RISK_FORECASTS.md`](archive/VOLATILITY_AND_TAIL_RISK_FORECASTS.md);
  - [`POSITIONING_AND_ORDERFLOW_VALIDITY.md`](archive/POSITIONING_AND_ORDERFLOW_VALIDITY.md);
  - [`QUARTER_HOUR_AGGRESSOR_FLOW_PROPOSAL.md`](archive/QUARTER_HOUR_AGGRESSOR_FLOW_PROPOSAL.md);
  - [`AUCTION_AND_FLOW.md`](archive/AUCTION_AND_FLOW.md): the owner's 21 terms on auction, order flow and dealer
    exposure;
  - [`QUANTDATA.md`](archive/QUANTDATA.md): QuantData's options-flow metrics mapped to crypto data the lab holds.
- **Research designs:**
  - [discovery workbench](../research/discovery/README.md): fourteen observation and equation lenses;
  - [hybrid review, 2026-10-29](archive/HYBRID_REVIEW_20261029.md): ranked combinations of leading strategies;
  - [the research folder guide](../research/README.md).

### 6. What the owner sent: reels, videos and talks
- [`REELS_TRANSCRIPT.md`](REELS_TRANSCRIPT.md): the owner's Instagram reels, from 2026-10-19 to early November.
- [`VIDEO_DIG.md`](archive/VIDEO_DIG.md): the owner's TikToks, and long practitioner shows.
- [`COMMENT_DIG.md`](archive/COMMENT_DIG.md): comment sections and transcripts.
- [`TRADER_TALKS.md`](archive/TRADER_TALKS.md): talks by traders who made money, and their extraction scope.
- Later reels have dated notes in `research/intake/reels_*.md`. The
  [intake guide](../research/intake/README.md#owner-sent-reels-and-videos) lists every one with its verdict.

### 7. Audits and reviews
- **Dated reviews in `docs/reviews/`, newest first:**
  - [Track A campaign summary: cross-venue funding, basis and carry, 2026-12-21](reviews/track_a_carry_campaign_20261221.md):
    R600-R602 all fail on the sealed window 2026-09-01..11-30 (NULL, NULL, LEVER_NONE), so no forward lane; the EEA
    subset is below the T-bill everywhere; next is a forward paper lane on R600's never-tested L14 K10 book.
  - [Edge campaign 1: what the lab already knows, 2026-12-21](reviews/edge_campaign_1_prior_20261221.md): rounds
    run and methods still open in cross-venue carry, forced flows and delay-tolerant microstructure, before the
    campaign's lanes are registered.
  - [Track D campaign 1 summary, 2026-12-21](reviews/edge_xasset_1_summary_20261221.md): R750 release
    continuation PARTIAL (+3.4 bp/event at 2x), R751 event-day straddle NULL, R752 stablecoin lending FAIL (pays the
    bill gross); one exploratory forward monitor R753 (read 2027-12-20); next: weekday straddles at measured cost.
  - [Track D campaign 1 prior-work map and data access, 2026-12-21](reviews/edge_xasset_1_prior_20261221.md):
    no round has read post-release minute windows or event-day option premia; Deribit history serves options from
    2024-11-21 only.
  - [Is dYdX a fourth floorless venue? 2026-11-24](reviews/dydx_premise_20261124.md): no. Cross markets are
  - [Is dYdX a fourth floorless venue? 2026-11-24](archive/dydx_premise_20261124.md): no. Cross markets are
    floorless but premium-driven, isolated markets have a floor, and the venue trades $42M a day.
  - [Self-review of my research choices, 2026-11-23](reviews/self_review_20261123.md): outcomes by lens for R507-R525,
    failure modes, and the unasked work worth more than the plan.
  - [Frameworks above strategies, 2026-11-23](reviews/framework_20261123.md): the four design-gap books are nearly
    uncorrelated (−0.26 to +0.15); equal weight gives Sharpe 8.5 and a −0.19% drawdown in sample. Breadth on the one
    replicating mechanism is the framework.
  - [Leverage and margin for a Deribit + Hyperliquid stake, 2026-11-23](archive/stake_dhl_20261123.md): worst moves
    measured on 15 liquid coins (24 h basket −24% / +21%) and a proposed leverage cap of 2.5 with daily rebalancing
    (`lab/margin.py`).
  - [Where a breakthrough can come from, 2026-11-21](archive/breakthrough_20261121.md): a step back over every axis.
    Patterns fail and the funding-design gap replicates. The bet is leverage on that high-Sharpe gap (Deribit+Hyperliquid),
    a faster forward read, make-and-hedge on thin books, and hedged incentive capture.
  - [Sizing the carry books for a small stake, 2026-11-20](archive/sizing_20261120.md): risk-constrained Kelly
    against per-venue liquidation (`lab/sizing.py`); cross margin caps R508 near 6.5x, isolated legs near 0.6x.
  - [Data rebuild, 2026-11-17..18](archive/data_rebuild_20261117.md): each `data/` folder rebuilt after the
    container replacement, compared with its provenance record (coverage, missing and new contracts, what is not rebuilt).
  - [Cross-lane scan, 2026-11-17](reviews/lane_scan_20261117.md): 72 lanes and 5,855 cells sorted into robust,
    underpowered, cost-killed and negative, to choose what to refine (`scripts/lane_scan.py`).
  - [Room 2, 2026-11-17 evening](archive/room2_20261117.md): longer samples, freer agents, days instead of
    months; recorded order books for C14's costs (R500) and a CME lane (R501).
  - [Haiku room, 2026-11-17](archive/room_haiku_20261117.md), in French: can history suffice without live paper,
    and how to organise the folders. It revised the plan (section 9).
  - [Plan, 2026-11-17](reviews/plan_20261117.md): one decision (a small real stake in funding carry) and the
    eight forward books that can settle it in 2027-01..05; what agents do until then.
  - [Step back, 2026-11-16](reviews/stepback_20261116.md): how the project should run; the source of the
    charter.
  - [PnL ranking, 2026-11-11](archive/pnl_ranking_20261111.md).
  - [False-null audit, 2026-11-10](archive/false_null_audit_20261110.md): could errors have hidden real edges?
  - [Venue access from France, 2026-11-10](reviews/venue_access_fr_20261110.md).
  - [Hidden-edge audit, 2026-11-04](archive/hidden_edge_audit_20261104.md): six checkers on units, costs, timing,
    data, statistics and the engine.
  - [Execution of the owner's request, 2026-11-04](reviews/project_execution_20261104.md).
  - [Room actions, 2026-11-03](archive/room_actions_20261103.md).
  - [Event recorders, 2026-11-02](reviews/event_recorders_20261102.md).
- **Program level:** [`AUDIT.md`](archive/AUDIT.md), [`CRITIQUE.md`](archive/CRITIQUE.md),
  [`CONFIDENCE_REVIEW.md`](archive/CONFIDENCE_REVIEW.md),
  [`SELECTION_AND_TRIAL_ACCOUNTING_AUDIT.md`](archive/SELECTION_AND_TRIAL_ACCOUNTING_AUDIT.md).
- **Data and code integrity:**
  - [`IMPLEMENTATION_INTEGRITY_REVIEW.md`](archive/IMPLEMENTATION_INTEGRITY_REVIEW.md);
  - [`FEATURE_VINTAGE_INTEGRITY.md`](archive/FEATURE_VINTAGE_INTEGRITY.md);
  - [`TARGET_INTEGRITY_FIX.md`](archive/TARGET_INTEGRITY_FIX.md);
  - [`CONTRACT_LIFECYCLE_INTEGRITY.md`](archive/CONTRACT_LIFECYCLE_INTEGRITY.md).
- **Preserved reports:** the old narrative reports and their supporting notes are in
  [`docs/archive/`](archive/README.md). These are snapshots from 2026-10-20 to 11-06. The [archive's own index](archive/README.md)
  lists every page and every old path.
  - Reports: [project direction from quant evidence](archive/project_direction_from_quant_evidence.md), [repo hygiene plan](archive/repo_hygiene_plan.md), [briefing for owner Claude](archive/briefing_for_owner_claude.md), [edge leads after the registry map](archive/edge_leads_after_registry_map.md), [alternatives to crypto perps](archive/alternatives_to_crypto_perps.md), [crypto strategy evidence, 2026-11-06](archive/crypto-strategy-evidence-2026-11-06.md).
  - Notes behind the first report: [edge results and costs](archive/edge_results_costs.md), [evidence integrity](archive/evidence_integrity.md), [external literature](archive/external_literature.md), [forward and economics](archive/forward_and_economics.md), [registry multiplicity](archive/registry_multiplicity.md).
  - The 2026-10-29 hybrid reviews: [factor](archive/hybrid_factor_review_20261029.md), [funding](archive/hybrid_funding_review_20261029.md), [intraday](archive/hybrid_intraday_review_20261029.md), [overlap](archive/hybrid_overlap_review_20261029.md), [portfolio](archive/hybrid_portfolio_review_20261029.md), [validation](archive/hybrid_validation_review_20261029.md).

- **Reviews not yet sorted (added 2026-12-09, newest name first, titles from each page):**
  - [Choice of the next work, 2026-12-09, with the day's breadth sweep](archive/choice_20261209.md)
  - [Breadth sweep of 2026-12-09: four families, the euro cash line, and why R552 was not opened](archive/breadth_sweep_20261209.md)
  - [The repository's structure, mapped and tidied, 2026-12-09: the tree, the link checker, 40 moves and why 5 did not move](reviews/repo_structure_20261209.md)
  - [What each edge yields per day (2026-12-03, at the owner's request; corrected after the critic)](reviews/yields_20261203.md)
  - [How to become a hundred times better: my own answer, written before reading the room's (2026-11-25)](archive/x100_20261125.md)
  - [Empirical Proof Ledger: All 26 Previously UNTESTED Methods (M001–M046)](archive/untested_26_empirical_proof_20261208.md)
  - [Self-review 5, 2026-11-30 night: thirteen cycles, three NULLs, and a lab that does not read its own pages](reviews/self_review_20261130.md)
  - [Self-review 7, 2026-12-29: two of the four leads near a real stake came from a venue's guide, and first gains shrink to a tenth](reviews/self_review_20261229.md)
  - [Self-review 6, 2026-12-09: fifteen decided rounds, no money pass, and most of the yield was in finding my own artefacts](reviews/self_review_20261209.md)
  - [Self-review 4, 2026-11-26: nine cycles, 102 accepted errors, and which way they leaned](reviews/self_review_20261126.md)
  - [Self-review 3, 2026-11-25: the first ten cycles under rule 11 ("reflect more than I produce")](reviews/self_review_20261125.md)
  - [Self-review 2, 2026-11-24: ten cycles of my own choices as data (L025-L033)](reviews/self_review_20261124.md)
  - [M047 discovery: a simplified perp-spot convergence trade on Binance, 2021-2023 only (2026-12-02)](reviews/room_20261202/m047_discovery/README.md)
  - [Repo audit and master plan, 2026-12-08](reviews/repo_audit_plan_20261208.md)
  - [Do we work like quants, or are we dumb? (2026-12-01)](reviews/reflection_20261201_quants.md)
  - [Reflection 2026-11-30: where the lab's passes live, and what that says about how I pick subjects](reviews/reflection_20261130_where_passes_live.md)
  - [Reflection 2026-11-26: how stake 1 loses its money, and what would warn early enough to exit (register Q20)](reviews/reflection_20261126_tail.md)
  - [Reflection 2026-11-26: the owner's "maps", and @vince.quant as a paper index](reviews/reflection_20261126_maps.md)
  - [Reflection 2026-11-26 (cycle 2): the US close as a forced clock for bitcoin](reviews/reflection_20261126_closeclock.md)
  - [Reflection, 2026-11-25 (cycle 8 of rule 11): is the design-gap family decaying, or does it follow the market?](reviews/reflection_20261125_trend.md)
  - [Reflection, 2026-11-25 (cycle 11): does the Kraken 1.5x rule survive the book's short legs?](reviews/reflection_20261125_shortleg.md)
  - [Reflection, 2026-11-25 (cycle 5 of rule 11): how fast can the closed-market family be decided?](reviews/reflection_20261125_power.md)
  - [Reflection 2026-11-25 (cycle 2 of the day): where is the weekend option rent still young? (register O7)](reviews/reflection_20261125_o7.md)
  - [Reflection 2026-11-25: what I can create with the Greeks (gamma, charm, vanna, vomma) and what decides it](reviews/reflection_20261125_greeks.md)
  - [Reflection, 2026-11-25 (cycle 7 of rule 11): why did the design gap's return fall through 2026?](reviews/reflection_20261125_decay.md)
  - [Reflection, 2026-11-25 (cycle 9 of rule 11): can the design-gap class grow? A census of funding designs](reviews/reflection_20261125_census.md)
  - [Reflection 2026-11-25 (cycle 3 of the day): how good are my own probabilities, and why do my first drafts lean clean?](reviews/reflection_20261125_calibration.md)
  - [Reflection, 2026-11-24 (cycle 2 of rule 11): what "Fundamentals of Perpetual Futures" changes in how I see our edge](reviews/reflection_20261124_hmrw.md)
  - [Reflection, 2026-11-24 (cycle 1 of rule 11): why the design gap exists, who takes it, and what that says](reviews/reflection_20261124_gap.md)
  - [Reflection, 2026-11-24 (cycle 3 of rule 11): our book is on the wrong side of a convergence trade](reviews/reflection_20261124_convergence.md)
  - [Reflection, 2026-11-24 (cycle 4 of rule 11): the closed-market class my map left out](reviews/reflection_20261124_closed.md)
  - [Re-cost of the carry pairs (plan step 4, Q3), 2026-11-30](reviews/recost_20261130.md)
  - [The chain: each next step tied to what it must read first (2026-12-03)](reviews/reading_chain_20261203.md)
  - [Q01 read, weekend of 2026-11-27](reviews/q01_read_20261129.md)
  - [Track B forced flows: data sources fetched and forward routes probed (2026-12-21, 0 trials)](reviews/edge_flows_1_sources_20261221.md)
  - [Track B forced flows, campaign 1 summary: R650-R652 all NULL, holdouts sealed, next campaign ranked (2026-12-21)](reviews/edge_flows_1_summary_20261221.md)
  - [Proprietary Quantitative Edge Discovery Monograph (2026-12-07)](reviews/proprietary_edge_discovery_20261207.md)
  - [Repo audit and master plan, 2026-12-08](archive/repo_audit_plan_20261208.md)
  - [Do we work like quants, or are we dumb? (2026-12-01)](archive/reflection_20261201_quants.md)
  - [Reflection 2026-11-30: where the lab's passes live, and what that says about how I pick subjects](archive/reflection_20261130_where_passes_live.md)
  - [Reflection 2026-11-26: how stake 1 loses its money, and what would warn early enough to exit (register Q20)](archive/reflection_20261126_tail.md)
  - [Reflection 2026-11-26: the owner's "maps", and @vince.quant as a paper index](archive/reflection_20261126_maps.md)
  - [Reflection 2026-11-26 (cycle 2): the US close as a forced clock for bitcoin](archive/reflection_20261126_closeclock.md)
  - [Reflection, 2026-11-25 (cycle 8 of rule 11): is the design-gap family decaying, or does it follow the market?](archive/reflection_20261125_trend.md)
  - [Reflection, 2026-11-25 (cycle 11): does the Kraken 1.5x rule survive the book's short legs?](archive/reflection_20261125_shortleg.md)
  - [Reflection, 2026-11-25 (cycle 5 of rule 11): how fast can the closed-market family be decided?](archive/reflection_20261125_power.md)
  - [Reflection 2026-11-25 (cycle 2 of the day): where is the weekend option rent still young? (register O7)](archive/reflection_20261125_o7.md)
  - [Reflection 2026-11-25: what I can create with the Greeks (gamma, charm, vanna, vomma) and what decides it](archive/reflection_20261125_greeks.md)
  - [Reflection, 2026-11-25 (cycle 7 of rule 11): why did the design gap's return fall through 2026?](archive/reflection_20261125_decay.md)
  - [Reflection, 2026-11-25 (cycle 9 of rule 11): can the design-gap class grow? A census of funding designs](archive/reflection_20261125_census.md)
  - [Reflection 2026-11-25 (cycle 3 of the day): how good are my own probabilities, and why do my first drafts lean clean?](archive/reflection_20261125_calibration.md)
  - [Reflection, 2026-11-24 (cycle 2 of rule 11): what "Fundamentals of Perpetual Futures" changes in how I see our edge](archive/reflection_20261124_hmrw.md)
  - [Reflection, 2026-11-24 (cycle 1 of rule 11): why the design gap exists, who takes it, and what that says](archive/reflection_20261124_gap.md)
  - [Reflection, 2026-11-24 (cycle 3 of rule 11): our book is on the wrong side of a convergence trade](archive/reflection_20261124_convergence.md)
  - [Reflection, 2026-11-24 (cycle 4 of rule 11): the closed-market class my map left out](archive/reflection_20261124_closed.md)
  - [Re-cost of the carry pairs (plan step 4, Q3), 2026-11-30](archive/recost_20261130.md)
  - [The chain: each next step tied to what it must read first (2026-12-03)](archive/reading_chain_20261203.md)
  - [Q01 read, weekend of 2026-11-27](archive/q01_read_20261129.md)
  - [Proprietary Quantitative Edge Discovery Monograph (2026-12-07)](archive/proprietary_edge_discovery_20261207.md)
  - [Open questions that only an experiment can settle (the register; `CLAUDE.md` rule 13)](reviews/open_questions.md)
  - [O3b read: one-day ETH option premium against the next day's move, by weekday (2022-01..2026-10)](reviews/o7_eth_daily_vrp.md)
  - [O3b read: one-day BTC option premium against the next day's move, by weekday (2022-01..2026-10)](reviews/o3b_daily_vrp.md)
  - [N2: a real-fill calibration, the owner's choice (2026-12-01)](reviews/n2_real_fill_protocol.md)
  - [What the lab may have missed (2026-12-01)](archive/miss_audit_20261201.md)
  - [Map of venue design mechanisms (living; revised in place)](reviews/mechanism_map.md)
  - [MA-S1: does stETH trade below the ETH it redeems for by more than the queue's time value? (2026-12-01, 0 trials)](archive/lst_queue_check_20261201.md)
  - [GE1: the LST discount on Binance, counted and re-priced at taker fills (2026-12-08, pilot, 0 registered trials)](archive/lst_discount_count_20261208.md)
  - [Verified Literature & Quant-Book Edge Dossier (2026-12-07)](archive/literature_edges_verified_20261207.md)
  - [Kraken's funding rule, read from its own prints (2026-12-08, descriptive, 0 trials)](archive/kraken_funding_check_20261208.md)
  - [Haircut of the live claims, 2026-11-30 (plan step 5; `scripts/registry_haircut.py`)](archive/haircut_20261130.md)
  - [What the Gemini agent's work is for: its candidate rules, sorted (2026-12-08)](archive/gemini_candidates_triage_20261208.md)
  - [Five-Family Quantitative Research Extensions & Unified Multi-Sleeve Proof (2026-12-08)](archive/five_family_research_extensions_20261208.md)
  - [The feedback number κ: my own quantity for mixing GEX with the net premium (2026-12-02)](archive/feedback_number_20261202.md)
  - [100 Enhancements Across All 10 Lab Axes (2026-12-07)](archive/enhancements_100_all_axes_20261207.md)
  - [Deepened Edges Master Empirical Proof (2026-12-08)](archive/deepened_edges_master_proof_20261208.md)
  - [December blocker check, 2026-11-30 (plan step 1b; read-only, no journal opened)](archive/december_blocker_check_20261130.md)
  - [MA-D1 / M463: zero-trial audit of dividend credits on Hyperliquid HIP-3 (2026-12-01)](archive/d1_dividend_audit_20261201.md)
  - [Best Edge Proved & Live Paper-Trading Deployment (2026-12-07)](archive/best_edge_proved_and_live_paper_20261207.md)
  - [Approach page: an edge whose net per day stays above 1.5 bp live (2026-12-03, owner: "Okay bah go")](reviews/approach_yield_20261203.md)
  - [How I approach a subject: a global reflection, 2026-11-24](reviews/approach_20261124.md)
  - [My own questions, answered by me (owner, 2026-11-24: "Toutes tes questions, réponds-les toi-même")](reviews/answers_20261124.md)
  - [Research process v2: is the lab's way of finding edges wrong, and how to proceed, 2026-12-22](reviews/process_v2_20261222.md)
  - [Funding math: each venue's formula, the design-gap map, why R510 pays, and collateral yield, 2026-12-22](reviews/funding_math_20261222.md)
  - [House vaults reproduced from raw public data (HLP, LLP, JLP, GM, MLP), tails, haircut and a small stake's net, 2026-12-22](reviews/vaults_repro_20261222.md)
  - [Pending power: which open rounds can decide, by when, and which bots to stop, 2026-12-22](reviews/pending_power_20261222.md)
  - [Pooled structural carry: breadth does not help; the design gap is Kraken's long-side funding (2026-12-22)](reviews/carrypool_20261222.md)
  - [Edge campaign: state, findings and the ranked queue (2026-12-22)](reviews/campaign_state_20261222.md)
  - [Do the wave-2 bugs flip past verdicts? No flips; R411, R276, R282 and R185 weaker (2026-12-22)](reviews/bug_impact_20261222.md)
  - [My own questions, answered by me (owner, 2026-11-24: "Toutes tes questions, réponds-les toi-même")](archive/answers_20261124.md)
  - [Frontier scan: never-tested edges ranked by EV per week, with three descriptive probes (2026-12-22)](reviews/frontier_scan_20261222.md)
  - [Collateral yield and leverage caps for an EEA carry book: a desk check of official terms (2026-12-22)](reviews/eea_yield_20261222.md)
  - [How often perp-DEX house vaults and LP pools drain, measured on pool-years (HLP/LLP deposit size, 2026-12-22)](reviews/vault_hazard_20261222.md)
  - [Track C micro results: R700, R701 and R702 (2026-12-22)](reviews/micro_results_20261222.md)
  - [Carry money audit: the engines against a clean room; is R510's 3.97 bp a day real? (2026-12-22)](reviews/carry_audit_20261222.md)
  - [Symbol identity guard (reuse, renames, multipliers) and the dead-leg check of lab.xfund v1 (2026-12-22)](reviews/identity_guard_20261222.md)
  - [Who pays Kraken's perp longs? Positioning against funding, Kraken analytics 2026-01..09 (2026-12-22)](reviews/kraken_who_pays_20261222.md)
  - [Truth math: effective number of trials, in-sample to new-data shrinkage (beta 0.18 for carry), forecast calibration (2026-12-22)](reviews/truth_math_20261222.md)
  - [Static vs dynamic strategy: the owner's idea restated in technical terms, with how market makers earn (2026-12-22, French)](reviews/dynamic_strategy_20261222.md)
  - [Bayesian allocator: brick 4 of the adaptive meta-strategy, CVaR-constrained Kelly over the lab's published reads, decision calendar and e-process stop (2026-12-22, French)](reviews/allocator_20261222.md)
  - [Edge survival: life cycle of cross-venue funding-gap episodes, Kaplan-Meier, Cox, Weibull and competing risks on the 2021-2026 panel (2026-12-22)](reviews/edge_survival_20261222.md)
  - [After a crash: is there a days-to-weeks limits-to-arbitrage premium in perp carry? R861, NULL0 (2026-12-22, French summary)](reviews/post_stress_20261222.md)
  - [Method atlas, economic schools: why edges exist, who pays, when they compress and reopen; 29 sources, 8 checks, M1230-M1240 (2026-12-22, French summary)](reviews/method_atlas_econ_20261222.md)
  - [Funding design changes as natural experiments: event-study DiD (2026-12-22)](reviews/design_causal_20261222.md)
  - [Method atlas, mathematical schools: adaptive methods for a market that changes, 25 sources, ten equations checked, M1200-M1208 (2026-12-22, French summary)](reviews/method_atlas_math_20261222.md)
  - [Do token unlocks pay Kraken's perp longs? Hedging demand against the discount, R862 (2026-12-23, French summary)](reviews/hedge_demand_20261223.md)
  - [Conditional EVT for the carry legs and a time-varying leverage rule: GARCH-GPD VaR/ES backtests, liquidations at 1/1.5/2x, allocator hook (M1203, 2026-12-22, French summary)](reviews/tail_evt_20261222.md)
  - [EUR base: the right hurdle (Livret A, euro money market, CIP-hedged T-bill after the 31.4% flat tax) and currency implementation for the Kraken + Hyperliquid carry (2026-12-23, French summary)](reviews/eur_base_20261223.md)
  - [Capacity of the Kraken-long / Hyperliquid-short carry: measured Kraken taker impact (square-root fit by class), capacity curve 2k-100k EUR, M1240/M1232 (2026-12-23, French summary)](reviews/kraken_capacity_20261223.md)
  - [Dynamic rules against the static carry rule: R630 gate-0 screen of BOCPD, adaptive conformal, discounted Thompson and 60-day selection, NULL0 for all four (2026-12-23, French summary)](reviews/dynscreen_20261223.md)
  - [Margin transfers between the Kraken and Hyperliquid accounts of the carry: Miller-Orr band against daily, weekly and no transfers with real fees and latency, transfer-cost table for the allocator (2026-12-23, French summary)](reviews/rebalance_20261223.md)
  - [Allocator v2: TAILEVT/CAPACITY/EURBASE/EDGESURVIVAL/ANNOUNCE hooks and transfer costs wired in, the 1-day vs one-year tail reconciled, owner allocation in EUR after tax at 2k-50k (2026-12-23, French summary)](reviews/allocator_v2_20261223.md)
  - [State gauges for the Kraken-long / Hyperliquid-short carry: R810, HL below-floor share NULL0, cocarry and volatility management REVERSED, M1234/M1237 monitor specs (2026-12-23, French summary)](reviews/timing_20261223.md)
  - [Method atlas, traders' canon and the crypto anomaly zoo: asymmetric payoffs (trend as a lookback straddle, stops, CPPI, Kelly under skew), replication status of crypto anomalies, quantum evidence; 23 sources, 4 checks, M930-M938 (2026-12-23, French summary)](reviews/method_atlas_traders_20261223.md)
  - [Self-exciting cascades and leverage build-up as a dynamic 2x cap: Hawkes branching ratio of extreme 1m moves, Kraken OI/volume and liquidation share vs EVT, R870 NULL0 (2026-12-23, French summary)](reviews/cascade_20261223.md)
  - [Bubble physics as a crash warning: Sornette's LPPLS confidence indicator on BTC, ETH and six alts (daily and 4h, 2019-2026) vs volatility, run-up and R800 trend, de-risking book and carry cap, R890 NULL0 (2026-12-23, French summary)](reviews/bubble_lppls_20261223.md)
  - [Deep resting bids on Kraken crash days inside the 20% collar, unhedged and Binance-hedged with trade-tape fills: R880 NULL, negative skew, worst day 2025-10-10 (2026-12-23, French summary)](reviews/deepbid_20261223.md)
  - [Convex sizing on the trend book: Turtle pyramiding on R800's BTC/ETH signals (R881 gate-0 PASS0 on 2013-2019, nothing since 2021-05) and the price of trend as a lookback straddle at Deribit DVOL (dear on BTC, not timeable) (2026-12-23, French summary)](reviews/convex_sizing_20261223.md)
  - [Owner checks from public documents: 8 allocator checks and 8 later ones with quotes, confidence and the account screen to confirm, check order, Kraken Pro vs app fees, the UK MTF behind the 10x question, French tax of perps (150 VH bis, 150 ter, BNC) (2026-12-23, French first)](reviews/owner_checks_20261223.md)
  - [Investor attention from Wikipedia pageviews (Liu-Tsyvinski with an unrevised input): 19 coin articles 2015-2026, next-week and 4-8 week returns, long/flat BTC/ETH perp book vs always-long and R800 trend, R863 NULL0 (2026-12-23, French summary)](reviews/attention_20261223.md)
  - [Sizing the real two-direction carry book: CPPI NULL0, G3 collateral pre-positioning NULL0, exact Kelly at the 3x cap (half Kelly 1.5x), the owner's barbell (about 4% of the stake, +9 EUR/yr at 10k) and the level-gap correction of CARRY_KHL (2026-12-23, French summary)](reviews/sizing_20261223.md)
  - [House vaults against market-making theory: HLP/LLP returns on realised variance (LVR) and liquidations, R891 NULL, real-time deposit rule NULL, LLP earns more and risks more on volatile days (2026-12-23, French summary)](reviews/vault_lvr_20261223.md)
  - [Venue failures by class, Mt. Gox to 2026: EU/US-regulated CEXs 0 events in 51.5 venue-years, other top-20 CEXs 4 in 223 (1.8%/yr), DEX classes, why Kraken is C1 and Hyperliquid is assigned C4 (validator-signed bridge, JELLY settlement vote, ADL) (2026-12-23, French summary)](reviews/venue_hazard_20261223.md)
  - [Allocator v3: M1103's netted two-direction CARRY_KHL tail as default (2x liquidations 2.3%/0.7% a year vs 13%/2%), venue inputs by class, the LEP rung, owner table and barbell at 2k-50k (2026-12-23, French summary)](reviews/allocator_v3_20261223.md)
  - [Passive entries on the Hyperliquid legs of the carry: forward lane R882 frozen before any snapshot, recorder workflow, and why it is a monitor (MDE 34 bp at 30 days vs a 4.1 bp martingale ceiling) (2026-12-23, French summary)](reviews/passive_hl_fwd_20261223.md)
  - [Hyperliquid's class for the carry leg from DefiLlama TVL histories and hacks: C3 (DEX > 2 years, > $1B) perp DEXs + bridges 1 failure (Drift 2026-04) in 28.1 venue-years, 5.3%/yr vs C4 5.2%; spot AMMs/lenders 12 partial losses, 0 failures in 72.8; allocator rerun, 10k +218 EUR/yr, 1-in-100 15.7% (2026-12-23, French summary)](reviews/venue_hazard_c3_20261223.md)
  - [Passive entries at Hyperliquid's touch, every hour, on the carry's 39 coins: forward lane R892 frozen with a skew-calibrated bar (t >= 3.55 keeps a false PASS under 5%; MDE80 4.0 bp by day 90) (2026-12-23, French summary)](reviews/passive_hl_touch_fwd_20261223.md)
  - [Lane health: every frozen lane's writer, cadence, last write, next read and last 10 bot runs (scripts/lane_health.py), 0 FAILING, 3 STALE explained, 4 orphaned reads before July 2027, and why workflow_run never fires after the clock-dispatched carry tick (R882 fix) (2026-12-23, French summary)](reviews/lane_health_20261223.md)
  - [Market segmentation and the Kraken-Hyperliquid funding gap: EU-hours contrast R883 gate-0 PASS0 on the gap (+0.65 bp/day, t 2.03) but not EU-specific, Kraken promotions and MiCA dates within placebo range, no decay in the two-direction gap's size (2026-12-23, French summary)](reviews/segment_20261223.md)
  - [Do stakers' hedges pay the Kraken-HL carry? H-STAKE R893 NULL: Kraken's posted staking rate (13 Wayback snapshots) does not lower Kraken-minus-HL funding (slope +0.59, t 0.97, -1 rejected), full pass-through would explain 2.2% of the discount, DOT's rate cut moved nothing (2026-12-23, French summary)](reviews/stake_hedge_20261223.md)
  - [The yield triangle, hedged staking with the best short venue: R884 T1 gate-0 PASS (wstETH/jitoSOL + perp short 2.89 bp/day of capital at 2x, 7.2%/yr after tax vs Livret A 1.70%, 2023-06..2026-09) but 2026 alone 0.48 bp/day (about 1.2%/yr after tax, below the Livret A); staking increment passed through (+0.83, t 7.6); venue switching NULL; weETH on Lighter 1.52 descriptive (2026-12-23, French summary)](reviews/yield_triangle_20261223.md)
  - [The market's machinery, changed: 50 changes 2025-07..2026-12 with payer, friction, owner reach and lab coverage (24 covered), five new instances registered UNTESTED M1241-M1245 (stETH exit-queue discount, Kraken xStocks perp-spot carry, dYdX wind-downs, points-season yield, price of waiting) and a radar spec (2026-12-23)](reviews/market_changelog_20261223.md)
  - [Edge table: who pays x where for 595 methods and 388 rounds (segmentation 33%, financing 28%, design 24% pass vs 11-13% for information and behaviour), the reconstruction of the six paying results, six anomalies by abduction, 24 candidates from the holes and the top 5 (M1209-M1213) (2026-12-23)](reviews/edge_table_20261223.md)
  - [Kraken's discount: index or perp? R894 H-INDEX not supported: against Binance spot the index term carries 3% (CI -14..28%) of the cross-coin variance of Kraken's funding premium, the perp term the rest; composition predicts nothing, thin coins' perps follow their index; T3 not run (2026-12-23, French summary)](reviews/kraken_index_gap_20261223.md)
  - [dYdX governance wind-downs: does the mid converge to the oracle by rule? (R876)](reviews/dydx_winddown_20261223.md)
  - [The price of waiting on redeemable assets: stETH exit queue, LRTs, sUSDe cooldown, R885-R889 all NULL; the Curve quote priced a day of waiting at 0.12 bp (0.44%/yr), the buy-redeem-hedge book at 2x costs 0.04 bp/day after tax vs the Livret A 0.466, coingecko ratios are stamp noise, radar alarm spec, 2026-12-23](reviews/price_of_waiting_20261223.md)
  - [Hedged staking beyond ETH/SOL: R872 FAIL for Kraken-staked alts + Hyperliquid short (-1.58 bp/day of capital at L 1, 2x; HL funding on staked coins sits 2.26 bp/day below unstaked coins, slope -0.69 per bp of yield, R874), R873 gate-0 PASS for HYPE staked + HYPE perp on Hyperliquid (1.77 bp/day, 4.4%/yr after tax vs Livret A 1.70%; 2026 alone 0.80, about 2.0%/yr) (2026-12-23, French summary)](reviews/stake_alts_20261223.md)
  - [Short constraint behind Kraken's discount? R895 H-SHORT NULL: coins whose only EU-regulated short is Kraken's perp carry no larger discount (+2.21 bp/day, t 0.92, wrong sign; -4 rejected), 66 OKX Europe X-Perp listings did not shrink it (DiD -0.78, t -1.40), accounts show more and smaller shorts (t -2.87) (2026-12-23, French summary)](reviews/short_constraint_20261223.md)
  - [Quoting Kraken's thin perps near the world price, hedged on a deep venue: R865 FAIL, minute-level maker loses 25-33 bp per fill at 1x (k 10/20/40 bp, t -14 to -32), thin worse than liquid by 10-12 bp at 2x, -31 to -105 bp per capital-day vs the carry's +5.4; half the k10 fills come when the world runs through the quote](reviews/thin_book_mm_20261223.md)
  - [Edge table, round 2: the day's seven verdicts folded in (protocol 67% -> 50%, time 100% -> 50%, named-payer rows 29 of 100 vs 10 of 81), overrides for misclassified cells, a PARTIAL-as-half sensitivity, abduction on seven new anomalies, 16 candidates with power >= 0.8 and the top 6 registered UNTESTED (M1260-M1265) (2026-12-23)](reviews/edge_table_round2_20261223.md)
  - [The weekly discovery machine: machinery changes, redeemable-asset discounts and dYdX wind-downs (RADAR2; scripts/radar.py machinery, 43 sources and 7 lists diffed weekly, new instances flagged in the edge table; stETH 0.33 bp per day of waiting vs a 2.15 threshold, ezETH/rsETH Balancer V2 pools empty)](reviews/radar_machinery_20261223.md)
  - [EU-regulated perps as the next Kraken carry: R878 gate 0, One Trading's five-year futures 6.1 bp/day under Hyperliquid on all 10 coins (2x book +2.9 bp/day, 233 days), Bitstamp coin gaps both ways (2x +1.3, pooled +0.15), Coinbase EU without public history; T2 Bitstamp forward read from 2027-07-01; R566 saw the gaps close in Oct-Dec (2026-12-23)](reviews/eu_perps_family_20261223.md)
  - [Short-scarcity selector for the Kraken/Hyperliquid carry: R877 gate 0 FAIL0, restricting R275's book to the 25 coins whose only EU-regulated short is Kraken's perp adds +1.09 bp/day (t 0.62) and +0.18 in 2026-07..09; the |D| gap is thinness (+3.17, t 1.54 with volume controls) and the rule already earns 59% of its net there; forward read 2027-06-30 (2026-12-23, French summary)](reviews/short_scarcity_selector_20261223.md)
  - [Home-venue token funding premium: R866 NULL (HYPE/HL, LIT/Lighter, DYDX/dYdX, BNB/Binance pooled +1.20 bp/day vs reference venues, t 1.53; HYPE's premium is Hyperliquid-wide, LIT's is its launch, BNB runs the other way); owner book short home perp + spot 0.63 bp/day = 1.58%/yr after tax vs Livret A 1.70% (2026-12-23, French summary)](reviews/home_token_20261223.md)
  - [Fee-yield staking hedged on Hyperliquid: R867 T1 NULL with a negative estimate (DYDX + GMX book -3.80 bp/day of capital at L 1, 2x; GMX's 2025-08-09 squeeze liquidates the short; 2026 +0.14 to +0.78 vs Livret A 0.679), T2 NULL (fee slope -1.15 vs issuance -0.93 per bp/day); HYPE's staking is emission-funded per HL docs; dYdX sends 75% of fees to buybacks (R867)](reviews/fee_staking_20261223.md)
  - [Hedge-venue map out of time: R868, HL's staked-coin funding discount is a large-cap composition effect seen on every CEX (raw -0.95 bp/day on HL vs -2.42 Binance; venue-relative HL +0.81, t +3.65), and the fixed long-HL / short-CEX book on staked coins loses (-1.48 bp/day vs R275 at 2x, t -4.23; HARM0) (2026-12-23, French summary)](reviews/hedge_venue_map_20261223.md)
  - [Kraken funding history 2024-2025 rebuilt from charts v1 candles: R920, CARRY_KHL's liquid half paid out of time (+0.62 bp/day at 2x, NW t 4.18) but below cash, no EEA-launch effect (|D| 4.10 -> 3.80, placebo p 0.42), no decay (half-life 43 months), Kraken formula n 24 -> 8 on 2026-06-02 (2026-12-23, French summary)](reviews/kraken_history_20261223.md)
  - [Points seasons on perp DEXs, R921 NULL: on a point-in-time frame of 24 tokenless perp venues, the 11 that reached a token paid a hedged farm 0.80x its cost (geometric mean; Hyperliquid 19x, Paradex 0.03x), 0.17x once the 6 that never launched count; the equal-cost book's 2.1x rests on Hyperliquid (1.03x without it)](reviews/points_base_rate_20261223.md)
  - [Thin-coin Kraken funding history: R925 NULL, no proxy from Kraken's free 1h trade, mark and index candles tracks thin-coin funding (validation daily corr -0.075 against a 0.90 gate; terciles -0.17 / 0.70 / 0.67), so the thin coins that pay CARRY_KHL in 2026 cannot be tested in 2024-2025 with free data (2026-12-23, French summary)](reviews/thin_coin_history_20261223.md)
  - [Step or decay for the Kraken/Hyperliquid carry: R923 T1 NOT_STEP, Kraken's 2026-06-02 funding formula change (n 24 -> 8) cut the premium dispersion by 3.81 bp (placebo p 0.035) and raised the rate's slope on the premium 2.67-fold, but the persistent funding gap the carry earns did not step (+0.71 bp/day, placebo rank 148/148; flat to June, then declining); R275's book 6.79 -> 4.31 bp/day at 2x, the fall began in April; keep the 5-6-month half-life; forward read 2027-06-30 at 3.225 bp/day (2026-12-23, French summary)](reviews/carry_step_or_decay_20261223.md)
  - [Carry with both legs on EU-regulated venues, R924 gate 0: Kraken against One Trading 2x +3.03 bp/day (59% of CARRY_KHL's whole book, falling to 1.5 in September), Kraken against Bitstamp +1.59 (27%); moving the Hyperliquid leg to a regulated venue cuts the 1-in-100 loss at the same size from 15.6% to 4.4-5.5%; T3 forward read 2027-06-30 (2026-12-23, French summary)](reviews/eu_eu_carry_20261223.md)
  - [Free per-trader data for reverse-engineering top crypto traders before 2026-10-01 (REVERSE track, REV-MAP): GMX v2 chosen as primary (complete on-chain history since 2023-07-13, 5.56 M position changes, about 12,500 accounts a quarter, server-side PnL for any past window), Hyperliquid's 26 pre-cut Wayback leaderboard captures as secondary (fills capped at the 10,000 most recent), Drift's archive gone after its April 2026 exploit, copy-trading pages survivors only](reviews/rev_map_20261223.md)
  - [Top crypto traders reverse-engineered from their public trades (REVERSE track, R930 NULL): GMX v2's top 100 by formation weekly t do not earn the next year (mean Sharpe -0.08, z -0.96) though matched look-alikes lose more (-0.34; dollar leaderboard top 100 -0.32), 74 of 96 hold one direction, no market making, no short-horizon prediction; no clone beats the Livret A reliably at retail costs (breakout +46.8%/yr t 1.18, carry +24.5% t 0.50, trend +9.8% t 0.23, 1-hour mirror -2.4%); small start to top 1% 9 of 126,675 (2026-12-23, French summary)](reviews/rev_top_traders_20261223.md)
  - [Thin-coin Kraken funding rebuilt from public order events: R927 NULL, the public order stream's book does not reproduce Kraken's thin-coin funding (validation corr -0.04 against a 0.90 gate, sign of D 0.80; a 12-hour warm-up gives the same 6-7-order books, and Kraken's mark sits on the other side of the index where the book misses), so the small-coin gaps that pay CARRY_KHL still have no 2024-2025 measurement; impactMidSize and n 24 / cap 0.25% confirmed in instruments captures to 2026-05-08](reviews/thin_book_rebuild_20261223.md)
  - [Allocator v4: CARRY_KHL's level as a BMA of no decay and a 5.6-month half-life (weights 0.74/0.26 after R510), the netted tail refitted on its 122 priced days (175 zero-filled days removed), a 28-day transfer-freeze stress (+1 EUR at 1-in-100, liquidation of the other leg 0.6-0.9%), EU-EU information rows; 10k paper over the ladder +218 -> +114 EUR/yr (2026-12-23, French summary)](reviews/allocator_v4_20261223.md)
  - [Kraken's long/short head count and the carry's side, R926: positioning predicts next week's Kraken-minus-HL funding a little (-0.98 bp/day per sd, t -2.05; z form t -6.1), but a side rule that skips disagreeing entries earns 0.31 bp/day less than R275 at 2x; forward read 2027-06-30](reviews/positioning_side_20261223.md)
  - [Sizing the Kraken/Hyperliquid carry again with a price on every day, R928: R871's exact Kelly step still stops at the 3x cap on 297 priced days (half-Kelly 1.5x stays; 1.1x on the June-September days alone), the accounts' p99 daily excursion is 3.49% / 4.14% (R871 2.97 / 3.45), no near-liquidation day at 1-3x, 1.2 band transfers a year at 2x, and the netted tail for allocator v4 is about 40 times lighter on 297 days than on its 122 summer days](reviews/sizing_v2_20261223.md)
  - [Hyperliquid top traders from 26 archived leaderboard captures, the GMX cross-check (REVERSE-2 track, R931 NULL): the top 100 by formation Sharpe stay positive but unproven the next year (mean +0.71, z 1.44, 95% interval -0.26 to +1.68, against GMX's -0.08 with -0.25 to +0.08) and beat matched look-alikes (+0.80, z 3.18) who were flat, not losing as on GMX; the dollar leaderboard did not pick later losers (+0.38, z 0.86; GMX -0.32); an extra 4.5 bp fee erases the margin of 10 unidentified accounts with 99% of the volume, not of the other 90 (+21.4M -> +20.2M USD); copy not tested; small start to top 1% 3 of 12,445 (2026-12-23, French summary)](reviews/rev_hl_traders_20261223.md)
  - [How GMX traders climbed to the top, how long a climb lasts, and a weekly switch to the decoded strategy that is currently working (REVERSE-3 track, R932 NULL, R933 forward read on or after 2027-06-30T01:00Z): on fresh 2023-24 weeks the weekly top 100 do not beat matched look-alikes (h=1 -0.04 sd, t -0.64), in 2024-25 the edge fades in about a week, in 2025-26 the larger top accounts beat look-alikes in dollars for months (+93,223 USD over 26 weeks, t 3.99, half-life 12.5 weeks); climbers add to open positions and trade more with no more leverage (5.9x against 6.8x), and 49% of climbs hit a liquidation or a >50% drawdown within 13 weeks; public market state explains about 2% of their entries, and the 2024-25 pre-jump bets come from 5 climbs (information or luck, undecidable); the learned climber rule loses after costs (-1.8%/yr); TID13, which follows the climbing cohort's style mix (mostly long or short BTC/ETH), is the best of 6 switching rules on seen weeks (+50.8%/yr at 2x costs, +34.8% after tax against the Livret A's 1.70%, but t 0.55 against cash in 2025-26) (2026-12-24, French summary)](reviews/rev_climb_dynamic_20261223.md)
  - [GMX v1 on Arbitrum 2021-08..2023-07, the out-of-time inputs for R933's TID (DYN2V1, data only): 1,808,727 position changes of 109,008 accounts from the public RPC, all blocks before 2023-08-01; weekly account panel in R933's format on a 100-week grid ending where R933's starts, top-1% membership and the TID cohort return series, no strategy statistic; realisedPnl reconstruction 99.7%, 20/20 receipts; weeks assigned by exact boundary blocks (5,799 changes, 0.32%, moved week), within-week timestamps interpolated (2026-12-24, French summary)](reviews/gmxv1_data_20261224.md)
  - [Back to basics, 2026-12-24: the five durable sources of a return, the small patient investor's advantage (capacity, patience, EU access), how long an edge lives (cause, decay base rate, live alarm), six assumptions questioned, and the card every new idea fills before a test](reviews/back_to_basics_20261224.md)
  - [DYN2, a dynamic strategy against a well-executed fixed trend, and the climber detector out of time (R941; T1-T3 NULL, forward read on or after 2027-06-30T01:00Z): on unused 2021-2023 data TID13 fed by GMX v1 traders loses (-50.9%/yr at 2x in R933's accounting, -16.6%/yr executed) and trails strategy momentum (-34.5%/yr, t -0.95); netting, a 20% volatility target and a no-trade band raise the Sharpe by 0.1-0.2 (not significant) and cut drawdowns about 3x; DMA and TID13 trail the fixed trend ensemble; the frozen forward pick is the plain 30-day trend (+12.5%/yr at 2x, t 0.69 against cash) (2026-12-24, French summary)](reviews/dyn2_20261224.md)
  - [Redeemable tokens data, 2026-12-24: daily executable quotes (1/10/100 ETH buy, 10 ETH sell) and protocol redemption values for 12 LSTs/LRTs on Ethereum L1, 2022-05-01..2026-09-30, second RPC 0 mismatches; no discount statistic](reviews/redeem_data_20261224.md)
  - [Redeemable tokens, extension venues, 2026-12-25: Fluid DEX and Uniswap v4 quotes on REDEEMDATA's daily blocks (3,598 token-days, 14,717 ok quotes, second RPC 0 mismatches), Balancer V3 has no quotable WETH pool, the Fluid rsETH pool reverted on 37 of 38 days of the 2026-04-19..05-25 exploit window, weETH out-of-gas days retried; redemption paths verified on the contracts' daily state (65 rows, 49 on-chain, 11 unverified; rsETH withdrawals shut 2026-04-18T18:21Z..05-14T17:18Z, EigenLayer escrow 7 to 14 days on 2025-04-17); no discount statistic (French summary)](reviews/redeem_ext_20261225.md)
  - [The patient buyer of redeemable staking tokens (R942; T1 NULL at gate 0, forward read on or after 2027-06-30T01:00Z): buying LSTs/LRTs under their redemption value at 10 ETH and redeeming adds +26 bp per trade over cash (107 trades, 10 episodes) but only 0.44%/yr after tax on a 10-ticket stake, under the 0.5% bar; 70% comes from the 2024-03..07 LRT season; depth costs 7 bp from 1 to 100 ETH, gas kills tickets under 10 ETH; about 7, 18 and 700 EUR/yr after tax at 2k, 10k and 50k EUR (2026-12-25, French summary)](reviews/redeem_20261224.md)
  - [How long the Kraken + Hyperliquid carry lives (R943; gate 0 H1 PASS, H2-H3 NULL, forward read on or after 2027-06-30T01:00Z): a birth-death model of CARRY_KHL's paying coins; Kraken listed 1 eligible coin in 9.5 months, 62.5% of 2026 income came from coins listed 12-24 months earlier, |D| falls with age (-10.6 bp/day per log-week, t -4.64), but the June-September fall (6.1 -> 2.0 bp/day at 2x) is calendar-wide, not ageing; only Kraken open interest warns of a coin's gap dying; at 2026's half-life the projected income crosses cash in May 2027, when the frozen kill rule would fire (2026-12-25, French summary)](reviews/carrylife_20261225.md)
  - [Stakes that follow confidence (R945, a forward monitor): what the lab tried to size by conviction, what paid (volatility targets, agreement of signals, wider week-end gaps) and what lost (recent profit, switching to the winner), the owner's words in technical terms, and ten research axes](reviews/conviction_20261226.md)
- [Audit des règles de base (26/12)](reviews/rules_audit_20261226.md): which of the lab's rules are measured, which are habits, and R946's contest of judging rules.

### 8. History: dated plans and handoffs
Superseded by STATUS and the registry. They are kept as dated evidence: frozen lanes and source records cite most of
them.
- [`METHODS_QUEUE.md`](archive/METHODS_QUEUE.md): a snapshot of the queue (2026-10-23). The live queue is
  `registry/methods.csv`.
- [`NEXT_SEARCH_SPACE.md`](archive/NEXT_SEARCH_SPACE.md), [`RESEARCH_FRONTIER.md`](archive/RESEARCH_FRONTIER.md),
  [`RESEARCH_COVERAGE_LEDGER.md`](archive/RESEARCH_COVERAGE_LEDGER.md) and
  [`RESEARCH_HANDOFF.md`](archive/RESEARCH_HANDOFF.md): plans and coverage as of 2026-10-23.
- [`STEPBACK_ROOM_20261116.md`](archive/STEPBACK_ROOM_20261116.md): the seven reports behind the step back of 2026-11-16.
- [`IMPROVEMENTS_20261105.md`](archive/IMPROVEMENTS_20261105.md): 100 improvements, ten picked (M477-M481).
- [`docs/archive/PROSPECTIVE_LEADS_DRAFT_20261029.md`](archive/PROSPECTIVE_LEADS_DRAFT_20261029.md): the M090 and M322
  implementation review (not a PREREG).

### 9. Engineering pointers
- **Paper vetoes** (not strategy approval, not real orders):
  - [`PaperSolvencyGuard`](../lab/paper_solvency.py) and its read-only
    [snapshot check](../scripts/check_paper_solvency.py);
  - [`PaperSession`](../lab/paper_session.py) with an [`EntryLossPolicy`](../lab/paper_entry_risk.py)
    ([scope and formulas](archive/PAPER_REFINEMENT.md#7-loss-at-the-proposed-size-engineering-2026-11-05),
    [invented demo](../scripts/demo_paper_entry_risk.py)).
- **Capital and carry mechanics:**
  - [R309](../experiments/capital_mix_v1/FINDINGS.md): carry and spot at capital level, at three cost tiers;
  - [R407](../experiments/locked_carry_mechanics_v1/FINDINGS.md) and [`locked_carry`](../lab/locked_carry.py): inverse
    carry order sizing after fees.
- **Funding notional:** the [audit](../lab/funding_notional.py) and its [invented sign-flip demo](../scripts/audit_funding_notional.py).
  They narrow [R388](../experiments/forcedswitch_v1/FINDINGS.md#engineering-clarification-funding-notional-2026-11-03-no-market-rerun)
  and [R333](../experiments/level_probability_v2/FINDINGS.md#reporting-clarification-2026-11-03-no-new-market-statistic)
  to their actual scope; the frozen verdicts stand.
- **Raw events:** [R400 path response](../experiments/path_response_v1/FINDINGS.md) and its
  [timestamp-only diagnosis](../scripts/audit_path_timing.py).

Generated folder catalogs come from `scripts/catalog.py`. Edit their registry or docstring sources, not the
generated text.
