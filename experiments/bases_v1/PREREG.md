# PREREG: `bases_v1` (R1443). Does a rule that rests on several bases go on winning more often?

- **Registry id:** R1443. **Family:** infra. **Method:** M663 (parents M601, M662; rounds R576, R580, R1442, R945).
- **Written:** 2026-12-30 (UTC). Read once. Never edited after the freeze.

**The owner's words (30 December):** « c'est pas parce qu'on connaît des règles qui gagne que forcément ils vont gagner. Par la suite c'est des prédictions… la confiance se construit sur plusieurs bases qui sont puissantes… on a énormément de data dans ce ripo, des data de partout qui sont nuls, qui sont vraies ». In the lab's language: the chance that a rule wins on days never read, given how many separate reasons there were to believe in it before the read. Nobody here has measured it on our own pages, failures included.

**What it is for.** The chance written beside a test decides which test is run and which lead waits. If the count of bases tells, the chance comes from it and the weak leads are not opened.

## What the lab already has
R580: the strategies with the best record in their first years kept +0.15 of yearly Sharpe outside America, and those confirmed in another market +0.13. R576: the same on America. R1442: the best past pair is not better than the best alone. Self-review 7: the forecasts we wrote were roughly calibrated. Not measured: several bases together against the best single one, and any of it on our own tests.

## A. Published strategies outside America
Returns of 153 strategies in six blocks of countries (Global Factor Data, before costs), ten starts from 1991 to 2018, three years apart, 73 to 153 strategies in a block (57 block-starts have them); 60 months known, 36 months after. **R580 and R1442 have already read these returns for other questions: nothing here is a fresh market.** America serves only as an "elsewhere".
- Three bases for each strategy: the t of its 60 months here (`own`); the t of the months before them here, if 36 or more (`before`); the t of the same 60 months in the mean of the other blocks (`elsewhere`). `several` = their sum over the root of their number.
- **Measure:** yearly Sharpe afterwards of the third with the best `several`, less that of the third with the best `own`; mean of the blocks, then t over the starts. **t of 2.5 or more: SEVERAL BEAT ONE; −2.5 or less: ONE BEATS SEVERAL; else UNDECIDED.** (Starts three years apart do not share a month afterwards.)
- America, already read ([output](results/learn.txt)): `own` and `before` together 0.98 against 0.89 for `own`, +0.09 (t 2.6); all strategies 0.63.

## B and C. Our own tests, those that failed included
- **99 tests** whose first number was read on data the page had not used, with a t in `registry/headline_t.csv`; 39 groups (same family and same week).
- **Seven yes/no questions** ([their text](questions.md)) answered from the page as it was before the read, by two readers (small models) who saw neither the result nor the lab's registers; 20 pages were read by both: 96% of the answers agree ([counts](results/tables.txt)). Outside the rule's own gains: who pays and why (`payer`), the source of that mechanism (`record`), another market (`elsewhere`). Inside: an earlier result (`seen`), a gain thick beside its cost (`thick`), no choice among settings (`plain`), the last months positive (`lately`).
- **B:** rank link between the number of yes and the t read. **C:** rank link between the number of outside yes and the t, at an equal number of inside yes. Bounds: 5% and 95% of 2,000 draws of the 39 groups. **Both above zero: THE COUNT TELLS / OUTSIDE BASES ADD; both under: MISLEADS; else UNDECIDED.**
- **I wrote the seven questions knowing how most of these tests ended.** A yes on B or C is therefore a description, not a proof. The proof can only come from the 35 lanes still running: `results/live.csv` gives each a chance (a logistic curve on the count, four made-up pages added at the ends to keep it tame), scored when they are read (mean squared error of the chance, against the plain share given to all).
- **Families are mixed.** Carry has a named payer, a source and long tests with a large t; drawing the groups again does not remove that. So a yes on B or C may only tell families apart. Four of the 99 t's are the best of several, and are kept.

## Power ([output](results/power.txt))
With the real answers and groups and 30% of the luck shared inside a group: no link, a wrong word in 10% of cases for B and 6% for C; a true link of 0.2 is seen 47% and 45% of the time, 0.3 79% and 76%.

## Forecast
A: SEVERAL BEAT ONE 0.40, ONE BEATS SEVERAL 0.02. B: TELLS 0.52, MISLEADS 0.02. C: ADD 0.35, MISLEAD 0.03. The critic: 0.35 and 0.02; 0.60 and 0.01; 0.40 and 0.02.

## It says nothing because (written before)
1. The t of a test depends as much on its length and its family as on its truth. 2. The readers mark what a page says, and a page that says more was written later, when the lab chose better. 3. Seven questions of mine are not the only bases. 4. In A the best `own` already contains most of what the others know.

## What each word changes
- **THE COUNT TELLS:** a new page writes its seven answers and the curve's chance beside its own; no lead is dropped for it before the live lanes have been scored. **UNDECIDED or MISLEADS:** no rule changes. **OUTSIDE BASES ADD:** at an equal past, the lead with a named payer read at its source is looked at first; same limit.
- **SEVERAL BEAT ONE:** row 11 of [the rulebook](../../docs/methods/decision_rules.md) takes the sum. No stake depends on this page.
