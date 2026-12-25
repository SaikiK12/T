"""R1413 (M638): is the right sold with a take-over (a CVR) bought too cheaply just before the deal closes?

Buy the target's share at its last close before the deal takes effect, receive the cash (and the buyer's shares, if any) and
keep the right.  Rules: experiments/cvr_price_v1/PREREG.md.

    python scripts/run_cvr_price.py files   # which price files the terms ask for
    python scripts/run_cvr_price.py check   # is there a row for each deal, under which name (prints no price)
    python scripts/run_cvr_price.py read    # once
"""
import csv, datetime as dt, glob, json, math, pathlib, statistics as st, sys, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
LANE = ROOT / "experiments" / "cvr_price_v1"
DATA = ROOT / "data" / "sec_ftd"
COST = 0.0025      # one order (1 dollar on 1,000), half a spread of 0.10 %, and 0.10 % for changing euros
SHARES = 0.0010    # more when the buyer's shares must be sold
CASH = 0.04        # a year, takes the time value out of late payments
FAR = 3            # the last price may be at most this many settlement days old
PASS_T = 1.2       # five false alarms in a hundred at most, on made-up rights (power.py)
FULL = 0.25        # a whole stake while the right can pay at most this share of the price; less in proportion above


def halves(day):
    """The half-month file that holds `day`, then the one before it."""
    d = dt.date.fromisoformat(day)
    a = (d.year, d.month, "a" if d.day <= 15 else "b")
    if a[2] == "b":
        b = (d.year, d.month, "a")
    else:
        p = d.replace(day=1) - dt.timedelta(days=1)
        b = (p.year, p.month, "b")
    return ["%04d%02d%s" % x for x in (a, b)]


def load(half, folder=DATA):
    """{symbol: {settlement day: price}} and the settlement days of one file; None if the file is not here."""
    got = sorted(glob.glob(str(folder / ("cnsfails%s*.zip" % half))))
    if not got:
        return None
    z = zipfile.ZipFile(got[0])
    out, days, names = {}, set(), {}
    for line in z.read(z.namelist()[0]).decode("latin-1").splitlines()[1:]:
        c = line.split("|")
        if len(c) < 6 or not c[0].isdigit():
            continue
        day = "%s-%s-%s" % (c[0][:4], c[0][4:6], c[0][6:8])
        days.add(day)
        names[c[2].strip()] = c[4].strip()
        try:
            out.setdefault(c[2].strip(), {})[day] = float(c[-1])
        except ValueError:
            pass
    return out, sorted(days), names


def last_price(symbol, effective, folder=DATA, on=None):
    """(price, settlement day, age): the field is the close of the day before, so a row dated the effective day or earlier
    carries a close from before the deal took effect.  age counts the settlement days between that row and the effective day.
    `on` asks for the row of that settlement day alone."""
    days, rows, missing = [], {}, []
    for half in halves(effective):
        got = load(half, folder)
        if got is None:
            missing.append(half)
            continue
        days += got[1]
        rows.update(got[0].get(symbol, {}))
    days = sorted(d for d in set(days) if d <= effective)
    mine = [d for d in sorted(rows) if d <= effective and on in (None, d)]
    if not mine:
        return None, "missing file " + " ".join(missing) if missing else "no row", None
    age = sum(d > mine[-1] for d in days)
    return (rows[mine[-1]], mine[-1], age) if age <= FAR else (None, "last row too old", age)


def payments(text):
    """'2024-05-01:1.50;2025-01-10:0.50' -> [(day, dollars)]"""
    return [(p.split(":")[0].strip(), float(p.split(":")[1])) for p in text.split(";") if p.strip()]


def stake(top, price):
    return min(1.0, FULL * price / top) if top > 0 else 1.0


def discounted(pays, effective):
    e = dt.date.fromisoformat(effective)
    return sum(x / (1 + CASH) ** ((dt.date.fromisoformat(d) - e).days / 365.25) for d, x in pays)


def outcome(row, folder=DATA):
    """One deal's figures, or the reason it is left out."""
    if row["state"] == "excluded":
        return dict(name=row["name"], why=row["note"] or "excluded")
    price, seen, age = last_price(row["ticker"], row["effective"], folder)
    if price is None:
        return dict(name=row["name"], why="price: %s" % seen)
    base = float(row["cash"])
    if float(row["ratio"] or 0):
        other, when, _ = last_price(row["buyer_ticker"], row["effective"], folder, on=seen)
        if other is None:
            return dict(name=row["name"], why="buyer's price: %s" % when)
        base += float(row["ratio"]) * other
    paid = discounted(payments(row["payments"]), row["effective"])
    top = float(row["max_usd"])
    cost = COST + (SHARES if float(row["ratio"] or 0) else 0)
    right = price - base
    w = stake(top, price)
    kept = max(paid, right) if row["state"] == "open" else paid     # an open right taken at what it cost
    return dict(name=row["name"], year=row["effective"][:4], price=price, seen=seen, age=age, base=base, right=right,
                paid=paid, top=top, state=row["state"], evidence=row["evidence"], stake=w,
                gain=w * ((paid - right) / price - cost), fair=w * ((kept - right) / price - cost))


def tstat(x):
    return st.mean(x) / (st.stdev(x) / math.sqrt(len(x)))


def word(gains, fair):
    """PAYS, UNDECIDED or NOTHING.  fair: open rights taken at their cost; gains: open rights count for what they have paid."""
    if st.mean(fair) <= 0:
        return "NOTHING"
    rest = sorted(fair)[:-1]
    return "PAYS" if tstat(fair) >= PASS_T and st.mean(rest) > 0 and st.mean(gains) > 0 else "UNDECIDED"


def report(rows, key="fair"):
    out, g = [], [r[key] for r in rows]
    say = out.append
    say("deals %d; mean gain %+.2f %% of a whole stake, t %.2f, deviation %.1f, median %+.2f, winners %d" % (
        len(g), 100 * st.mean(g), tstat(g), 100 * st.stdev(g), 100 * st.median(g), sum(x > 0 for x in g)))
    s = sorted(rows, key=lambda r: r[key])
    say("without the best (%s %+.1f %%): %+.2f %%, t %.2f; without the best three: %+.2f %%; worst %s %+.1f %%" % (
        s[-1]["name"], 100 * s[-1][key], 100 * st.mean(g2 := [r[key] for r in s[:-1]]), tstat(g2),
        100 * st.mean([r[key] for r in s[:-3]]), s[0]["name"], 100 * s[0][key]))
    c = [r for r in rows if r["top"] > 0]
    say("cents per dollar promised, each deal one vote: price %.1f, paid %.1f; median price %.1f" % (
        100 * st.mean(r["right"] / r["top"] for r in c), 100 * st.mean(r["paid"] / r["top"] for r in c),
        100 * st.median(r["right"] / r["top"] for r in c)))
    say("price of the right, share of the money: mean %.2f %%, median %.2f %%; at or below zero in %d deals" % (
        100 * st.mean(r["right"] / r["price"] for r in rows), 100 * st.median(r["right"] / r["price"] for r in rows),
        sum(r["right"] <= 0 for r in rows)))
    for y in sorted({r["year"] for r in rows}):
        v = [r[key] for r in rows if r["year"] == y]
        say("  %s: %2d deals, %+.2f %%" % (y, len(v), 100 * st.mean(v)))
    return out


def main(what):
    terms = list(csv.DictReader(open(LANE / "terms.csv", newline="")))
    asked = [r for r in terms if r["state"] != "excluded"]
    if what == "files":
        need = sorted({h for r in asked for h in halves(r["effective"])})
        print(" ".join(need))
        print("absent:", " ".join(h for h in need if not glob.glob(str(DATA / ("cnsfails%s*.zip" % h)))) or "none")
        return
    if what == "check":
        for r in asked:
            for t in [r["ticker"]] + ([r["buyer_ticker"]] if float(r["ratio"] or 0) else []):
                price, seen, age = last_price(t, r["effective"])
                called = {g[2].get(t) for h in halves(r["effective"]) if (g := load(h))} - {None}
                print("%-34s %-6s %s %s" % (r["name"], t, "row of %s, age %s" % (seen, age) if price is not None else "NONE: " + seen, sorted(called)))
        return
    if what != "read":
        sys.exit(__doc__)
    if (LANE / "results" / "read.txt").exists():
        sys.exit("already read")
    names = {r["name"] for r in csv.DictReader(open(LANE / "list.csv", newline=""))}
    if {r["name"] for r in terms} != names or len(terms) != len(names):
        sys.exit("the terms do not hold every deal of the list once")
    if any(r["state"] not in ("closed", "open", "listed", "excluded") or r["evidence"] not in ("record", "none", "") for r in terms):
        sys.exit("a state or an evidence word is not one of the page's")
    got = [outcome(r) for r in terms]
    if any("missing file" in r.get("why", "") for r in got):
        sys.exit("price files are missing: " + "; ".join(r["name"] for r in got if "missing file" in r.get("why", "")))
    kept = [r for r in got if "gain" in r]
    main_ = [r for r in kept if r["state"] != "listed"]
    lines = ["WORD: " + word([r["gain"] for r in main_], [r["fair"] for r in main_]), "",
             "ALL DEALS (a right still open is taken at what it cost, or at what it has paid if that is more)"] + report(main_)
    lines += ["", "THE SAME DEALS, a right still open counts for what it has paid, often zero"] + report(main_, "gain")
    lines += ["  open %d; zeros without a written record %d" % (sum(r["state"] == "open" for r in main_), sum(r["evidence"] == "none" for r in main_))]
    for title, part in (("ONLY CLOSED RIGHTS", [r for r in main_ if r["state"] == "closed"]), ("ONLY A PRICE OF THE LAST DAY OR THE ONE BEFORE", [r for r in main_ if r["age"] <= 1]),
                        ("WITH THE RIGHTS THAT TRADED ON AN EXCHANGE", kept)):
        lines += ["", title] + (report(part) if len(part) > 4 else ["  %d deals: too few" % len(part)])
    lines += ["", "LEFT OUT"] + ["  %s: %s" % (r["name"], r["why"]) for r in got if "why" in r]
    with open(LANE / "results" / "deals.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["name", "year", "price", "seen", "age", "base", "right", "paid", "top", "state", "evidence", "stake", "gain", "fair"], lineterminator="\n")
        w.writeheader()
        for r in kept:
            w.writerow({k: round(v, 5) if isinstance(v, float) else v for k, v in r.items()})
    text = "\n".join(lines) + "\n"
    (LANE / "results" / "read.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
