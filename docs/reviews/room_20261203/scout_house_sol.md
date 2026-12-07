# Scout: house pools on Solana and hedged staking (room 2026-12-03)

Scope: counterparty ("house") pools on non-EVM chains that a French depositor might reach, and Solana LSTs as
collateral for a SOL short. Hyperliquid and Lighter data not fetched (per brief). Drift insurance fund is for the
order-book scout.

Source tags: **primary** = protocol page fetched by me; **secondary** = search snippet, news or data aggregator;
**not verified** = could not be read. DefiLlama numbers are from `https://yields.llama.fi/pools` and
`https://yields.llama.fi/chart/<id>` fetched 2026-12-03 (scratch only, nothing saved to the repo).

## 1. Lab state first (seen_rounds, pages read)

- `scripts/seen_rounds.py --pages "JLP"`: R449 (`experiments/jlphedge_v1/FINDINGS.md`), `docs/reviews/approach_yield_20261203.md`,
  `docs/reviews/room_20261203/yield_lanes_b.md`, `docs/reviews/pnl_ranking_20261111.md`.
- `--pages "staking"`: `docs/reviews/room_20261201/scout_lst_queue.md`, `docs/reviews/lst_queue_check_20261201.md`,
  `docs/reviews/venue_access_fr_20261110.md`, `docs/reviews/room_20261125/matrix_margin_liquidation.md`.

**What is new about JLP (R449 only said):** the lab already holds the JLP book. Hedged JLP (1x, 1,014 days,
2024-02-01..2026-11-10): +43.9%/yr in 2024, +16.2% in 2025, +5.6% in 2026 (`experiments/jlphedge_v1/FINDINGS.md:7`).
The lab's DefiLlama JLP price series is the coins API from 2023-11-30 (PREREG), not the yields chart. The
yields-chart points for JLP start only on 2026-02-27 (see row below). So the lab's JLP history is the coins series,
and the yields API adds nothing for JLP's APY (apyBase is 0 at every point). What is new from this scout: the
JLP pool's TVL history (below), and that Solana JLP appears on DefiLlama under two protocols (Jupiter and Kamino).

## 2. House pools, one row each

| Name | Protocol | Mechanism | Depositor holds | Lockup, caps | Access from France | TVL now | DefiLlama id, /chart range | 2025 / 2026 avg apyBase | Known loss events | Lab data held |
|---|---|---|---|---|---|---|---|---|---|---|
| JLP | Jupiter Perpetuals | Pool is counterparty to perp traders; pool holds SOL, ETH, BTC, USDC, stables | Basket of volatile tokens (needs a hedge) | No lockup stated in what I could read; primary JLP page not reached (404 on the JLP-page URLs tried) | **not verified**. jup.ag terms URLs returned 404 and the homepage showed no restriction text. No quote | $92.4M (chart, 2026-12-03) | `cf41a15b-eb6a-46de-bc2b-cf4d0a58569c`, 263 rows, 2026-02-27..2026-12-03. Kamino JLP market `78c0fa88-9629-4570-bb48-46bbc82af472`: 186 rows, 2026-06-01..2026-12-03, TVL $32.4M | **not computable**: apyBase and apy are 0 on every point, DefiLlama does not compute JLP APY. Hedged JLP from R449: 2025 +16.2, 2026 +5.6 (lab, price-based) | Worst span −3.59% on 2024-04-13 (R449, `FINDINGS.md:24`). The 2025-10-10 crash, no drain (R449 Limits) | **yes**: R449 pool and price files (`experiments/jlphedge_v1/`, outside git) |
| FLP (Flash Trade) | Flash Trade | Pool-to-peer: LPs take the other side of traders, prices from Pyth. V2 uses one shared pool | Basket (SOL, ETH, BTC, JitoSOL, USDC; FLP.1 per secondary) | Not verified | **not verified**. Official docs not reached (flash.trade fetch returned no FLP text) | not found in DefiLlama pool list (no Flash project). Not measured | none | none | One secondary page says wound down August 2026 (**secondary, unconfirmed**) | no |
| ALP (Adrena) | Adrena | "Peer-to-pool" model: the pool is the trader's counterparty. Primary doc: "traders' counterparty is... themselves and the LP pool" (adrena.gitbook.io, primary) | Basket (pool of assets) | Doc says only "This model is also limited by the size of Liquidity Pool." No lockup or cap stated (primary) | **not verified** | $42,994 (DefiLlama protocol page, secondary) | not in the yields pool list with a usable pool. A kamino-lend ALP market `48be958c-cb85-4baa-8131-891d09c2193d` shows TVL $29.6K and apy 0 | not computable | Maintenance mode announced 12 Nov 2025 (**secondary**, search snippets from news sites; Pyth ALP/USD.RR feed paused 16 Nov 2025, primary Pyth forum post) | no |
| Drift, now Velocity | Drift Protocol, rebranded to Velocity effective 1 Jul 2026 (**secondary**, X posts reported by news) | Drift's own counterparty pool is not confirmed in this scout; the insurance-fund part is the other scout's | Not checked | Not checked | **not verified**. The drift.trade docs redirect to docs.velocity.exchange; the Terms page was not reached | not checked | `drift-staked-sol` (DSOL, LST, not a house pool) `296651fc-25f6-4434-b8ec-17c2af9808da`: 625 rows, 2025-03-19..2026-12-03, TVL $171.4M | DSOL is an LST, see section 3 | **Exploit: ~$280M on 1 Apr 2026, attributed to Lazarus Group** (secondary: The Defiant, Mitrade, Blockworks; amounts vary $270-295M; not from a primary post) | no (the lab's order-book scout covers this) |
| Zeta | Zeta Markets | Order book (CLOB) perps on Solana; not a house pool | n/a | n/a | not verified | $0 on DefiLlama, 24 Nov 2026 (secondary). Blockworks reports it was shut in May and folded into Bullet (**secondary, dates inconsistent**) | `defillama.com/derivatives/zeta` (no yields pool) | n/a | ZEX token wind-down (RootData, secondary) | no |
| GMX v2 on Solana (GM pools) | GMX | Pool counterparty, GM pools | Basket / one-sided stables | n/a | not verified | Each GM pool on DefiLlama under $2M (WTI, JPY, AUD etc.). None over $10M | `gmx-solana` project, 73 pools | not computed (below threshold) | none found in this scout | partial (lab has GM ETH-USDC on Arbitrum/EVM, R449) |

Note on "non-EVM house pool above $10M TVL" on DefiLlama: the only one found is JLP (Jupiter, $92.4M; Kamino JLP
$32.4M, a second market of the same token). Everything else at that size in the Solana pool list is a staking
token, a lending market or a stablecoin.

## 3. Hedged staking: Solana LSTs

APY column is DefiLlama `apyBase`, averaged over the daily points of each calendar year (mean of points where apyBase is
not null; 2026 runs to 2026-12-03). Mean, not compounded. **Secondary.**

| Token | Protocol | DefiLlama pool id, /chart range | TVL, last | 2025 avg apyBase (n) | 2026 avg apyBase (n) | APY history source (primary) | Accepted as collateral for SOL short (documentation line) |
|---|---|---|---|---|---|---|---|
| JitoSOL | jito-liquid-staking | `0e7d0722-9054-4907-8593-567b353c0900`, 618 rows, 2025-03-26..2026-12-03 | $700.7M | 6.95 (281) | 5.38 (337) | Jito Kobe API `https://kobe.mainnet.jito.network/api/v1/stake_pool_stats` (APY as decimals, daily; per Jito developer docs found via search; **not fetched live**) | Drift/Velocity docs snapshot lists JitoSOL, initial asset weight 80% (secondary snapshot via search; live table not readable) |
| mSOL | marinade-liquid-staking | `b3f93865-5ec8-4662-90a0-11808e0aa2bd`, 646 rows, 2025-02-26..2026-12-03 | $154.6M | 7.52 (309) | 5.75 (337) | Marinade API, not checked | Drift 2022 listing announcement gives collateral weight 0.8 (secondary, historical). No current figure found |
| bSOL | blazestake | `387d6732-59f0-4ae0-8a88-aba75a5cbe4a`, 288 rows, 2026-02-19..2026-12-03 | $61.2M | n/a | 5.16 (288) | BlazeStake API, not checked | Drift docs snapshot lists bSOL, initial asset weight 80% (secondary) |
| INF | sanctum-infinity | `3075a746-bdd1-4aac-bcd5-b035abee2622`, 288 rows, 2026-02-19..2026-12-03 | $128.4M | n/a | 5.80 (288) | Sanctum API, not checked | not found in any Drift/Velocity source read |
| JUPSOL (extra) | jupiter-staked-sol | `52bd72a7-9e81-4112-abb4-71673e8de9bf`, 646 rows, 2025-02-26..2026-12-03 | $382.3M | 7.78 (309) | 5.84 (337) | DefiLlama only | not checked |
| DSOL (extra) | drift-staked-sol | `296651fc-25f6-4434-b8ec-17c2af9808da`, 625 rows, 2025-03-19..2026-12-03 | $171.4M | 7.80 (288) | 5.81 (337) | DefiLlama only | n/a |

**Documentation line for portfolio margin (Velocity/Drift cross-collateral), primary:** "Every asset deposited into a
subaccount backs every position in that subaccount." and "The quote asset carries 1.00; every other asset carries less."
(`https://docs.velocity.exchange/getting-started/cross-collateral-deposits`, which redirects from docs.drift.trade).
The live weight table on that page showed "Loading..." and the page does not name JitoSOL, mSOL, bSOL or INF. So
**the LST-as-collateral claim for a SOL short rests on secondary snapshots only.** No perp venue reached here is
confirmed to accept an LST as collateral for a SOL short from a French account.

Jupiter Perps: no collateral line for LSTs was readable.

## 4. Candidates

- **Best house pool: JLP** (Jupiter). It is the only Solana house pool above $10M with a data series. Its 2026 hedged
  return is +5.6%/yr (lab, R449). That is below the lab's HLP and LLP figures (+10.7, +10.8, R446) and below
  HYPE carry (+10, R445), so as a yield lane it is weak in 2026. French access is **not verified** (no restriction line read).
- **Second house pool: none credible.** FLP is of unknown status (one secondary wind-down claim). ALP is in maintenance mode
  per secondary sources and holds $43K. Zeta is folded (secondary). GM pools are under $2M each.
- **Best hedged-staking route:** not confirmed. The natural structure is JitoSOL (or mSOL) held plus a SOL-PERP short
  on a venue that takes the LST as collateral. The only venue documented for LST collateral is Drift/Velocity
  (secondary snapshot: JitoSOL and bSOL at 80% initial weight). Its French access and current status are unverified,
  and its April 2026 exploit makes it a poor candidate until a primary account of the post-exploit state is read.
  Without the hedge, JitoSOL earned 5.38%/yr in 2026 on DefiLlama (secondary) and it is a spot-only carry, not hedged.

## 5. Biggest risks

1. **Venue status and loss history.** Drift lost ~$280M on 1 Apr 2026 and rebranded to Velocity (secondary; amounts
   disagree). Adrena went into maintenance mode 12 Nov 2025 (secondary). Zeta is folded (secondary). A house pool that
   has stopped taking new development may stop repricing or pay out less on losses.
2. **Access and legal.** None of the French-access terms I tried could be read (Jupiter, Velocity, Flash, Adrena: the
   terms URLs returned 404, redirected, or showed no text). The lab's venue-access note (`docs/reviews/venue_access_fr_20261110.md`)
   records this problem for other venues. Until a primary terms line is read, no venue here is shown reachable from France.

## Limits (what was not checked)

- No primary JLP, FLP or ALP docs were reached. FLP and ALP rows rest on search snippets, marked secondary.
- DefiLlama `apyBase` is DefiLlama's own calculation, not the pool's. For JLP it is absent.
- LST APY numbers are means of daily `apyBase`, not compounded, and not checked against Jito's or Marinade's own API.
- The Hyperliquid HLP and LLP figures and HYPE carry are quoted from the lab's own files (R445, R446), not re-fetched.
- The `data/` folder was listed but not searched for DefiLlama yields data.
