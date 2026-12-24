# R587 `new_shares_v1`: new shares quoted apart until they are registered, bought with cash when they cost less than the share they become (Warsaw)

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-24, before any price, gap or gain of these lines was looked at; a critic and a second program, written from section 3 alone, come before the freeze.
Code `scripts/run_new_shares.py`, tests `tests/test_new_shares.py`. Method M615, register row NEW1 (from RIGHTS1). The owner's subject: price gaps, closed by a date rather than by an opinion ([gap law](../../docs/methods/twin_prices.md)).

## 0. What is already known
- **In the lab: nothing.** `scripts/seen_rounds.py --pages` (2026-12-24, all branches) on interim shares, young shares, temporary shares, paid subscribed, BTA, PDA, junge Aktien, Warsaw, GPW, Poland: no page. "Rights issue": one line of [scout_small_capital.md](../../docs/reviews/room_20261222/scout_small_capital.md); "when-issued": two scouts' lists, no test.
- **In the field: no study found** of these lines against the ordinary share (searches in Polish, Swedish, English and German; a scout found none among Swedish theses). The nearest: Owen Lamont and Richard Thaler 2003 ([abstract](https://econpapers.repec.org/RePEc:ucp:jpolec:v:111:y:2003:i:2:p:227-268)), a parent worth less than the Palm shares it was about to hand out: the dear side was the wrong one, "expensive or impossible to sell short"; Massimo Massa, Theo Vermaelen, Moqi Xu 2013
  ([8,238 rights issues](https://www.fmg.ac.uk/sites/default/files/publications/DP727.pdf)): the right is under its lowest possible price on 17% of days, and after costs a gain is left on 5% of days without a short sale.
- **What the lab's own gaps say.** On twin shares the buyer with cash kept little: part of each gap closed by the dear share falling (L142, L146). So the number read here is what someone gets who has only cash, not the width of the gap.
- **Seen before this page:** names, dates, numbers of sessions and of security numbers, the unit of the turnover, sizes of the moves of the ordinary share without their sign, numbers of calls (section 6). No gap's average, no gain, no sign.

## 1. Question, mechanism, worth
- **Question.** When new shares close 3% or more under the ordinary share they will become, does someone who buys them with cash and sells the ordinary share after the conversion gain more than the market, after costs?
- **The mechanism, from its records.** The Polish law ([Act on trading in financial instruments, article 3 point 29](https://eli.gov.pl/eli/DU/2024/722/ogl/pol/pdf)): the *prawo do akcji* is a security that gives the right to receive shares of a new issue; it is born with their allotment and dies when they are registered in the depository, or when the court's refusal to register the increase is final.
  The exchange names the last day of the line a few days before: resolution of 16 November 2016 for 21 November, shares quoted as ordinary ones from the 22nd ([PlayWay](https://gameindustrylibrary.com/documents/raport-bie-cy-nr-18-2016-wprowadzenie-do-obrotu-gie-dowego-akcji-serii-i-oraz-wyznaczenie-ostatniego)); of [27 August 2021](https://www.gpw.pl/pub/GPW/uchwaly/2021/843_2021.pdf) for the 30th;
  of [6 November 2023](https://www.gpw.pl/pub/GPW/uchwaly/2023/1193_2023.pdf) for the 8th; of [25 June 2026](https://www.money.pl/gielda/komunikaty/7302009513817153.html) for the 26th. One to three sessions of notice in every case read; before 2016, assumed.
- **Who pays (assumed):** subscribers who want their money back now rather than in a month. **Who should close it:** a holder of the ordinary share who sells it and buys the new one; nobody else, because the share of a small company cannot be borrowed.
- **What can make the gap fair:** the ordinary share is the wrong price, not the new one: the day all the new shares become sellable, it falls to them. Then a holder gains by swapping and a buyer with cash gains nothing. Also: the wait, a refused registration (the issuer gives back the issue price), a dividend the new shares do not get.
- **Size (assumed):** gaps of 3 to 10%; if the ordinary share does not fall, +4% a call after costs; if it falls by half of the gap, +1%.
- **Worth (assumed).** Warsaw has one to five such lines a year today; Sweden has the same thing (*betald tecknad aktie*, 22 of them in Interactive Brokers' public list of what its clients can trade, read 2026-12-24) on 100 to 200 rights issues a year ([Placera](https://www.placera.se/nyheter/emissionsboomen-21-miljarder-hittills-i-ar-2026-08-28): 102 from January to August 2026). At 400 € a place, 60 calls a year and +3%: 720 € a year; at +1%, 240 €.
- **Why this one now** (P: near the record of the lab's event tests, 7%, lifted because the closing date is a rule and not a habit):

| Work | P | € a year if true | hours | P × € ÷ hours |
|---|---|---|---|---|
| **This read** | 0.17 | 240 to 720 | 4 | 10 to 30 |
| RIGHTS1, the last days of a right | 0.07 | 100 | no issue terms before 2014 | none |
| TWIN7, a holding company against what it owns | 0.10 | 60 | 8 | 1 |
| FUND2, listed funds under their value | 0.10 | 60 | no lawful prices | none |

## 2. Data
- The exchange's own archive ([gpw.pl](https://www.gpw.pl/archiwum-notowan)), fetched 2026-12-24, one file a line with its whole life: day, security number, open, high, low, close, change against the reference price, shares traded, trades, turnover. Rows after 2026-09-30 are dropped before anything else. Private copy in the ignored folder `data/gpw_new_shares/`; no price is committed.
- 410 lines of new shares, 534 security numbers: 281 are first listings or older than the lists, 253 had an ordinary share quoted before; 246 of these begin in 2002 or after. **Their ordinary shares are found by the issuer, not by the name:** the first seven characters of a Polish security number are the issuer's, and the exchange's list of all shares, read on the 20th session before each event and on the first one after it (names and numbers only), gives the names that issuer's share had; its rows under all of them are joined, one a day, under the line's own name.
  Without a share of the issuer 20 sessions before, it is a first listing: left out. (By name alone, six shares seemed to die on the day of the conversion: they had changed their name.)
- Files cut short by the server were found by their own sector table and fetched again.
- **Unit, measured without looking at the gap:** turnover is in thousands of zlotys; 1,000 × turnover ÷ shares is twice the day's middle price every year to 2010 and once from 2011. The index is the WIG, dividends included.

## 3. The rule in full
Files: `new`, `ordinary`, `index` (columns line, day, name, isin, open, high, low, close, change, volume, trades, turnover), without any row after 2026-09-30. Where these words and the code differ, the code holds.
A **session** of a share is any row of the file, traded or not. A share **trades** on a day when its volume and its turnover are above zero. The **exchange's calendar** is the days of the index WIG.
1. **Pair.** The `line` of the new shares without its ending `-PDA` (and any capital letters or digits after it) is the `line` of their ordinary share. No such line: left out.
2. **Event.** All the sessions of one security number (`isin`) on one line, whatever holes there are. Kept if its first session is on 2002-01-01 or after (until 2001 the file has no low and no high), its last on 2026-09-20 or before, and the ordinary share has at least 20 sessions strictly before its first one.
3. **Value** of a row = 1,000 × turnover, halved when its day is before 2011-01-01 (both shares, the 10,000 of point 4 included). **Average price** = value ÷ volume, brought back to the day's low or high when it is outside.
4. **Signal**, on a session of the event other than the first: the new share and the ordinary one both have a volume above zero that day, the value of the new share is 10,000 zlotys or more, and the gap = close of the ordinary share ÷ close of the new one − 1 (the `gap_bp` of the list of calls, in bp) is between 3% and 50%, both included.
5. **Purchase:** at the average price of the first session on which the new share trades, among the next three sessions of the event. If there is none, the signal is passed over and the next session is looked at.
6. **Two versions, one call an event at most.** EARLY takes the first signal that leads to a purchase. LATE looks only at the last session but one of the event and buys on the last, its end being known by then; it needs three sessions at least, the last being the exchange's next session after the last but one.
7. **Sale:** at the average price of the first session after the event's last one on which the ordinary share trades, however late. If it never trades again, the share bought is worth nothing: gain = −10,000 − the index from the purchase to the last day of its file − 170.
8. **Splits.** For each two sessions x, y in a row of the ordinary share, with y after the purchase day and not after the sale day (x may be before the purchase): f = close of x × (1 + change of y ÷ 100) ÷ close of y. When f is 1.5 or more, or 1/1.5 or less, the shares held are multiplied by f. Dividends and rights are not added: the holder of a new share may not get them.
9. **Gain** of a call, in bp = 10,000 × (sale price × shares held for one ÷ purchase price − 1) − 10,000 × (WIG close on the sale day ÷ WIG close on the purchase day − 1) − 170.

## 4. The numbers and the words
- For each version: the mean gain of its calls. Error: the calls bought in one month are one piece; root of (sum over the G months of the squared sums of (gain − mean) × G ÷ (G − 1)) ÷ number of calls. t = mean ÷ error.
- **PAYS:** t of 2.24 or more (two numbers are read; 5% shared), and the mean without the three calls of highest gain above zero; if not above zero, PAYS, BUT BY THREE CALLS. **LOSES:** t of −2.24 or less. **UNDECIDED:** the rest.
- Told beside, without a word: the gain with the market left in; the gap on the day of purchase, average price against average price, less two orders (what a holder gains by swapping); the ordinary share's own move above the market from purchase to sale (with the gap, it makes the gain: it says who closed the gap); costs doubled; bought at the high and sold at the low;
  sold 3 and 5 traded sessions later (or at the last one there is); bought from 1, 5 and 10%; four stretches of years; every call in `results/calls.csv` (gains only, no price).
- **The ordinary share closed the gap** is said when its own move is negative by half of the mean gap or more.

## 5. Costs
85 bp an order: 5 zlotys at least at Interactive Brokers ([prices](https://www.interactivebrokers.ie/en/pricing/commissions-stocks.php)) on 400 € and the exchange's part, 35 bp; half a spread, 50 bp, on top of an average price that already holds buyers and sellers. The real spread of these lines is not in the file.

## 6. Counts, power, forecast (`count`, run before the freeze)
| | EARLY | LATE |
|---|---:|---:|
| Calls (`results/count.txt`), of 246 events of 179 companies, 2002 to 2026 | 139, in 82 months | 34, in 27 months |
| Of which 2006 to 2008 / 2011 to 2026 | 77 / 36 | 21 / 5 |
| How far the ordinary share ends from the market between a purchase and the sale, every event, without its sign | 1,704 bp (root of the mean square), middle 712 | 445 bp, middle 164 |
| Error to expect | 142 to 162 bp | 68 to 73 bp |
| Chance of PAYS at a true gain of 0 / +100 / +200 / +300 / +400 bp | 1% / 6% / 19% / 40% / 65% | 1% / 22% / 68% / 91% / 99% |

- Every event has a row for each session of the exchange, no security number has a hole of more than 30 days, no ordinary share dies after the conversion, no split falls inside an event: points 7 and 8 of the rule meet no case. The sale comes at the exchange's next session in 243 of the 246 events. On 24% of their sessions the new shares do not trade.
- The chances come from the real dates of purchase and the real sizes above, signs drawn at random, with none or a fifth of the variance shared by the calls of one month, through the runner's own `score`.
- **EARLY can only see a large gain; LATE decides.** A gap of 5% wholly kept (+330 after costs) would show in LATE nine times in ten and in EARLY one time in two; half of it kept (+80), in LATE one time in five.
- **Forecasts** (ledger F682 to F685): EARLY PAYS 0.12; LATE PAYS 0.22 (above the 7% of the lab's event tests because the end of the gap is a rule and the date is known); LATE's mean at +100 bp or more 0.42; in EARLY the ordinary share closed the gap (section 4) 0.50.

## 7. It failed because… (written before the read)
1. The ordinary share fell to the new one on the day of the conversion: the gap was the ordinary share's mistake. The likeliest; the split of the gain shows it.
2. A month in a small share after an issue moves by far more than the gap: EARLY cannot tell. LATE is there for that.
3. The gap is under 3% as soon as the line trades enough: few calls.
4. A few calls carry it, on shares worth a few groszy where one step of price is several percent.
5. The closes of the two lines are not of the same minute: part of the gap is not there the next day. The purchase at the next session's average, not at the close, guards against it.

## 8. What could make a good number wrong
- Refused registrations: none can be seen in the prices; the rule would sell a share the buyer never received. A line stopped for that reason, or suspended, had no last day announced.
- The new shares reach the account one or more days after the conversion: see the sale 3 and 5 sessions later.
- A new share with a smaller dividend, or a line converted into another class: the 50% limit stops the worst only.
- Buying 400 € a day where 10,000 zlotys trade is a sixth of the day.

## 9. After the read
- PAYS: the same rule written for Sweden, on paper, from a date to come; before it, a lawful source of prices and a broker that takes the order. No money.
- UNDECIDED: Sweden on paper only if LATE's mean is +100 bp or more, and still so without its three best calls. LOSES: closed for a buyer with cash in Warsaw; Sweden, which this read does not measure, stays open at a lower place, lower still if the ordinary share closed the gap.
