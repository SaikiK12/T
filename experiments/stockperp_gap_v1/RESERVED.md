RESERVED-VENUE-READ

R547 (stockperp_gap_v1) reads `data/kraken_hist/reserved/funding` and `data/kraken_hist/reserved/candles_1d` for the
twelve contracts in `symbols.csv` whose `set` is `reserved`, in one run of `scripts/run_stockperp_gap.py run`, after
the PREREG is frozen (an exclusive sentinel, `results/.read_started`, comes before the first reserved byte). It is read 1 of 4 of Kraken's reserved sample (docs/GATES.md). No other reserved folder is read.
