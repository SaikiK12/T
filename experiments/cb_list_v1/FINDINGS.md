# FINDINGS: `cb_list_v1` (R1460). Fading a Coinbase spot listing on the Binance perp loses after costs

**Verdict: LOSES** by the frozen rule. Mean net at 1x is **−1.26% an event** (Student t −0.81, n 145). Costs at 3x: −1.74%. Without the three best events: −2.22%.

- **Registry:** R1460, 1 trial. The frozen page still declares R1455 and M675; those ids are PR #219's. Reassignment: [REGISTRY_REASSIGNMENT.json](REGISTRY_REASSIGNMENT.json). The R1455 registry row stays, because `registry/rounds.csv` is append-only; R1460 is the registered id. PREREG sha `ecd5f5fc…cd87`, frozen before any event return. Not provable by git: PREREG and results in the same commit ea06e0ae2.
- **Reproduce:** `python scripts/run_cb_list.py fetch` then `python scripts/run_cb_list.py read`. One read, 2027-01-02.
- **Sidecar:** `freeze_lane.py` first wrote `digest  PREREG.md`; the frozen runner calls `lab.prereg.verify()`, which wants the digest alone. The sidecar was rewritten to the digest only. The PREREG hash did not change.

## What was already tested, and dropped
| Idea | Lab record | Outcome |
|---|---|---|
| Binance new-perp listing fade, 14 d | R188, R189 | NULL |
| Every Binance announcement type | R271 | NULL |
| Delisting-notice short | R267; spot variant forward R268 | NULL on the primary |
| Unlock short, price drift | R265, R1412 forward | in-sample then forward; not reopened |
| Unlock funding as a cost of that short | R265 FINDINGS | short paid 0.43% funding an event |
| Funding settlement capture / hops | R223, R353–R364, R387 | NULL or young-venue forward |
| Deribit Friday settlement window and charm | R289, R296 | NULL |
| Pinning to max open-interest strike | M289, M175 queued | not read: no free history of open interest by strike |
| ETF fixing hour | R651 | NULL |
| Balanced-fund and commodity-index rolls | R472, R529 | NULL |
| Quarterly basis as a perp signal; locked carry to expiry | R301 NULL; R335 DATA_PASS | not a new roll trade |
| CoinDesk 20 reconstitution | M494 blocked, then calendar found | not opened: about 8 add/delete events a year, Fermi under 1 EUR a day on 2,000 |

## Sample
Coverage: of 397 first notices, 207 had no perp and 45 had no data (145 priced); the word is unchanged.
397 first notices kept (2021-03-09 to 2026-09-29). 145 priced. 207 had no Binance USD-M file. 42 missed an hourly open. 3 perps were too new.

Catalog: CryptoMarkets yearly pages, dated by Coinbase Exchange status-page start. Partial by the archive's own note.

## Numbers (hourly open; 1,000 EUR short the coin, 1,000 EUR long BTC)
| | 1x | 2x | 3x |
|---|---|---|---|
| Mean an event | **−1.26%** | −1.50% | −1.74% |
| t | −0.81 | | |
| Hit rate | 54% | | |
| Without the three best | −2.22% | | |
| First aggTrade at or after the same clocks (n 143) | −1.30% (t −0.82) | | |

By year, 1x mean: 2021 +2.16% (n 23), 2022 −1.65% (20), 2023 −6.09% (7), 2024 −1.32% (16), 2025 −0.07% (61), 2026 −7.31% (18).

Best three: XAN +53%, ALLO +35%, OPN +29%. Worst: CHIP −95%, BONK −51%, MON −45%.

## Account, 2,000 EUR, leverage 1, cash 0.24 EUR a day
The frozen euro line scores every priced event at 1,000 EUR on the coin leg: **−0.87 EUR a day**. That book can hold three pairs at once (peak gross **6,000 EUR**), which is above the 2,000 EUR cap.

One pair at a time, skip an entry while the previous pair is open: 113 events, 32 skipped. Mean −0.91% at 1x, −1.39% at 3x, −2.00% without the three best. Peak gross **2,000 EUR**. Average gross **108 EUR** over 2,099 days (2,000 while a pair is open). **−0.49 EUR a day**, against cash +0.24. Figures: [results/account.txt](results/account.txt).

## What this does not show
The catalog is not Coinbase's own full history. Half-spread of 1 bp is assumed. Missing hourly opens drop 42 names. No stake.

## Forecast
F1258 P(PAYS) 0.08, written 2027-01-02T11:52Z. Original 12:00Z was a placeholder; post-hoc, excluded from calibration. Outcome: no. F1259 keeps the original resolve time 11:45Z. See [ERRATA.md](ERRATA.md).
