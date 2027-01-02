# PREREG: `token_premium_v1` (R1431). Holding share tokens over the week-end, when nobody can make new ones

- **Registry id:** R1431. **Family:** settle. **Method:** M652 (parents M644, M609; rounds R1422, R547).
- **Written:** 2026-12-28 (UTC), before any token price of the eight week-ends asked was opened. Read once. Never edited after the freeze.

**What it is for.** Robinhood's share tokens can be created only from Monday 02:00 to Saturday 02:00, Paris time, but they are bought and sold on the chain all week-end ([issuer's page](https://docs.robinhood.com/chain/stock-tokens/)). When buyers rush in, nobody can add any: the price leaves the share. Someone who already holds the tokens, hedged by a short contract on trade.xyz, can sell at that price and buy back on Monday. If it is all true: 0.7 to 2 euros a day on 2,000, from January, through a wallet; France is named among the countries of the public offer in the tokens' own terms ([Apple's, page of additional information](https://cdn.robinhood.com/assets/robinhood/legal/rhj_final_terms_for_tokenised_debt_securities_linked_to_apple.pdf)). It is a bet with small costs and rare large gains.

**What the lab knew.** Register row W1 (November) asked for a price source and French access: both are now found. R547 looked for the same gap between Kraken's and trade.xyz's contracts and failed: a contract can always be made, a token cannot. **One thing already said about the weeks asked:** a page read in December quotes a study of 31 October 2026, where eleven tokens' week-end averages stood between −0.22% and +2.29% of Friday's close, the shares' own move included.

## Why it could pay, and why not
**Who pays:** whoever wants the token on a Saturday, at any price. **Who is kept out:** everybody without tokens; only one firm may create them, and not at week-ends. **Why not:** market makers learn, and create more on Friday evening; the crowd of August may never come back; a premium lasts minutes.

## The rule
**Every price is one that somebody really got.** For each token and each hour, all its dollar pools together: dollars received by those who sold ÷ tokens they gave, dollars given by those who bought ÷ tokens they received, fees and pushes inside, over the contract's price in the middle of that hour. An hour with less than 1,000 dollars on a side has no price on that side. (A first version used the price each pool showed. The critic found that it sold into pools nobody could trade with: an empty pool keeps its last price for ever.)
- **Held:** the same amount of every token that has a contract among R462's 76 and that people bought for 10,000 dollars or more from Friday 12:00 to 24:00 UTC, with a purchase price in three of those hours at least; about 50 to 100 dollars each. The contract is sold short against each.
- **Cost of a token:** the median of those hourly purchase prices. **The bar:** 300 bp over it.
- **First half** sold in the first hour of the closure whose sellers got the bar or more, right after an hour whose sellers also did. **Second half** sold on Sunday from 22:00 to 23:00 on the same two conditions. An order on the chain carries its lowest price, so an hour under the bar sells nothing.
- **Everything is bought back** at the first hour from Monday 03:00 to 04:00 UTC with real buyers, once tokens can be made again; without any, at Friday's cost and 1% more. 15 bp for closing the hedge and opening it again.
- A token whose price moved by a fifth against its contract from Friday to Monday was split, not wanted: left out and named.
- **Not counted:** what the short contract receives or pays, the network's fees (cents), what the money earns meanwhile. Pools whose price a program can change are left out.

## The answer
One number a week-end: gains of the halves sold ÷ (2 × tokens held), bp per dollar held, zero without a sale, on the **eight week-ends from 19 September to 8 November 2026**.
- **PAYS:** mean 25 bp or more (0.54 euro a day with 1,500 euros in tokens), two week-ends or more over zero, and 5 bp or more without the best one. **GONE:** mean under 5 bp. **ONE WEEK-END:** 5 or more, all from one. **THIN:** anything else.
Printed with no word: each week-end, each sale, the mean without the best, the worst.

## What the learning week-ends say ([output](results/design.txt))
Ten week-ends, 11 July to 13 September 2026, 4 to 39 tokens held: **+33.9 bp a week-end per dollar held** (0.73 euro a day with 1,500 euros in tokens; cash 0.24), four week-ends over zero, none under, +4.8 without the best. **One week-end, 29 August, makes 87%:** five tokens sold (MSTR, NFLX, HIMS, GME, RDDT), +295 bp; in its best hour MSTR's sellers got 2.6 times the share's price, while 109 million dollars changed hands in the pools. The other three are one token each: MSTR in July, RIVN and RKLB in September. Before the end of August: one sale in seven week-ends; since: seven in three. A second program, written from this page alone by someone who had not seen the first, finds the same sales to the basis point.

**Tries on the learning week-ends:** fourteen: buying the discount at five sizes (a few dollars a week-end at best: left), selling over 50, 100, 150, 200, 300 and 500 bp at once and an hour late, this rule on the pools' own prices (+140 on 25 July, false), and this rule. The halves were chosen after seeing one crowd: a premium must end on Monday, nobody knows its top, so half goes early and half at the end.

## Power and forecast
Eight week-ends cannot measure a rare event; they can say whether August came back. If a crowd like August's comes with chance q a week-end and pays G per dollar held, the mean passes 25 bp with two such week-ends of eight, or with one and a smaller one. If each week-end had 1 chance in 10 of such a crowd, two or more would come in eight with 19%; 2 in 10, 50%; none at all, 43% and 17%.
The base rate of the family is 43%, of ideas never tested here nearer 15%. Against: the study of 31 October saw nothing above 2.3%, and makers had a month to learn. **P(PAYS) = 0.14, P(GONE) = 0.60.**

## It failed because (written before)
1. August was one crowd on one new chain. 2. Makers now fill their shelves on Friday. 3. The pools emptied: the price is there, the dollars are not. 4. The gain is the best of thirty tokens at one hour, a wick no seller would have caught. 5. The token's own terms (a dividend, a split) moved it, not a crowd.

## What each word changes
- **PAYS:** the same rule goes on paper from January on every token, with the payments of the short contract and real quotes; a second program checks that the dollars were there. **THIN or ONE WEEK-END:** a watch once a month on the size of week-end premiums, nothing more. **GONE:** the register says so and the row is closed.
No stake from this page.
