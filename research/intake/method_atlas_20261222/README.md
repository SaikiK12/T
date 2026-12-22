# Method atlas, mathematical schools: received sources (2026-12-22, unit ATLAS-M)

[Intake index](../README.md) · [Review](../../../docs/reviews/method_atlas_math_20261222.md) ·
[Catalog rows](../source_catalog_method_atlas_20261222.csv) · [Checks](../../../scripts/atlas_checks.py)

One card per source actually read, from `templates/research_card.md`. Each card gives the URL, the PDF's sha256,
the exact pages read and the pages not read. Text was extracted with `pypdf` in the unit's own environment
(`/projects/sandbox/venvs/ATLAS-M`, not the shared `.venv`) and read page by page. No login, paywall or mirror of
uncertain status was used. Two copies are course-page copies of published articles (SRC1222-M06, SRC1222-M15); the
cards say so.

These are inputs, not results: no card shows that a method earns money. The live queue is
`registry/methods.csv` (new rows M1200-M1208); duplicates are in `registry/methods_aliases.csv` (rec_id `MA22-*`).

## Cards by school
| School | Cards |
|---|---|
| 1. Changing parameters | [M01 Adams-MacKay](SRC1222-M01.md), [M02 Hamilton](SRC1222-M02.md), [M03 Raftery-Kárný-Ettler](SRC1222-M03.md), [M04 Catania-Nonejad](SRC1222-M04.md), [M05 Corsi](SRC1222-M05.md) |
| 2. Online learning | [M07 Hazan](SRC1222-M07.md), [M08 Li-Hoi](SRC1222-M08.md), [M09 Russo et al.](SRC1222-M09.md), [M10 Lattimore-Szepesvári](SRC1222-M10.md), [M11 Dekel et al.](SRC1222-M11.md) (abstract) |
| 3. Control with costs | [M12 Gârleanu-Pedersen](SRC1222-M12.md), [M13 Gerhold et al.](SRC1222-M13.md), [M14 Leung-Li](SRC1222-M14.md), [M15 MacLean-Thorp-Ziemba](SRC1222-M15.md) |
| 4. Reinforcement learning | [M16 Sutton-Barto](SRC1222-M16.md), [M17 Moody-Saffell](SRC1222-M17.md), [M18 Spooner et al.](SRC1222-M18.md), [M19 Ning-Lin-Jaimungal](SRC1222-M19.md), [M20 Henderson et al.](SRC1222-M20.md) (abstract) |
| 5. Learning under drift | [M21 Gibbs-Candès](SRC1222-M21.md), [M22 Lu et al.](SRC1222-M22.md), [M23 Sugiyama et al.](SRC1222-M23.md) (abstract), [M24 Aiolfi-Capistrán-Timmermann](SRC1222-M24.md) |
| 6. Tails and risk | [M06 McNeil-Frey](SRC1222-M06.md), [M25 Nolde-Ziegel](SRC1222-M25.md) |

Earlier reads that this bundle uses without re-reading: Avellaneda-Stoikov (full) and Busseti-Ryu-Boyd (§1-2, 4-5),
in [library_20261119](../library_20261119/); Lattimore-Szepesvári §6.1, §7.1, §16.1 and Sutton-Barto §1.4, §11.3, §13.

## Tried and not read
| Source | What happened |
|---|---|
| Gârleanu & Pedersen, NBER w15205 PDF | HTTP 403; the March 2012 author copy was read instead (SRC1222-M12) |
| Engle (2001), GARCH 101, JEP (pubs.aeaweb.org) | HTTP 403 (bot challenge) |
| Moody & Saffell (2001), IEEE TNN, UCSD copy | HTTP 403; the 1998 NeurIPS paper was read instead (SRC1222-M17) |
| Cover (1991), Universal portfolios, Stanford copy | PDF is a scan with no text layer; not read |
| McNeil & Frey (2000), SFU copy | text layer unreadable (Type 3 fonts); the Washington copy was read (SRC1222-M06) |
| Sutton & Barto, first-edition HTML pages | certificate error over HTTPS; the 2nd-edition PDF was read |
| Durbin-Koopman, Harvey, Kim-Nelson, Cesa-Bianchi-Lugosi, Cartea-Jaimungal-Penalva | books not free; not read |
| Hamilton (1989), Davis-Norman, Muthuraman-Kumar, Grossman-Zhou, Koop-Korobilis, Gama et al. (2014) | not free or not fetched; not read |
| Almgren-Chriss, López de Prado (SSRN) | 403 in the 2026-11-19 reading; not retried |
