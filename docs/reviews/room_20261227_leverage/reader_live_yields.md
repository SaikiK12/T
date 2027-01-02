# Reader: live cards and open books — net vs cash (extract only)

**Question:** Which books in `docs/STRATEGY_BOOK.md` / `docs/STATUS.md` claim net above cash, at what leverage? No ranking; quotes only.

**Seen rounds (euro/day hits skimmed):** `yield_lanes_c.md` and weekend pool calc files match the strategy book figures below; no extra live cards added.

## Cash hurdle (copy)

| Source | Quote |
|--------|--------|
| `docs/reviews/yields_20261203.md:10-11` | « **1.21 bp a day, 0.24 €** » (3-month bill 4.42%, FRED DGS3MO 2026-12-18). |
| `docs/reviews/yields_20261203.md:8-9` | Earlier bar on same page: « **1.13 bp a day, 0.23 € a day on 2,000 €** » (4.13%/yr). |
| `docs/STATUS.md:189-190` | « Le cash paie **1,21 pb par jour, soit 0,24 € sur 2 000 €** ». |

Throughout the book, weekend rows use « cash **0,24 €** » (`STRATEGY_BOOK.md:122`, etc.).

## Rows (live card or open book)

| Name (id) | €/day on 2 000 € (bp/day if given) | Leverage / gross | Window | path:line + quote | Weakest link (page) |
|-----------|-----------------------------------|------------------|--------|-------------------|---------------------|
| **A1** Kraken + HL carry (R508 hist.; R509/R510 papier) | **3,97 pb / 0,79 €** net 30 j (R510); tableau yields **5,68 bp / 1,14 €** at ~3× cost; attendu **~1,8 pb (0,36 €)** forward (`FINDINGS` cité fiche) | Règle **levier 1** (jambes = 100 % capital); mise 1 **levier 1** (STATUS « toujours 1 »); yields row **3×** leg-side cost; pire jour **−71 bp à 1,5×** stake | Échantillon 343 j ; R510 lecture 20-11→19-12 **PASS** (« pas aveugle »); décision **R509** ~17-02-2027 | `STRATEGY_BOOK.md:74-78` « **+24,28 %/an à 1x** » ; `STATUS.md:218-221` « **3,97 pb par jour net, soit 0,79 €** » ; `yields_20261203.md:25-26` « **5.68 bp** … **1.14 €** » | `STRATEGY_BOOK.md:82` un an Kraken ; usure ; ADL / retrait contrat |
| **Quatre dimanches** pool (B3+B4+B6+B7 ; somme R1411 partielle) | **~1,8 €** (err. 0,7) semaines « lectures uniques » ; **1,3 €** si actions seulement week-ends jamais lus ailleurs | B3 : **2,6×** capital, marge isolée **levier 5** ; B4 : paires **5×** la somme ; B6 : **2 000 €** ou **4 000 €** positions ; B7 : **une fois le capital** | Semaines passées des lectures figées ; **« Rien n'est encore prouvé vers l'avant »** | `STATUS.md:29` « **environ 1,8 € par jour** » ; `STRATEGY_BOOK.md:122-125` même chiffres + règle-choix **2,32 €** (juin–nov.) | `STRATEGY_BOOK.md:125` « **Rien n'est encore prouvé vers l'avant** » |
| **B3** trade.xyz équilibré (R1416 ; R530→) | **1,87 €** mai–sept. 2026 (règle choisie) ; **0,82 €** hiver (R1400) ; attendre **~moitié** du premier | **2,6 fois le capital** ; **levier 5** par position (`STRATEGY_BOOK.md:153`) | **In sample** (mois qui ont choisi la règle) ; papier **R1416** depuis 11-12 | `STATUS.md:77-78` « **1,87 €** … **0,82 €** » ; `STRATEGY_BOOK.md:142` « **1,87 €** … **0,82 €** » | `STRATEGY_BOOK.md:148` Bruce ATS / Robinhood ; `STATUS.md:77` fragile 4 h plus tôt l'hiver |
| **B4** jumeaux (R1404 papier) | **0,54 €** (err. 0,80) ; cash 0,24 € | Positions **5× la somme** (10 000 € sur 2 000 €) | 26 week-ends **jamais lus** ; forward **R1404** 2027 | `STATUS.md:73-74` « **0,54 €** » ; `STRATEGY_BOOK.md:160` idem | `STRATEGY_BOOK.md:160` choix des 4 paires **après** lecture ; accès France à vérifier |
| **B6** fonds vs action week-end (R1408 papier) | **0,35 €** (2 000 € positions) ; **0,53 €** (4 000 €) | **2 000 €** ou **4 000 €** de positions totales | 22 week-ends jamais vus (MEXC) ; **R1408** forward | `STATUS.md:67-68` ; `STRATEGY_BOOK.md:175` | `STRATEGY_BOOK.md:179` MEXC / résidents français |
| **B7** cuivre week-end (R1418 papier) | **1,27 €** (30 sem. vues) ; **1,04 €** (err. 1,1) 13 non lues | **Une fois le capital** (2 000 $) | Vues = choix parmi 14 contrats ; **indécis** ; forward **R1418** | `STATUS.md:31-33` « **1,27** … **1,04** » ; `STRATEGY_BOOK.md:185` | `STRATEGY_BOOK.md:188-192` deux paris font tout ; Chicago week-end cuivre |
| **POOL4** quatre livres (R599) | **2,17 €** / **10,8 pb** (KRK+HL carry in mix) ; STATUS aussi **1,59 €** (coûts « aujourd'hui ») ; sans meilleur mois **1,12 €** | Parts **50 % / 23 % / 52 % / 69 %** → **1,94×** le capital (`STRATEGY_BOOK.md:348-349`) | Semaines **déjà lues** ; **figé scellé** ; looks **2027-07-05**, **2028-04-05** | `STRATEGY_BOOK.md:350` « **10,8 pb par jour, 2,17 €** » ; `STATUS.md:81-82` « **1,59 €** … **0,72 €** coûts ordinaires » ; `open_questions.md:323` « **+9.6 bp a day** since December 2025 » | `STRATEGY_BOOK.md:356` « **Ce que ce n'est pas : une preuve** » ; marge / ~4 000 € options |
| **POOL5** week-end trio (R1411) | **0,74 €** si moitié tailles récentes vraie | **5× le capital** sur jambes (implicite POOL5 registre) | Figé ; après **R1416** juin/août 2027 | `STATUS.md:53-55` « **0,74 € par jour** » | Chance écrite **27 %** ; attend R1416 |
| **J** vente assurance semaine (R593 papier) | **1,64 €** (2 000 € monnaies) ; **0,98 €** BTC+ETH | **1 € monnaies / € capital** max (`STRATEGY_BOOK.md:331`) | R592 **hors** fenêtre choix ; papier **scellé** | `STRATEGY_BOOK.md:333-335` | `STRATEGY_BOOK.md:338` XRP 88 % ; garantie deux plateformes |
| **E** tendance BTC/ETH (R574 papier) | **0 à 0,51 €** attendu (2,6 pb hist. depuis 2022) | ~**17 %** capital moy. ; plafond **½ capital** réel | Papier 24-12 ; lectures 2027 | `STRATEGY_BOOK.md:217-218` | `STRATEGY_BOOK.md:220-221` retard / hebdo tue l'edge |
| **VOLWEEK1** (R595 ; R597 frozen) | **+3,51 €** après frais (contrats 2 000 €) | « **jamais plus d'une fois la mise** » si indice +68 % | 129 sem. **jamais ouvertes** ; moitié samedi–lundi **figée** forward | `STATUS.md:93-94` | Coût carnet ; `STATUS.md:89` moitié choisie **après** lecture |
| **F** primes bienvenue (BONUS1/2) | **0,69–1,29 €** (252–471 €/an) | Pas de levier (montant fixe) | Première année ; pas trading | `STRATEGY_BOOK.md:230-232` ; `STATUS.md:180` | Une fois ; Bitpanda **31-12-2026** |
| **G** PEA monde (EURO1) | **0,30 €** au-dessus cash euro (**1,48 bp**) | Allocation 20–100 % fonds (reste cash) | **1999–2026-09** mesuré | `STRATEGY_BOOK.md:265` | `STRATEGY_BOOK.md:275` 27 ans ; 5 ans PEA |

**Note:** Several STATUS bullets (R595 vol week, B5 nuits Séoul **1,98 €** in-sample, portage 4-plateformes **0,69 €**) claim > cash on **seen** windows with « pas de mise » / forward pending; included when explicitly in STATUS or STRATEGY_BOOK tables above.

## Books claiming net **above** 0,24 €/day (page statements only)

A1 (multiple leverage rows), four-Sunday sum, B3, B7, POOL4, J, VOLWEEK1, F (prudent line still > cash), G, plus POOL5/B4/B6 above cash at stated sizing.

**Below cash or not net on page:** A4 OOS 0,04 € (`yields_20261203.md:31`); A2 forward −0,11 pb (`STRATEGY_BOOK.md:91`); live funding-only STATUS 27-12 **0,05–0,87 € avant frais, pas un net** (`STATUS.md:15-16`).