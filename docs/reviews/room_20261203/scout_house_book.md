# Scout: perp-DEX "house" vaults (excluding HLP and LLP), 2026-12-03

Scout report, Haiku room. Nothing is measured here. Numbers are quoted from a page (with its date) or marked "not found".
Lab context: `experiments/dexvault_v1/FINDINGS.md` already measured HLP and LLP (R446, gate 0). `seen_rounds.py --pages "vault"` lists rounds on docs/reviews/room_20261125, room_20261203/scout_option_flows, room_20261126b/scout_liquidation, among others. `--pages "dYdX"` lists `docs/reviews/dydx_premise_20261124.md` and `docs/reviews/venue_access_fr_20261110.md`. I did not open either page for this report. It is a lead list, and those pages should be read before any of these candidates enters a register.

## Data sources checked

- **DefiLlama pools** (`https://yields.llama.fi/pools`, downloaded 2026-12-03, 15,863 pools, scratch only). Filtered by project name (dydx, paradex, aster, extended, edgex, drift, bluefin, vertex, orderly, apex, gmx, avon, alpend, jupiter-lend). **No pool for dYdX MegaVault, Paradex, Aster ALP, Extended, edgeX, Orderly, Vertex, Apex or Bluefin vaults** exists under those project names. The only perp-DEX-related pools are below.
- `drift-staked-sol` (DefiLlama pool `296651fc-25f6-4434-b8ec-17c2af9808da`): `/chart` returns 625 rows, 2025-03-19 to 2026-12-03. It is **Solana liquid staking (DSOL)**, not a perp-DEX house vault. Computed mean of daily `apyBase`: 2025 7.80% (288 rows), 2026 5.81% (337 rows). Off-topic, recorded only.
- `avon-megavault` project exists in the pools file, but no pool above $100k TVL. Not a dYdX product (no link established). Not checked further.
- `gmx-evm` and `gmx-solana` pools exist (GMX GLP-type pools, not an order-book house vault). Off-topic here.
- Excluded by rule: Hyperliquid and Lighter data (HLP and LLP), and their DefiLlama pools.

## Table (one row per vault)

Legend: P = primary (protocol's own page, fetched 2026-12-03). S = secondary (search snippet or third-party site). NF = not found.

| Name | Protocol and chain | Mechanism | Depositor holds | Lockup / cooldown / caps / token | France access | TVL now | History source | 2025 and 2026 avg yield | Known loss events | Lab holds data |
|---|---|---|---|---|---|---|---|---|---|---|
| **dYdX MegaVault** | dYdX Chain (dYdX v4) | Market-making (AMM across pairs) with fee share; no liquidation role stated (P) | USDC (P: "Users can deposit USDC at any time with no minimums.") | No lockup now (P: "No lockup or cooldown is currently in effect."); future "lockup periods for specific strategies" flagged (P). No caps stated (P: "doesn't mention deposit or capacity caps"). | Not found. dYdX help says frontends not available in restricted jurisdictions "including but not limited to the United States, Canada, and the United Kingdom" (S: help.dydx.trade/en/articles/166970). France not listed in the excerpt read. The dYdX Foundation disclaimer says it "does not operate or has control over the MegaVault" (S). | NF (no DefiLlama pool; API endpoint NF) | NF (no endpoint found; the 2024 deep dive and FAQ describe share price as net equity / deposit, no API) | NF | NF | No |
| **Aster ALP** | Aster (BNB Chain) | Market-making on Aster Simple Mode; yield = trading PnL, fees, funding, liquidations (P, quote from search snippet of docs.asterdex.com/earn/overview/aster-alp; page fetch returned 403) | ALP token (basket LP; underlying asset not verified) | Burn lock: ALP cannot be burned in first 48 hours (P snippet). Burnable cap: min[(pool value − user positions)×50%]/ALP price (P snippet). | Restricted-country list for the prediction-market product includes France (P: docs.asterdex.com/trading/prediction/service-region). This is NOT the ALP or Earn terms. ALP-specific restriction NF. A Paris law firm note says asterdex.com was placed on the AMF blacklist on 2026-02-27 (S: kohenavocats.fr/?p=2166136, unverified against AMF list). | NF (on-chain composition page exists per docs, no number read) | NF (no DefiLlama pool; no endpoint in primary docs) | NF | NF | No |
| **Extended Vault** (XVS) | Extended (chain NF in fetched text) | Liquidation handling (fee earned); lending (primary lender in native money market, Base Yield). Market making DISCONTINUED (P). | USDC deposit, receives Extended Vault Shares (XVS) (P) | 24-hour lockup per deposit (P: "A 24-hour lockup period applies to each deposit."). Min deposit $5 (P). Min withdrawal none (P). Global daily depletion cap 5% for liquidation (P: "cannot be depleted by more than 5% in a single day for liquidation purposes"). Deposit caps by League tier: $5k / $50k / $250k / $1M / $2M (P). Above cap earns Base Yield only (P). | P: "Eligibility and jurisdictional restrictions apply." Page points to Terms and Restricted Countries; the list was not in the fetched page. France NF. | S: about $161M (French article coinacademy.fr/extended-fondamental, undated). P: NF. | NF (no DefiLlama pool; no API on page; P: "does not provide an APR figure, historical yield data, or an API endpoint") | NF | NF | No |
| **edgeX USDC vault** ("Native USDC Rewards", eLP) | edgeX (own chain / StarkEx-type; chain not verified) | Changing from fixed rewards to market making. P (2026-11-19): "the vault will engage in market making, with depositors sharing its profits and bearing the corresponding losses." | USDC | Cap 50M USDC (P: "about 27% of the 50 million USDC cap"). Current reward split P: "4% USDC + 3% EDGE for the pool." 3% EDGE component being discontinued. Depositors must confirm new rules by 12:00 UTC+8 on 2026-11-27 or balances return to perp accounts (P). No lockup stated (P). | NF in fetched text (P news page only). | P: $13,479,436.63 locked on 2026-11-19 (edgeX news). S: about $240M (cited in a search snippet, conflicts; unverified). | NF (no DefiLlama pool; no API read) | NF | NF | Not in primary text. One S conflict: Phemex (undated) says edgeX scrapped the overhaul and keeps a fixed 7% APR. The P article supersedes it on the date it records. | No |
| **Drift Insurance Fund (IF) staking** | Drift (Solana) | Insurance fund: stakers are first-loss capital, take fee share, absorb bankruptcies (quote below from Velocity docs; see the caveat) | Staked token (USDC IF per governance post, S) | Cooldown 13 days default per market, plus utilization ≤90% (P quote from docs.velocity.exchange, which belongs to Velocity Protocol, NOT Drift; see caveat). Drift docs themselves redirected (307) to this Velocity domain; other sources say 14 days (S). | NF | NF (S: "about $20M notional" for the IF in a Drift recovery-page search snippet; the fetched Drift page does NOT mention the IF) | NF | NF | NF | Loss event: 2026-04-01 Drift exploit, P: "$295M in user funds", DPRK-affiliated actor per Mandiant. P (recovery page) does NOT state whether the IF was affected. Earlier S claims that the IF "remains intact" are unverified. | No |
| **Drift staked SOL (DSOL)** | Drift (Solana) | Liquid staking, NOT a house vault | SOL-based | n/a | NF | 171,373,670 USD (DefiLlama) | DefiLlama `296651fc-25f6-4434-b8ec-17c2af9808da`, 2025-03-19 to 2026-12-03, 625 rows | 2025 mean daily apyBase 7.80%; 2026 5.81% (computed from /chart; not compounded) | NF | Yes (chart only) |

## Caveats on the table

- **Drift IF page is not Drift's.** Fetching `docs.drift.trade/insurance-fund/insurance-fund-staking` returned a 307 redirect to `docs.velocity.exchange`, and the tool identified that domain as Velocity Protocol. The IF rules quoted above are therefore Velocity's, not Drift's. Drift's own IF page and its current cooldown are NF.
- **Aster docs:** the ALP fees page and ALP overview page both returned 403 for WebFetch. The ALP lines are from search snippets (P per URL, not fetched text).
- **Paradex:** `docs.paradex.trade/vaults/faqs` returned 404. `docs.paradex.trade/docs/vaults/faq` loaded but its text describes "VTF" (vault token framework), with a $100 owner deposit and a profit share to owner. It does not describe Gigavault. Gigavault TVL, rates and history: NF. A third-party blog (Jan 2025, S) claims "~50% APR" for Gigavault; this is not verified and is not used here.
- **Dates:** the edgeX primary page is dated 2026-11-19 and the Extended page is undated. Its DefiLlama pools: none.

## Best three USDC-only house-vault candidates (for a basket)

Note: no candidate has a primary history endpoint or a DefiLlama pool. None of them can give an annual yield from data I could fetch. Nothing below is a yield estimate.

1. **Extended Vault (XVS).** Reason: USDC in, a stated role as the exchange's liquidation handler with a loss cap (5% per day depletion), a 24-hour per-deposit lockup, and a fully primary description of mechanism. Market making was discontinued, so its risk is liquidation losses, not quoted spreads.
2. **dYdX MegaVault.** Reason: USDC only, instant on-demand withdrawals with no lockup now (P), no minimums, and a fee share in addition to market making. Gaps: no history source, and France unresolved.
3. **edgeX USDC vault.** Reason: the largest primary TVL figure ($13.48M, 2026-11-19) and a USDC-only deposit. It is in transition to P&L sharing with a deposit-confirmation deadline (2026-11-27 12:00 UTC+8). Treat as unstable until the new terms are read in full. Aster ALP is excluded from the basket for now: its asset basis and France status are not verified.

## Two biggest risks

1. **Tail and counterparty loss on house books.** Drift's 2026-04-01 exploit (P: $295M user loss, DPRK-affiliated per Mandiant) shows a perp venue can lose its whole vault-level book in one event, and the IF status there is unresolved. edgeX itself is moving from a fixed reward to P&L sharing, so the depositor's return becomes the house's trading PnL. Expect a regime change, not a stable yield.
2. **No verifiable history for any candidate.** There is no DefiLlama pool and no primary endpoint for dYdX, Extended, edgeX, Paradex or Aster. Any yield comparison with HLP or LLP would rest on snapshots or secondary figures. This blocks the one-page yield table the owner asks for, until a source is found (for example, on-chain share price reads of the vault contracts, which I did not check).

## Open items for the lab (not done here)

- Read dYdX MegaVault terms of use in full for France (current text not found in search).
- Read edgeX's new vault terms (deadline 2026-11-27) and check whether the 2026-11-19 page or the undated Phemex claim is current.
- Locate Drift's own IF documentation and its current cooldown.
- Find Extended's Restricted Countries list and check France.
- For on-chain share-price history, check whether the vault contracts are readable (dYdX, Aster ALP, Extended). Not checked.

Sources (primary unless marked):
- dYdX MegaVault docs: https://docs.dydx.xyz/concepts/trading/megavault (P, fetched)
- dYdX help, geo restrictions: https://help.dydx.trade/en/articles/166970-geo-restrictions-site-access (S, snippet)
- dYdX Foundation legal disclaimer: https://docs.dydx.community/dydx/legal-disclaimer (S, snippet)
- Aster ALP overview (403): https://docs.asterdex.com/earn/overview/aster-alp (P, snippet only)
- Aster ALP fees (403): https://docs.asterdex.com/earn/overview/aster-alp/alp-fees (P, snippet only)
- Aster service region: https://docs.asterdex.com/trading/prediction/service-region (P, snippet only)
- Kohen Avocats (AMF note): https://kohenavocats.fr/?p=2166136 (S)
- Extended vault docs: https://docs.extended.exchange/extended-resources/vault (P, fetched)
- Extended FR article: https://coinacademy.fr/extended-fondamental/ (S)
- edgeX news, 2026-11-19: https://pro.edgex.exchange/en-US/news/article/edgex-discontinues-3-edge-rewards-usdc-vault (P, fetched)
- edgeX Phemex (conflict): https://phemex.com/es/news/article/edgex-scraps-vault-overhaul-keeps-fixed-7-apr-for-depositors-104692 (S)
- Drift IF, redirected to Velocity docs: https://docs.velocity.exchange/insurance-fund/insurance-fund-staking (P for Velocity, NOT Drift)
- Drift recovery plan: https://www.drift.trade/updates/recovery-plan-for-affected-users (P, fetched; no IF mention)
- Paradex VTF FAQ: https://docs.paradex.trade/docs/vaults/faq (P, fetched; describes VTF)
- DefiLlama pools: https://yields.llama.fi/pools ; DSOL chart: https://yields.llama.fi/chart/296651fc-25f6-4434-b8ec-17c2af9808da (P, fetched)
