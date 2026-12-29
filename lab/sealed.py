"""A ban held by a program, not by memory: refuses contracts that the lab keeps for a frozen batch (docs/GATES.md, "Reserved samples").

L178: a download of 28 December 2026 held four of Kraken's reserved coins. The owner's reel of 29 December (reel 34) shows the cure: what must not be read is refused by the tool.
Any script that builds a list of names from a venue passes it here BEFORE it asks for a price:

    from lab import sealed
    names = sealed.open_only("kraken", names)      # the same list without the reserved ones, and says how many it left out
    sealed.check("kraken", names)                  # or: stops if one is there

The lists come from the names of files recorded in docs/provenance/<venue>_hist.json, never from the `route` column of contracts.csv (wrong on two venues).
A coin whose 2020 rows alone are reserved has a file in `open/` too: it may be read from 2021. Dates sealed by a lane are not known here; its page says them."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "docs/provenance"


def reserved(venue, folder=HERE):
    """Names with a reserved file and no open one."""
    files = json.loads((Path(folder) / f"{venue}_hist.json").read_text())["file_hashes"]
    paths = [Path(f if isinstance(f, str) else f.get("path") or f["file"]) for f in files]
    kept, free = ({p.stem for p in paths if p.suffix == ".parquet" and p.parts[0] == part} for part in ("reserved", "open"))
    if not kept:
        raise ValueError(f"no reserved file is recorded for {venue}: read docs/GATES.md by hand")
    return kept - free


def check(venue, names, folder=HERE):
    bad = sorted(set(names) & reserved(venue, folder))
    if bad:
        raise PermissionError(f"{len(bad)} reserved contracts of {venue}, kept for a frozen batch: {', '.join(bad[:8])}")


def open_only(venue, names, folder=HERE):
    r, names = reserved(venue, folder), list(names)
    out = [n for n in names if n not in r]
    print(f"sealed: {len(names) - len(out)} reserved contracts of {venue} left out, {len(out)} kept")
    return out
