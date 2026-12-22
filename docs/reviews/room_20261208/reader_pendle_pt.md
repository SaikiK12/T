# Reader report: Pendle PT mechanics, literature, and PT incidents (room 20261208)

Fetch date for every web source below: 2026-12-08. Scope: primary sources first; news used only as an index and labelled as such. No data files opened. Nothing written under the repo except this file.

## 0. What the lab already has (and what it establishes)

Searches run: `scripts/seen_rounds.py --pages` for "Pendle", "principal token", "Boros".

- Pendle hits: `docs/reviews/room_20261125d/scout_rates.md` (6), `docs/reviews/room_20261202/audit_blocked_b.md` (1), `docs/reviews/room_20261125/audit_carry.md` (1), `docs/reviews/room_20261203/scout_defi_rates.md`, `docs/archive/best_edge_proved_and_live_paper_20261207.md`, `docs/archive/five_family_research_extensions_20261208.md`, `docs/archive/gemini_candidates_triage_20261208.md`, `docs/archive/MASTER_REPO_CATALOG_20261208.md`.
- "principal token": no hits outside the Pendle-related files above (no separate PT round).
- "Boros": the room_20261125d scout and the R412/R413 rate-lock work (`registry/rounds.csv:198-199`). Boros is a separate Pendle product (fixed vs floating funding), not PT.
- `registry/methods.csv:415` (M508): BLOCKED. The row says Pendle's API lists 840 expired markets (508 on Ethereum) but not all failed ones; Ethereum factories created 668 markets, 160 unlisted, 48 with Pendle history (21 above $1M peak TVL, including PT-xUSD-18DEC2025 at $7.5M), 112 return 404, including the two PT-sdeUSD-11DEC2025. It says the API read is therefore not survivorship-free. Unblock: rebuild TVL, implied rate and terminal value from archive `eth_call` on the factory list.
- `docs/reviews/room_20261203/scout_defi_rates.md` (Card 3): Pendle PT vs sUSDe, not tested; its own Pendle doc URLs returned 404 in that session, consistent with what I found here (section 1 below).
- GE2 (`docs/reviews/open_questions.md:77`): open. The Gemini agent's filter (liquidity >= $2.5m, implied >= 8%/yr, >= 30 days left) selects 4 stablecoin PT markets on 12-08. The daily recorder `scripts/record_pendle_pt.py` starts 2026-12-09 (88 active, 772 inactive markets on 12-08). The note says the API keeps history for listed markets, expired ones included, but drops failed ones.

What this establishes: the lab holds no PT price series, no implied-rate formula check and no test. The one measured fact is that failed markets are missing from the API, so any history read from it is survivorship-biased. The GE2 recorder is the first forward data. Nothing here changes a verdict; it confirms M508 and GE2 are the right holders.

Not repeated from the lab: the rate-lock results (R412, R413) and the USDe flow test (R488), which concern Boros and USDe, not PT.

## 1. Mechanics (Pendle's own docs and contracts)

**1a. What one PT redeems for at maturity.**
- Source: https://docs.pendle.finance/pendle-v2/ProtocolMechanics/YieldTokenization/PT (fetched 2026-12-08).
- Quote: PT is redeemable "1:1 for the accounting asset", and the page says this is "_NOT_ the **underlying asset.**"
- Example on the page: "1 ETH worth of ezETH upon maturity."
- So the redemption is 1:1 in the SY's accounting asset, not a 1:1 in the underlying token and not a market-rate conversion. Which token the accounting asset is for each market is set by its SY.

**1b. The SY (the wrapper that holds the yield).**
- Source: https://docs.pendle.finance/pendle-v2/ProtocolMechanics/YieldTokenization/SY (fetched 2026-12-08).
- Quote: "SY is a token standard that implements a standardized API for wrapped yield-bearing tokens within smart contracts."
- Quote: SY "is the direct recipient of all accrued yield and points from that asset."
- Quote: "the ratio is not strictly 1:1" for some tokens (the page names mPendle and aUSDC).
- Quote: "Integrators should verify the specific wrapping mechanism for each SY token."

**1c. What happens to PT if the SY's asset loses value, is paused, or is exploited.**
- Not found in the PT or SY pages. Both are silent on pause, depeg and exploit. The PT page only says PT's value should match the accounting asset at maturity "when redemption is enabled", with no text on what happens when it is not. It links to a Security section that I could not read.
- Inference (labelled, not from a source): PT has no protection of its own. Its 1:1 claim is on the SY's accounting asset, so a loss in the underlying or a pause in its redemption reaches PT pro rata through the SY. The Usual Jan-2025 repricing (section 3) shows that a yield token's redemption terms can be changed by its issuer, which PT then inherits.
- I did not verify this in the contracts (see 1e).

**1d. The implied APY and the PT price formula (lnImpliedRate, scalar, expiry).**
- Not found in Pendle's own docs. URLs tried, all HTTP 404 on WebFetch:
  - https://docs.pendle.finance/ProtocolMechanics/PendleMarketAPYCalculation
  - https://docs.pendle.finance/pendle-v2/ProtocolMechanics/Market/Overview
  - https://api-v2.pendle.finance/core/docs/scalar (returned only the title "Pendle V2 API Docs"; no formulas)
- Third-party only (not verified against Pendle code): a search summary says a WatchPug LpOracle audit (https://skynet.certik.com/third-party-audit-reports/jqfm0se0f03r/3CeCmXnDw76Sl9C32839bA/5db1acfea0b30f30a41df8e7dbaf6147/WatchPug-LpOracle.pdf, not fetched) feeds the log implied rate into an exchange-rate function with time to expiry. A non-Pendle analytics page writes PT price as exp(-implied_rate x years). That is a continuous-compounding framing, not Pendle's exact formula; the exact `lnImpliedRate` and scalar definitions remain unverified.
- Contract to read next: `contracts/` in https://github.com/pendle-finance/pendle-core-v2-public (the main page fetched; the README has no redemption text). `contracts/core/Market/PendleMarketV3.sol` returned 404 on the path I tried. Names suggested by the search summary (`MarketMathCore`, `PendleLpOracleLib`) were not fetched.

**1e. The repo and the contracts.** The repo main page lists `contracts`, `script`, `deployments`, `merkle-distribution`, `audits`, `whitepapers`. `deployments/1-core.json` (cited in M508) was not fetched. Not verified: redemption path, the scalar, the fee.

**1f. Swap fee a PT buyer pays.**
- Not found. The Pendle market-overview page returned 404 (above). No fee number was retrieved from a primary source. Blockworks has a fee-margin page (https://blockworks.com/analytics/pendle/pendle-financials/pendle-market-fee-margin), not fetched.

## 2. Literature

**2a. The best paper found.**
- Title: "A Multi-Asset Dataset and Tail-Risk Framework for DeFi Yield Trading Derivatives". Authors: Huaiyu Jia, Jieshun You, Jingyu Liu, Yizhi Luo, Shuo Sun. arXiv:2610.34930, submitted 26 Oct 2026. URL: https://arxiv.org/abs/2610.34930 (abstract fetched 2026-12-08; full text not read).
- Main claim, from the abstract: the paper builds a 24-month dataset of Pendle markets and a Tail-MSE loss, and its strategy earns better risk-adjusted returns in "over half of all markets".
- Quote: "spanning 24 months across 340 active markets with complete lifecycle observations".
- Quote: "enabling the Tail-MSE Sniper strategy to achieve superior risk-adjusted returns in over half of all markets".
- Implied rates against realized yields or PT returns: not checked; the abstract does not say. The full PDF/HTML was not fetched (I read the abstract page only).
- Failed markets: not stated. The dataset is "340 active markets", which suggests markets that failed or expired early are not in it. That is the same survivorship gap M508 names. Treat the paper's returns as survivor-conditional until its PDF says otherwise.

**2b. Other papers.** Searches for "Pendle", "yield tokenization", "principal token", "fixed rate DeFi" on arXiv returned only the paper above plus secondary guides (CoinPaprika explainers, a Medium essay). Not found: a second academic paper on Pendle or PT pricing. URLs of the searches: arxiv.org search results via WebSearch "Pendle yield tokenization principal token arXiv paper fixed rate DeFi" (2026-12-08). The arXiv PDF link in the results (https://arxiv.org/pdf/2605.18343) appeared in a formula search and was not opened.

## 3. PT incidents

Index sources are news; primary sources are noted where found.

**3a. Stream Finance xUSD, 4 Nov 2025.**
- Stream said an external fund manager disclosed a roughly $93M loss, and withdrawals and deposits were halted. Sources: https://decrypt.co/347285 and https://www.theblock.co/post/377400/stream-finance-halts-withdrawals-93-million-loss (index; fetched via search summary, not re-read).
- xUSD fell; reports give $1.26 to a low of $0.16 in a day, or a 77% drop to about $0.50 (PeckShield). Two different figures; both from news.
- A recursive leverage loop is reported (xUSD as collateral to borrow stablecoins to mint more xUSD). CoinShares: https://coinshares.com/corp/insights/the-node/edito-07-11-25/ (index).
- Primary post-mortem: not found. Stream said it would publish one; none appeared in the results. Stream engaged Perkins Coie to investigate (news report).
- Pendle PT outcome: not found from primary sources. IPOR Labs, a third party, writes that the xUSD depeg "stress[ed] PT markets" through allocator behaviour: https://ipor-labs.notion.site/xUSD-Contagion-Second-Order-Risks-and-the-PT-Yield-Curve-as-a-Risk-Management-Tool-2a868a3d76da80c2b1b2f6915c429779 (fetched 2026-12-08; the page returned only the word "Notion" to my fetch, so its content is from the search summary only). The lab's M508 names PT-xUSD-18DEC2025 at $7.5M peak TVL.

**3b. Elixir deUSD and sdeUSD, Nov 2025.**
- Elixir sunset deUSD; The Block (index): https://www.theblock.co/post/377961/elixir-sunsets-deusd-synthetic-stablecoin-following-stream-finance-unwinding-aims-for-full-redemptions (fetched 2026-12-08).
- Quote (Elixir): "We still believe this will be honored 1 for 1".
- Quote (Elixir): "Any affected LPs in AMM pools or lending markets will be able to claim the full value of their position."
- Quote (Elixir): "deUSD remains fully backed and Elixir is beginning the process of unwinding its lending position to Stream".
- The Block reports about 80% of deUSD holders were redeemed before the post, and the rest to be redeemed 1:1 in USDC. This is The Block's reporting, not a quoted Elixir figure.
- Reported low of deUSD about $0.015 (secondary news).
- sdeUSD: no sdeUSD-specific terms in the article. Morpho delisted the sdeUSD/USDC market; 3.6% bad debt reported (secondary: https://coinfomania.com/morpho-delists-elixir-sdeusd-bad-debt/, not fetched).
- Pendle PT: not in the Block article. A search summary says the compensation covers "all holders of deUSD and its derivatives (such as sdeUSD)", including Pendle LPs. Lab link: the PT-sdeUSD-11DEC2025 market is one of the 112 404s in M508, so its history cannot be read from the API.
- Primary Elixir statement on PT: not found.

**3c. Usual USD0++, 9 Jan 2025.**
- Repricing: an exit floor of $0.87 per USD0++, rising to $1 over four years. Source (secondary, Leviathan): https://leviathannews.substack.com/p/collateral-damage-usd0-depeg-leaves (fetched 2026-12-08).
- Quote: "Redeem USD0++ immediately at a floor price, set at $0.87, which will rise to $1 over the next four years."
- USD0++ fell "as low as $0.89 before stabilizing around $0.92".
- Quote: "One third of Usual's TVL sat in Pendle, where PT buyers suffered substantial loses after the repricing." No dollar figure for the PT losses.
- Quote: "With USD0++ revalued to a $0.87 redemption floor, the pricing assumptions underlying Pendle PTs were thrown into disarray."
- Morpho pool: TVL "declined by half to $25m" in hours (secondary).
- Primary Usual post on the Jan repricing: not found. The Usual blog post I fetched, https://usual.money/blog/sky-vault-arbitrage-recap, covers a different event (27 May 2025, a USD0++ deposit-path arbitrage in the usUSDS++ vault, about $42.8K gain, zero user or protocol funds lost, vault auto-paused). It does not mention the January repricing.

**3d. Ethena USDe, 10 Oct 2025.**
- USDe fell to about $0.65 on Binance during the 10-11 Oct sell-off, then recovered. Source: Bloomberg via search summary; Binance reimbursement of over $283M reported (secondary).
- Cause disputed: the founder argues an isolated Binance oracle problem, with minting, redemption and collateral working normally (https://cointelegraph.com/news/usde-depeg-oracle-issues-ethena-founder, secondary). Binance attributes it to thin liquidity and delayed cross-venue rebalancing (explainer).
- Pendle PT: not found. No source names a PT liquidation or PT loss from this depeg. Not verified.

**3e. Resolv USR, 22 Mar 2026 (index found; not on the original list).**
- An attacker minted USR without backing because the minting check relied on an off-chain service and the contract had no mint cap, per Rekt and a Chainalysis-cited summary (https://alpha.rekt.news/resolv-labs-rekt; https://www.theblock.co/post/394582/resolvs-usr-stablecoin-depegs-after-attacker-mints-80-million-unbacked-tokens-extracts-roughly-25-million). Reported losses about $24-25M; mint figure 50M early, 80M later.
- USR and wstUSR were accepted as collateral on lending platforms including Morpho and Gauntlet (secondary). Pendle PT-wstUSR: not found.
- Resolv says the issue affected issuance, not the collateral pool. That is the team's claim.

**3f. Pendle PT oracle move, date not stated (index; not primary).**
- A wallet bought yield tokens in a $9M Pendle pool, pushing a PT price down 2.8%. That cleared about $36M of looped positions on a Morpho market with $52M borrowed, "No bad debt was incurred." Source: https://thedefiant.io/news/defi/pendle-oracle-move-liquidates-usd36-million (fetched 2026-12-08). The article does not name the PT, the date, or a Pendle statement. A search summary says Re Protocol was "investigating whether the PT market price was intentionally manipulated"; the fetch did not mention Re Protocol, so that claim is unverified.

**3g. Level (lvlUSD).** Searched; no depeg or PT loss found. Pendle PT-lvlUSD markets existed (April 2025 integration, secondary). Level announced a wind-down (search summary). Not verified against Level's own page (level-money.gitbook.io was in the results; not fetched).

## 4. Not found / not checked

- Pendle's implied APY formula, scalar, fee: 404 on the docs pages tried; contract paths not fetched. Do not use any formula here until read from `contracts/` at a pinned commit.
- Stream Finance post-mortem; Elixir primary statement on PT; Usual primary post on the January repricing; Pendle's own announcement on xUSD or deUSD PT markets; Level's statement.
- The PDF/HTML of arXiv:2610.34930 (only the abstract read).
- Whether the Pendle PT of xUSD (18 DEC 2025) or sdeUSD (11 DEC 2025) paid out at maturity. The lab's M508 says these 404 on the API, so the answer is not in the lab's data either; the factory and archive path is the only route (M508's unblock).

## 5. Incidents table

| Asset | Date | What happened | PT outcome | Source | Confidence |
|---|---|---|---|---|---|
| xUSD (Stream Finance) | 4 Nov 2025 | External manager loss about $93M; deposits and withdrawals halted; xUSD depeg (reports differ: $0.16 low, or about $0.50) | Not found. Third-party: depeg "stress[ed] PT markets" (IPOR, search summary) | https://decrypt.co/347285; https://ipor-labs.notion.site/xUSD-Contagion-Second-Order-Risks-and-the-PT-Yield-Curve-as-a-Risk-Management-Tool-2a868a3d76da80c2b1b2f6915c429779 | Incident high; PT loss unknown |
| deUSD / sdeUSD (Elixir) | Nov 2025 (sunset 6 Nov per The Block) | deUSD withdrawals disabled; deUSD sunset; redemptions at 1:1 USDC promised; LP compensation | Not in article. Search summary: compensation covers Pendle LPs. PT-sdeUSD-11DEC2025 is in M508's 404 list | https://www.theblock.co/post/377961/elixir-sunsets-deusd-synthetic-stablecoin-following-stream-finance-unwinding-aims-for-full-redemptions | Medium on event; low on PT |
| USD0++ (Usual) | 9 Jan 2025 | Repricing: $0.87 exit floor, rising to $1 over four years; USD0++ about $0.92 | "PT buyers suffered substantial loses"; one third of Usual TVL in Pendle; no dollar figure | https://leviathannews.substack.com/p/collateral-damage-usd0-depeg-leaves | Medium on event (secondary); low on figures; no primary |
| USDe (Ethena) | 10-11 Oct 2025 | USDe to about $0.65 on Binance, recovered; cause disputed | Not found | https://cointelegraph.com/news/usde-depeg-oracle-issues-ethena-founder (secondary) | Medium on event; PT unknown |
| USR / wstUSR (Resolv) | 22 Mar 2026 | Unbacked mint via a cap-less minting path; about $24-25M drained; USR to $0.025 on Curve, recovered to about $0.85 | Not found for Pendle PT-wstUSR | https://alpha.rekt.news/resolv-labs-rekt; https://www.theblock.co/post/394582/resolvs-usr-stablecoin-depegs-after-attacker-mints-80-million-unbacked-tokens-extracts-roughly-25-million | Medium on event; PT unknown |
| Unnamed PT (Pendle pool) | date not stated | $9M-pool buy moved a PT price 2.8%; $36M of looped positions liquidated on a Morpho market; no bad debt | Liquidations on the lending side, not a PT loss at maturity | https://thedefiant.io/news/defi/pendle-oracle-move-liquidates-usd36-million | Low (index only; PT not named) |
| lvlUSD (Level) | not found | No depeg found | Not found | search only | Low |
