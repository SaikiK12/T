# ERRATA: `cb_list_v1`

The frozen PREREG still declares R1455 and M675. Those ids belong to PR #219. The registered id is R1460 and the method is M679. The R1455 row stays in `registry/rounds.csv`, because that file is append-only. See `REGISTRY_REASSIGNMENT.json`. The frozen page is unchanged.

F1247 was written as 2027-01-02T12:00Z. That time was a placeholder. Commit `ea06e0ae2` is 2027-01-02T11:52Z, and the resolve F1248 is 11:45Z. Forecast, page and results are in that one commit, so the forecast cannot be shown to precede the read. The renumbered forecast is F1258, written 11:52Z, note: original 12:00Z was a placeholder; post-hoc, excluded from calibration. F1259 keeps the original resolve time 11:45Z. F1247 and F1248 stay as first written.
