# Reader: DefiLlama's free stablecoin API, from its docs and source (Haiku room, 2026-12-09), with my notes

For rung d of `docs/methods/pendle_pt.md` (`experiments/stable_failure_v1/DRAFT.md`). The reader called no data
endpoint: the prices are reserved for a frozen test that runs after R549. Sources: `api-docs.defillama.com`
(`llms.txt`, `llms-free.txt`), `github.com/DefiLlama/peggedassets-server` (README, `src/types.ts`,
`src/adapters/peggedAssets/prices/index.ts`, `src/adapters/peggedAsset.type.ts`, two adapters). The server that
serves `/stablecoins` and `/stablecoinprices` (defillama-server) was not reachable.

## Endpoints (llms-free.txt, "Stablecoins")
| Path | Params | Fields | Quote |
|---|---|---|---|
| `stablecoins.llama.fi/stablecoins` | `includePrices` | `peggedAssets[]`, supply in `circulating[pegType]`, `price` or null | "`price` is the USD price of one coin, or `null` when there is no quote (many assets)" |
| `/stablecoincharts/all`, `/stablecoincharts/{chain}` | `stablecoin` id | `{date, totalCirculating}` | "Get historical mcap sum of all stablecoins" |
| `/stablecoin/{asset}` | id | `{id, name, symbol, totalCirculating, chainCirculating}` | "Get historical mcap and historical chain distribution of a stablecoin" |
| `/stablecoinprices` | none | `{date, prices}` | "Returns: array of {date, prices}" |

## What the source says
- **Price source.** `prices/index.ts` reads `coins.llama.fi/prices/current/…`, keyed by `coingecko:<gecko_id>` or an
  address. "Assets without a gecko_id never have a price entry."
- **A hard-coded price.** `finalRes["terrausd"] = 0` in `prices/index.ts`: a set value, not an observed price. A test
  must not read it as a depeg observation.
- **pegType** is an enum (`peggedUSD`, `peggedEUR`, `peggedVAR`, and 29 other currencies). `pegMechanism` and a
  yield-bearing flag were **not found** in the docs or source read.
- **Free API:** no key, rate limited (429), with no number published.

## Not established
Whether the list and the price history keep dead coins; the resolution and start date of `/stablecoinprices`; how a
missing day appears; the adapter names for USDN, USDR, deUSD, xUSD, USD0, USR and sUSD.

## My notes (verified on the repo)
- M535 (`registry/methods.csv:442`, R488) fetched DefiLlama's daily supply for coin 146 (USDe) on 2026-11-13. So the
  lab has used this API, for supply only. M192 (`:193`) is BLOCKED for a different question (a supply z-score).
- **What this changes in the draft.**
  - The class split by `pegMechanism` is unconfirmed, so it cannot be a frozen rule until the field is seen. The
    fallback is a hand list of the coins in R549's universe, which needs no field.
  - Coverage of dead coins decides whether the rate is biased low (survivorship). The design must measure it
    without reading prices before the freeze: the frozen rule reports the number of R549's known failures found in
    the list and the number with a price on their failure dates. If the failed coins are missing, the rate is a lower
    bound and the verdict can only be BAR_UNREACHABLE or UNDECIDED.
