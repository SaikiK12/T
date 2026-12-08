# Scout: rebuilding every Pendle V2 market on Ethereum from public sources (2026-12-08)

Scope: small probes only, about 65 requests, no key, no sign-up. Raw responses are in
`/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/scout_pendle/`.
Nothing was committed. Lead, not fact: each row below is one probe and its weakest link is named.

## Context read first
- `registry/methods.csv` line 415 (M508): "Ethereum's market factories (v1, v3-v6) created 668 markets; of the 160 unlisted, 48 still have Pendle history ... and 112 return 404" (probed 2026-11-11).
- `scripts/seen_rounds.py --pages "Pendle"` lists 18 files under `docs/reviews/room_20261203/` plus files in 20261125d, 20261207 and 20261208. I did not open them; they are for the next reader.
- `scripts/record_pendle_pt.py` (docstring): a daily forward snapshot of active markets (`/core/v1/markets/all?isActive=true`) plus a listing of every market the API lists. It cannot recover a failed market's past. It is the forward record only.

## Numbers table (measured here)

| item | value | source |
|---|---|---|
| Ethereum factories in deployments file | 5 market factories: v1 `0x27b1dAcd74688aF24a64BD3C9C1B143118740784`, v3 `0x1A6fCc85557BC4fB7B534ed835a03EF056552D52`, v4 `0x3d75Bd20C983edb5fD218A1b7e0024F1056c7A2F`, v5 `0x6fcf753f2C67b83f7B09746Bbc4FA0047b35D050`, v6 `0x6d247b1c044fA1E22e6B04fA9F71Baf99EB29A9f` | probe 1 |
| CreateNewMarket logs per factory (Blockscout getLogs) | v1 38, v3 56, v4 13, v5 335, v6 257 | probe 3 |
| Unique factory-created markets | 699 (no market appears in two factories) | probe 3, scratch |
| Ethereum markets in Pendle lists | 475 with `isActive=false`, 47 with `isActive=true`, 0 overlap | probe 5 |
| Factory markets absent from both lists | 177 | probe 5, scratch |
| M508 for comparison | 668 markets, 160 unlisted, 508 Ethereum expired listed | registry line 415 |
| Sample of 12 unlisted markets on historical-data | 6 HTTP 200 (one of them only 1 day), 6 HTTP 404 "market is unsafe" | probe 5 |

## Probes

### 1. Factory addresses: WORKS
Request: `GET https://raw.githubusercontent.com/pendle-finance/pendle-core-v2-public/main/deployments/1-core.json` (HTTP 200, 5.3 KB).
Excerpt: `"marketFactory": "0x27b1dAcd74688aF24a64BD3C9C1B143118740784"`, `"marketFactoryV3": "0x1A6fCc85557BC4fB7B534ed835a03EF056552D52"`, `"marketFactoryV4": "0x3d75Bd20C983edb5fD218A1b7e0024F1056c7A2F"`, `"marketFactoryV5": "0x6fcf753f2C67b83f7B09746Bbc4FA0047b35D050"`, `"marketFactoryV6": "0x6d247b1c044fA1E22e6B04fA9F71Baf99EB29A9f"`.
Limit: the file has no V7 key. The repo has `contracts/core/Market/PendleMarketFactoryV7Upg.sol`. Blockscout reports the V6 address's implementation as `PendleMarketFactoryV7Upg`, so V6 is a proxy over V7 code. A separate V7 proxy address may exist; not checked.

### 2. CreateNewMarket event and topic0: WORKS (signature from source; topic0 computed)
Source: `contracts/interfaces/IPMarketFactory.sol` (lines 7-9) and the emit in `contracts/core/Market/PendleMarketFactoryV7Upg.sol:102`:
`event CreateNewMarket(address indexed market, address indexed PT, int256 scalarRoot, int256 initialAnchor, uint256 lnFeeRateRoot)`.
No keccak library was installed (`Crypto`, `eth_hash`, `web3`, `sha3` all missing), so I wrote a stdlib keccak-256 (scratch `keccak.py`). It reproduces the known vectors: empty-string hash `c5d2460186f7...a470`, Transfer topic `ddf252ad...`, and `expiry()` selector `e184c9be`.
- v3-v6 topic0: `0xae811fae25e2770b6bd1dcb1475657e8c3a976f91d1ebf081271db08eef920af` (matched on the logs).
- v1 topic0: `0x166ae5f55615b65bbd9a2496e98d4e4d78ca15bd6127c0fe2dc27b76f6c03143`, for `CreateNewMarket(address,address,int256,int256)`. This is the 4-parameter event with no `lnFeeRateRoot`. Its name comes from Blockscout's decoded ABI, not from source. The v1 source was not read.

### 3. Logs from a public explorer: WORKS, no key
- getLogs (one call per factory, topic0 filter): `GET https://eth.blockscout.com/api?module=logs&action=getLogs&address=0x6fcf753f2C67b83f7B09746Bbc4FA0047b35D050&fromBlock=0&toBlock=latest&topic0=0xae811fae25e2770b6bd1dcb1475657e8c3a976f91d1ebf081271db08eef920af`. Result: `{"status":"1","message":"OK","result":[...]}`, 335 rows for V5 (238 KB), 257 for V6, 56 for V3, 13 for V4. Each row has `topics[1]` = market address. Using the wrong topic (the v3-v6 one against v1) returns `"No logs found"`, which is a real zero. Note that `page`/`offset` was ignored: `page=1&offset=5` on v1 still returned all 38 rows, so no cap was hit below 335. The cap above that is untested.
- v2 address logs: `GET https://eth.blockscout.com/api/v2/addresses/0x6d247b1c044fA1E22e6B04fA9F71Baf99EB29A9f/logs` returns 50 items per page with `next_page_params: {"index":1558,"block_number":26517270}`. Page 2 `...logs?block_number=26517270&index=1558` returned 50 items with `next_page_params: {"index":385,"block_number":26487954}`. This path also returns other events (45 of 50 on page 2 were `SetOverriddenFee`), about 128 KB per page. It is heavier than getLogs.

### 4. Archive eth_call on public RPCs: MIXED
Probe: `eth_blockNumber`, then `eth_call` of `expiry()` (`0xe184c9be`) on `0x00b321d89a8c36b3929f20b7955080baed706d1b` at `latest` and at `0x13a0000`.

| endpoint | latest | archive 0x13a0000 |
|---|---|---|
| ethereum-rpc.publicnode.com | works, `0x6722c880` (= 1730332800 = 2024-10-31 00:00 UTC) | refused: `"Archive requests require a personal token"` |
| eth.llamarpc.com | Cloudflare `error code: 525` | same |
| cloudflare-eth.com | `-32046 Cannot fulfill request` | `-32603 Internal error` |
| eth.drpc.org | works, `0x6722c880` (blockNumber `0x195b690`) | works, `0x6722c880` |
| 1rpc.io/eth | `-32001` usage limit reached | same |

Weakest link: `expiry()` is immutable, so drpc's answer at 0x13a0000 shows it serves a 2024 block, but it does not prove it serves mutable state (a balance or a pool reserve). That check is next, on drpc, before any build.

### 5. Pendle API for an unlisted market: WORKS, and the 404 is not "no history"
- Listed control: `GET https://api-v2.pendle.finance/core/v2/1/markets/0x00b321d89a8c36b3929f20b7955080baed706d1b/historical-data?time_frame=day` returns 200, `{"total":86,"timestamp_start":"2024-08-06T00:00:00.000Z","timestamp_end":"2024-10-30T00:00:00.000Z","results":[{"timestamp":...,"maxApy":...,"baseApy":...,"underlyingApy":0,"impliedApy":0.2471...,"tvl":0.0971...}...]}`. The series ends the day before expiry.
- Unlisted, with a 200: `0x01d143a7665bb5ae93fbb3120f1f679bb5ad6164` (in neither list, from Blockscout logs) returns 200, `total 120`, 2026-05-27 to 2026-09-23, with `impliedApy` and `tvl`. So the API serves history for markets its list omits.
- Unlisted, with a 404: `0x02972d8f8d0e9b82138f3cfddd3fb64dc548692f` returns HTTP 404, body `{"message":"market is unsafe","error":"Not Found","statusCode":404}`. The same body came for 5 more of the 12 samples.
- Sample of 12 unlisted (seed 20261208): 6 x 200, 6 x 404 "market is unsafe". The 200s run to end dates from 2025-12-17 to 2026-09-23. The 404 is an API safety flag, not a proof of missing history. M508's reading of 112 x 404 as failed-and-gone is therefore suspect. Weakest link: 12 samples, and what "unsafe" means is not known.
- Lists: `GET .../core/v1/markets/all?isActive=false` returns 772 markets (475 Ethereum). `?isActive=true` returns 88 (47 Ethereum). The union holds 522 Ethereum markets, 177 fewer than the 699 factory markets.

### 6. Historical USD prices of failed tokens (DefiLlama): PARTIAL
Token addresses come from the Pendle records (xUSD via `underlyingAsset` of market `0x577aff6ddad1d25ee18fee16de7037de44f2f5e8`, name xUSD) and from Blockscout token records (names checked).
- xUSD `0xe2fc85bfb48c4cf147921fbe110cf92ef9f26f94`: `GET https://coins.llama.fi/chart/ethereum:0xe2fc85bfb48c4cf147921fbe110cf92ef9f26f94?start=1759276800&span=90&period=1d` returns 89 daily points, 2025-09-30 to 2025-12-28. Failure window: 1.2638 (2025-11-02), 0.9534 (11-03), 0.2417 (11-04), 0.0761 (11-11), 0.0511 (12-01). Covered.
- sdeUSD `0x5C5b196aBE0d54485975D1Ec29617D42D9198326` (Blockscout name "Elixir Staked deUSD"): 79 points, 2025-10-01 to 2025-12-26. 1.0674 (2025-11-06), 0.0027 (11-15), 0.0011 (11-28). Covered.
- deUSD `0x15700b564Ca08D9439C58cA5053166E8317aa138` (Blockscout name "deUSD", 6,017 holders): the chart returns `{"coins":{}}` for 2025-10-01 and for a 2025-11-05 start. Only `/prices/current` returns, at 1e-8. No history for the collapse in DefiLlama. The PT-sdeUSD markets need the sdeUSD series anyway.

## Table

| probe | works? | limit (rate, page size, depth) | what it gives the rebuild |
|---|---|---|---|
| 1. factory addresses (deployments JSON) | yes | one 5 KB file; no V7 key | the 5 factory addresses |
| 2. CreateNewMarket topic0 | yes (keccak in stdlib, checked on known vectors) | none | v3-v6 topic0 `0xae811fae...`; v1 topic0 `0x166ae5f5...` |
| 3a. Blockscout getLogs by topic0 | yes | one call per factory, no page needed under 335 rows, 1 s pacing | all 699 creation events in 5 calls, block from 0 |
| 3b. Blockscout v2 address logs | yes | 50 per page, cursor = `index` + `block_number` | a fallback; heavier, mixes other events |
| 4a. publicnode archive | no | archive needs a personal token | none |
| 4b. llamarpc / cloudflare-eth | no (525 / internal error) | none | none |
| 4c. drpc archive | yes for `expiry()` at 2024 block; mutable reads untested | free tier, limit unknown | the state reads that rebuild implied rate and PT price |
| 4d. 1rpc | no (usage limit) | rate-limited | none |
| 5a. Pendle historical-data, listed control | yes | 86 days for the control | a check of the field's shape |
| 5b. Pendle historical-data, unlisted | 6 of 12 yes; 6 of 12 404 "market is unsafe" | 1 request per market | history for markets the list omits; the 404 is a flag, not proof of no history |
| 5c. Pendle lists | yes | isActive=false: 772 (475 Eth); true: 88 (47 Eth) | cross-check of the 699 factory markets (177 absent) |
| 6. DefiLlama chart for xUSD / sdeUSD | yes | 90-day span in one call, daily points | prices for the failure windows |
| 6b. DefiLlama chart for deUSD | no history (current price only) | none | none; a gap to mark |

## Discrepancy to resolve before anyone quotes M508
- M508 (2026-11-11) says 668 markets, 160 unlisted, 508 Ethereum expired. Today's counts from the same 5 factories: 699 unique markets, 177 absent from both lists, 475 Ethereum on the expired list. Some of the difference may be new markets since 11-11; some may be a different endpoint or a different counting rule. Not reconciled.
- M508's reading of 112 x 404 as failed-and-gone is not supported. 6 of 12 unlisted markets returned data here, and the 404 body says "market is unsafe".

## Plan: cheapest full rebuild these probes support
1. Pull the CreateNewMarket logs from block 0 for the five factories (v1 topic `0x166ae5f5...`, v3-v6 topic `0xae811fae...`): five Blockscout getLogs calls. Dedupe to market addresses (699 now) and keep block, tx and timestamp. Check that no V7 proxy address exists beyond the deployments file.
2. For each market, call Pendle historical-data (`time_frame=day`) at 1 s pacing. Keep the 200s. For each 404, store the body and the flag, and mark it "api-unsafe" rather than "no history".
3. For the 404 and the rest, read the mutable state at each day's block with drpc archive `eth_call`. First confirm one mutable read (a PT balance or the market's reserve) at an old block before building, since `expiry()` only proves the block exists.
4. Map each market's underlying and PT to DefiLlama charts. xUSD and sdeUSD return; deUSD does not, and that gap is marked.
5. Keep the raw responses in the scratchpad until the repo path is approved. Budget: about 700 Pendle calls and one archive read per market-day, with the drpc free-tier limit unknown and to be measured first.

Not probed: the meaning of "market is unsafe"; the Blockscout cap above 335 rows; drpc rate limits and mutable archive reads; the V7 factory address.
