# Scout report: MA-S1, liquid-staking redemption queues (2026-12-01)

## WHAT THE LAB KNOWS
- Never tested. `docs/reviews/open_questions.md:40`: "open, never registered; needs stETH/ETH prices and queue lengths". `docs/reviews/miss_audit_20261201.md:79`: "no round and no method row on the queue".
- Nearest row: `registry/methods.csv:74` (M073, cascade bid ladder naming "wBETH and BNSOL" depegs, BLOCKED). No stETH, Lido, LST or withdrawal row in `registry/rounds.csv`.
- Earlier sketch, not a test: `docs/reviews/room_20261125/inventions.md:44-64` (Candidate 1, "Unbonding-queue discount"). Its 0.5% discount at queue >3 days is "[I, not measured]".
- `inventions.md:19` says "the stETH:ETH rate is fixed at finalization". The Lido page I read does not say that (see MECHANISM). Treat it as unverified.
- `docs/reviews/room_20261201/miss_crypto.md:88,100-102` names the same test: daily stETH/ETH against queue length.
- `scripts/seen_rounds.py --pages "staking,withdrawal"` lists only room documents, not a round. I did not open `experiments/`.

## MECHANISM
- Lido help, https://help.lido.fi/en/articles/7858315-how-long-does-an-ethereum-withdrawal-take: "Under normal circumstances, the stETH or wstETH withdrawal period can take anywhere between 1-5 days." "the more stETH is locked in the withdrawal request queue, the longer a staker is supposed to wait." "During the Bunker mode which is activated under extreme conditions" requests are processed more slowly. "The more exits there are, the longer a validator has to wait." The page does not say how the rate is set at finalization.
- Exit cap, https://eips.ethereum.org/EIPS/eip-8061: the current cap is 256 ETH per epoch, "extended to exits" by EIP-7251. The proposal calls for "removing the cap on exits." I did not fetch EIP-7514's text. A search summary says it caps activations, not exits; that is unverified against the text.
- Other LSTs: NOT DONE. The Rocket Pool, cbETH and wBETH primary pages were not read; `api.rocketpool.net/api/mainnet/status` returned 404.
- Return basis: a redemption pays ETH, and stETH earns staking yield (Lido APR 2.275%, `eth-api.lido.fi/v1/protocol/steth/apr/last`). The excess over a T-bill is therefore ETH-denominated; a USD T-bill comparison needs an ETH hedge.

## HISTORY
- June 2022: The Block reports the discount "drops to 5%" on 10 June (https://theblock.co/news/defi/2022-06-10-lido-staked-ether-steth-discount-drops-to-5-for-second-time-in-one-month-151380). A Gate timeline gives 0.9458 at 16:20 on 13 June (https://www.gate.com/blog/1134, secondary). Protos gives a low of -7% in mid-June (https://protos.com/?p=27494). Redemption was locked until Shanghai; Fortune gives "six to 12 months" (https://fortune.com/2022/06/17/steth-token-trading-pool-crypto-investors). That was no queue at all.
- 22 July 2025: unfinalized queue 235,728 stETH, stETH "slightly below" peg (https://invezz.com/news/2025/07/23/ldo-price-turns-bearish-as-lidos-unfinalized-withdrawals-hit-all-time-high/, citing Dune). Not measured against a price.
- January 2026: no source found.

## DATA
- Held in `data/`: none. `ls data | grep -i -E "steth|lido|lst|wbeth|eth"` gives only ETH perp and pair folders.
- Scratch series, not in the repo: CoinGecko `staked-ether` market_chart, days=365, daily, 366 points 2025-12-02 to 2026-12-01 (`/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room2/cg365.json`).
- Request results (20 s timeout):
  - CoinGecko market_chart days=5: 200, hourly. days=365: 200, daily. range endpoint: 401 (key needed). OHLC: 429.
  - Lido stats: 200 (totalStaked 9,664,047.79 ETH). APR: 200. withdrawals/queue, /info, /status: 404. No queue API found.
  - Curve getPools ethereum/main: 200. ETH/stETH pool `0xDC24316b9AE028F1497c275EB9192a3Ea0f67022`, usdTotal 63.04M.
  - validatorqueue.com: 200, HTML only; /api/stats 404 (scrape).
  - beaconcha.in validators/queue: 401 (key needed).
  - Binance klines STETHETH and WBETHETH: 451 (restricted location from here). data.binance.vision STETHETH daily 2025-01-01: 404, pair path unconfirmed.

## CHEAPEST OBSERVATION
Check the CoinGecko print on 18 January 2026: 0.766, against 1.00136 on 15 January and 0.99497 on 19 January. A 23% gap that reverts in a day is probably a print error until a Curve pool read on that block confirms it. Then pull the pool ratio daily against a queue series, from a Dune dashboard or contract reads (not available through the API above).

## SIZE
- CoinGecko daily ratio, 366 days: 26 days at or below 0.995 (≥50 bp); 42 days at or below 0.999 (≥10 bp). Clusters: 2-9 Dec 2025 (2.3-6.6%), 2-10 Apr 2026 (4.1-5.5%). Sourced from the scratch series.
- The series median is 1.0019, so stETH sits above ETH on this reference. The ratio is not anchored to a pool, so the levels are unreliable until checked.
- Costs: about 10 bp a side, so about 20 bp round trip (assumed; task spec). T-bill 3.5-4.0% (assumed; not fetched). A 5-day queue costs about 5 bp of time value. Break-even discount is about 25 bp.
- Capacity: Curve ETH/stETH pool 63.04M USD (sourced). At 1% participation: about 0.6M USD (assumed).
- Fermi: 2-4 episodes a year at 30-60 bp, for 0.6M USD: about EUR 0-5k a year before tax (assumed; wide).

## RISKS
1. Price reference: the CoinGecko median above 1 and the 18 January print. Need pool-based prices.
2. ETH denomination: the return is ETH; hedge before comparing with a T-bill.
3. Bunker mode and slashing: the discount is unbounded when redemption stops (2022 precedent).
4. Finalization rate not verified (`inventions.md:19` is unsupported by the page read).
5. Queue series missing; no contract read done.
6. Other LSTs unread (Rocket Pool, cbETH, wBETH).
7. Smart-contract and counterparty risk on any wrapper.
