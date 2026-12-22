# Reader: OKX and Binance settlement windows, Binance HODLer and Launchpool rules (Haiku room, 2026-12-09)

Asked because today's breadth sweep (`docs/archive/breadth_sweep_20261209.md`, rows 1 and 2) quoted these rules from
search snippets only. The report as returned follows; my note is at the end.

---

READER REPORT: OKX and Binance settlement and airdrop rules (2026-12-09). Scratch dir created at /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/reader_okx_hodler. Nothing written under /home/user/T. No journal, reserved, paper_ledger or results folder opened.

CAVEAT ON QUOTES: WebFetch returns a small model's extraction, not raw page bytes. Quotes below are as extracted and should be checked by a critic against the page before any number moves money. Where I only saw a search snippet, I say so.

## 0. What the lab already has (seen_rounds.py --pages, and registry)
- settlement: 14 pages, incl. docs/reviews/room_20261130/scout_settlement.md (OKX/Deribit/CF/Bybit settlement table, lines 23-30), docs/reviews/room_20261203/scout_crypto_plumbing.md (lines 1-40), docs/archive/TRADER_TALKS.md.
- HODLer: 2 pages, only docs/archive/breadth_sweep_20261209.md (row 1, line 29; line 52 says these were quoted from snippets) and room_20261203/scout_crypto_plumbing.md.
- launchpool: 1 page in the sweep, 2 in room_20261203/scout_crypto_plumbing.md. Its table (line ~14) lists "Pre-listing Launchpool/HODLer short | C09, R271/R272 (candidates.csv:10) | Forward paper. Family RC failed."
- registry/methods.csv:275 M303 (Deribit 30-min TWAP, TESTED; R289 NULL, R296 NULL; SETTLE family rc_p 0.87). Note: M303 was not the cheap OKX test; it is Deribit only.
- registry/methods.csv:269 M297 (post-airdrop supply short, UNTESTED, Partial; R188 NULL, R189 holdout NOT CONFIRMED). Its note cites airdrop-share evidence only from podcasts.
- room_20261203 scout (line ~20): "Airdrop cliff never tested as a category" for M297. Its breadth sweep row 2 already says "Binance dapi geo-blocked (451)".

## 1. OKX expiry futures delivery price
- URL A: https://www.okx.com/help/7054474215309 (Introduction to delivery/exercise rules). Read the page. Quotes: "The platform will calculate settlement prices using the average of the index prices in the last 30 minutes (200ms to record each point) before expiration." Examples: "Based on the time-weighted average of the index price in the last 30 minutes before the expiration". No date shown.
- URL B: https://www.okx.com/en-us/help/expiry-futures. Read the page. Quote: "The delivery price is determined by averaging the price index at each second over the final hour before delivery." Delivery time: "8:00 am UTC, Friday of the week of delivery". Page shows "Updated on Aug 27, 2026". CONFLICT with A (1 h vs 30 min). B looks stale.
- URL C (announcement, via a mirror only, not okx.com): https://okx-api.aperture.finance/ru/help/okx-announcement-on-the-adjustment-to-the-calculation-method-of-delivery. Seen as a search snippet only. Snippet: effective 18 March 2026 (UTC+8), average of index prices over the last 30 minutes, one point every 200 ms, shortened from 1 hour. Not read in full. Needs the okx.com original.
- Perpetual swaps and funding: none of the expiry pages mention perps or funding. Not answered by the pages.
- Daily settlement (separate product): https://www.okx.com/en-gb/help/okx-daily-settlement-mechanism-for-btc-expiry-futures-in-cross-margin-mode (read). Quotes: "Settlement will happen daily at 08:00 am UTC." "The settlement price is calculated by averaging the mark prices from the last hour before settlement." "Note that these updates to settlement are only applicable to cross-margin positions." Launch March 29, 2025; announced Mar 25, 2025. This uses MARK price over 1 h, not the index. Also a fourth OKX page says "averaging the mark prices from the last hour", dated Jun 20, 2022 (expiry-futures page). I did not read a page that says 30 min for the daily one.
- Read the 1-hour sentence and the 30-min sentence as two versions. The March 2026 change is the best-supported current rule (A plus the mirror snippet), but it is not confirmed on okx.com.

## 2. Binance HODLer Airdrops and Launchpool
- HODLer, read: https://www.binance.com/en/support/announcement/introducing-movement-move-on-binance-hodler-airdrops-subscribe-your-bnb-to-simple-earn-8a585286abc547d293e269beeb6b9bf3 (MOVE, "Published on 2024-12-09 08:29"). Quotes: "within 24 hours after the HODLer Airdrops is announced." "the new token will be distributed to users' Spot Wallet 1 hour before trading starts." "The airdrop token will be automatically transferred to each user's Spot Wallet before it lists on Binance Spot." Listing: "Binance will then list MOVE at 2024-12-09 13:00 (UTC)". Tradable or withdrawable immediately: NOT stated on the page.
- Second example, search snippet only (not read): DoubleZero (2Z), Binance Japan announcement, dated 2025-11-27 (https://www.binance.com/en-JP/support/announcement/a3fe2eed77504ed4a98652217b383a80). Snippet says rewards paid in BNB after airdrop tokens are converted. Not read.
- Eligibility, read via the Square post on PENGU (https://www.binance.com/en/square/post/17813639170002, snippet level): minimum 0.1 BNB balance and BNB used as Binance Loans collateral excluded. Rules vary per project.
- Launchpool, read: https://www.binance.com/en/support/faq/94ed108ce89d44ab8602aa3c476dfb04 ("Published on 2020-10-10 02:46", "Updated on 2026-10-02 14:43"). Quotes: "the airdrop tokens will be credited to your Spot Account after the locking period ends." "Airdrop tokens are accumulated hourly. You can claim them to your Spot Account anytime you wish." "All unclaimed tokens, along with the locked tokens in Launchpool, will be automatically transferred to your Spot Account" and "within 90 minutes after the locking period ends." Listing: "Please refer to the listing information on the Announcement page." Tradable or withdrawable immediately: not stated. The FAQ page mixes Launchpool and airdrop text, so the 90-min sentence may describe the airdrop of a specific project. Check the project's own announcement.
- Listing-time convention: the MOVE announcement gives an explicit UTC listing time (13:00 UTC, 4 h after publication). Not a general rule.

## 3. Binance quarterly (USDⓈ-M and COIN-M) settlement
- Read: https://www.binance.com/en/support/faq/delivery-and-settlement-of-quarterly-futures-a3401595e1734084959c61491bc0dbe3 ("Published on 2020-09-09 09:22", "Updated on 2026-01-02 05:00"). Quotes: "The settlement price used for delivery of contracts will be calculated as the average of the price index" / "every second over the last 30 mins (between 07:30 and 08:00 UTC) before delivery, i.e., total 1,800 price index." Expiry: "Quarterly futures contracts deliver/settle at the expiration date, i.e., the last Friday of each calendar quarter" / "at 08:00:00 UTC." No mark price in the computation.
- Older version (snippet, en-TR copy, not read): one-hour window 07:00-08:00 UTC, 3600 readings. The 2020-era FAQ (360033525071, snippet) also gives 07:00-07:59:59 for time to delivery of 1 h or less, and 07:30-07:59:59 for 30 min or less, with mark price = index + 30 s moving-average basis before delivery. Snippet only.
- USDⓈ-M quarterly: the FAQ does not give its own window. Search snippets of contract-announcement posts only. Check https://www.binance.com/en/about-legal/contractspecs-usdsmquarterly (not fetched; the FAQ points there).
- Binance Futures settlement mark price changed 2025-09-18 (Price 2 basis 1 min to 30 s). Snippet only.
- Binance's own pages say trading is closed in the last 10 minutes before delivery (snippet of FAQ, read in the snippet of the same page).

## Forced flow (one paragraph, partly inferred)
Holders of expiring futures who keep the position to delivery must accept the average of 30 spot index readings taken between 07:30 and 08:00 UTC (OKX and Binance; OKX's 1 h wording is the conflict). Hedgers who are short or long the basis (inferred: the cash-and-carry and option dealers from the scout pages) must close or roll in that window, and the index is built from spot trades on the constituent exchanges, so a large unwind is a spot trade at a known clock. The price the expiring contract pays is set by that average, so anyone who can trade the index constituents in the window knows the payoff (inferred). OKX's daily settlement, on mark price over 1 h at 08:00, applies only to cross-margin BTC expiry futures (read), and the pages do not say it touches perpetual funding or mark price. The HODLer and Launchpool flows: recipients receive tokens at a known time and can sell them (inferred). The announced credit window is up to 24 h after announcement and before listing trade opens (MOVE, read), so the first-day sell flow is set by the venue's clock, not by a price. This is the same payer class as M297.

## Cheapest decisive observation (free, keyless, inferred unless noted)
- OKX: the public delivery-history endpoint (inferred: /api/v5/public/delivery-exercise-history, to be checked in the OKX API reference) gives each expiry's settlement price. Compare it with the mean of 1-minute or 200 ms index prints from 07:30 to 08:00 UTC over the 8 expiries before 2026-11-18 that the breadth sweep names. That settles the window (30 min vs 1 h) from data, not from the help pages. Do not use the rule's averaging order as a return rule before that check.
- Binance: the USDⓈ-M quarterly delivery price on the public endpoint (inferred, to check), against the index in the same window. Binance dapi is geo-blocked (451) per the sweep, so use fapi or the public data site if available.
- Airdrop: the Binance announcement catalogue (keyless, per sweep row 1) gives the announcement dates; a listing-time price and the first-day return for each airdrop-listed token is the cheapest test, against M297's R188 comparison.

## Weakest links
1. OKX 1 h vs 30 min conflict: the 30-min version is backed by a mirror snippet of a March 2026 announcement and by a help page; the okx.com 1-hour page is dated Aug 2026 and says 1 h. Unresolved on okx.com.
2. Binance USDⓈ-M quarterly window: not on a read page; the COIN-M FAQ and a search snippet say 30 min.
3. Tradability of airdrop tokens: no page read says it.
4. All quotes are extraction-model output of WebFetch, and a critic should check each against the live page.
5. The DoubleZero (2Z) and PENGU points are snippets, not pages read.

---

## My note (2026-12-09)
- **Not checked by me on the pages.** The quotes are WebFetch extractions by a small model. Nothing here moves money or
  a rule, so they stay leads.
- **What it changes:** the sweep's row 2 conflict (30 minutes against 1 hour on OKX) is not settled by the help pages
  either: OKX shows both. The reader's cheapest observation is the right one, and it is a data check, not a reading:
  OKX's public delivery history against the mean of the index over 07:30-08:00 and over 07:00-08:00 UTC, on the
  expiries before 2026-11-18.
- **Priority:** low. The family's one test on a 30-minute TWAP (M303, Deribit) was NULL twice (R289, R296), and the
  airdrop flow refines M297, whose listing short was NULL (R188) and not confirmed (R189). Both stay in the queue with
  this page as their reading.
