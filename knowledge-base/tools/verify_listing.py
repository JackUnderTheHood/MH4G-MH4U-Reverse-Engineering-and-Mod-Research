"""Compare the JPN listing with the native index using only identities, line numbers and counts."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import sys

import native_index as ni
from native_index import require


TABLE = "listing-coverage.tsv"
REVIEW = "listing-review.json"
FIELDS = ("id", "data_markers", "listing_only", "after_end", "first_db_delta")
# These are the explicit labels counted by this review. Other rows may still represent data.
MARKERS = {"undefined2", "undefined4", "addr", "uint", "float"}
DB_COUNT = ni.FHEAD.index("instruction_count")
RANGE = ni.FHEAD.index("range_status")
EXTRA = {b"??": "unknown", b"undefined1": "undefined1", b"ds": "ds"}


def inventory(db):
    sql = "SELECT id,name,start_address,end_address,start_line,end_line FROM functions ORDER BY id"
    rows = []
    for number, (raw, old) in enumerate(zip(ni.lines(ni.STRUCTURE, "inventory"), db.execute(sql), strict=True), 1):
        key, name, lo, hi, begin, finish = raw[:6]
        require(key == f"J12-{number:05d}" and old == (
            number, name, int(lo, 16), int(hi, 16), int(begin), int(finish)),
            f"Native identity mismatch at {key}")
        require(int(name[4:], 16) == old[2] and old[4] <= old[5], f"Bad header or line range at {key}")
        require(not rows or rows[-1][5] + 1 == old[4], f"Gap between line ranges before {key}")
        rows.append((*old, int(raw[DB_COUNT])))
    require(len(rows) == ni.NATIVE_COUNT, "Incomplete native inventory")
    return rows


def compare(db, source):
    """Read the two inputs in order. The listing's line intervals determine ownership here."""
    functions = inventory(db)
    counts = Counter()
    data = Counter()
    markers = Counter()
    extra = Counter()
    types = Counter()
    tails = Counter()
    first = {}
    last = {}
    first_label = {}
    position = 0
    previous_address = -1
    row_count = 0
    sequence = iter(db.execute("SELECT id,line_number,address,function_id,mnemonic FROM instructions ORDER BY id"))
    record = next(sequence, None)
    line_count = 0
    for line_count, line in enumerate(source, 1):
        if position < len(functions) and line_count == functions[position][4]:
            alias = functions[position][1].encode("ascii")
            require(alias in line, f"Missing header on line {line_count}")
            position += 1
        if record and record[1] < line_count:
            raise ValueError("Database lines are out of order")
        if not line.startswith(b"code:"):
            require(not record or record[1] != line_count, f"Missing address on line {line_count}")
            continue
        addr = int(line[5:13], 16)
        require(addr > previous_address, f"Out-of-order location on line {line_count}")
        previous_address = addr
        owner = position or None
        first_label.setdefault(owner, addr)
        if position:
            require(line_count <= functions[position - 1][5], "Location outside the last listing interval")
        if record and record[1] == line_count:
            row_count += 1
            require(record[:4] == (row_count, line_count, addr, owner),
                    f"Indexed location or owner differs at line {line_count}")
            counts[owner] += 1
            first.setdefault(owner, addr)
            last[owner] = addr
            if record[4] in MARKERS:
                markers[record[4]] += 1
                data[owner] += 1
            record = next(sequence, None)
        else:
            parts = line.split(None, 3)
            require(len(parts) >= 3, f"Unrecognized listing record on line {line_count}")
            types[EXTRA.get(parts[2], "other")] += 1
            extra[owner] += 1
            if position and addr > functions[position - 1][3]:
                tails[owner] += 1

    require(record is None and position == len(functions) and line_count == functions[-1][5],
            "Incomplete listing or residual database rows")
    payload = io.StringIO()
    writer = csv.writer(payload, delimiter="\t", lineterminator="\n")
    writer.writerow(FIELDS)
    exceptions = {}
    for i, alias, start, end, begin, finish, old_count in functions:
        key = f"J12-{i:05d}"
        require(counts[i] == old_count, f"Incorrect row count for {key}")
        if counts[i]:
            require(first_label[i] == start and last[i] == end, f"Listing boundary mismatch at {key}")
            delta = first[i] - start
            require(delta >= 0, f"Indexed rows precede {key}")
        else:
            require(start > end and i not in first_label, f"Missing indexed body at {key}")
            delta = "U"
        if delta != 0:
            exceptions[key] = delta
        writer.writerow((key, data[i], extra[i], tails[i], delta))
    table = payload.getvalue().encode("utf8")
    summary = {
        "region": "JPN", "version": "1.2", "source_sha256": {k: ni.INPUTS[k][1] for k in ("database", "listing")},
        "lines": line_count, "headers": len(functions), "address_rows": row_count + sum(extra.values()),
        "database_rows": row_count, "before_first_header": counts[None], "owned": row_count - counts[None],
        "data_markers": dict(markers), "marked_functions": len(data), "listing_only": dict(types),
        "listing_only_before_first": extra[None], "functions_with_listing_only": len(extra),
        "after_end": sum(tails.values()), "functions_with_after_end": len(tails),
        "first_db_exceptions": exceptions, "table_sha256": hashlib.sha256(table).hexdigest(),
    }
    return {TABLE: table, REVIEW: (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf8")}


def profiles(folder=ni.STRUCTURE):
    """Check the portable table even when the original inputs are unavailable."""
    review = json.loads((folder / REVIEW).read_text(encoding="utf8"))
    table = folder / TABLE
    require(ni.file_hash(table) == review["table_sha256"], "Listing coverage digest mismatch")
    for k in ("database", "listing"):
        require(review["source_sha256"][k] == ni.INPUTS[k][1], "Unexpected listing review input")
    require(review["region"] == "JPN" and review["version"] == "1.2", "Unexpected listing version")
    totals, counts, exceptions = Counter(), Counter(), {}
    n = 0
    with table.open(encoding="utf8", newline="") as f:
        rows = csv.reader(f, delimiter="\t")
        require(tuple(next(rows, ())) == FIELDS, "Unexpected listing coverage columns")
        for n, (row, original) in enumerate(zip(rows, ni.lines(folder, "inventory"), strict=True), 1):
            key, marked, more, beyond, delta = row
            require(key == original[0] == f"J12-{n:05d}", "Misplaced listing profile")
            db_rows = int(original[DB_COUNT])
            marked, more, beyond = int(marked), int(more), int(beyond)
            require(0 <= marked <= db_rows and 0 <= beyond <= more, f"Impossible row counts in {key}")
            if delta == "U":
                require(db_rows == 0 and more == 0 and original[RANGE] == "reversed", f"Missing delta at {key}")
                exceptions[key] = "U"
                delta = None
            else:
                delta = int(delta)
                require(db_rows > 0 and 0 <= delta <= int(original[3], 16) - int(original[2], 16),
                        f"Bad first location in {key}")
                if delta:
                    require(more > beyond, f"No leading rows at {key}")
                    exceptions[key] = delta
            for axis, value in (("owned", db_rows), ("marked", marked), ("more", more), ("tail", beyond)):
                totals[axis] += value
                counts[axis] += int(value != 0)
            yield key, dict(data_markers=marked, listing_only=more, after_end=beyond, first_db_delta=delta)
    require(n == review["headers"] == ni.NATIVE_COUNT and review["lines"] == int(original[5]),
            "Incomplete listing profile")
    require(totals["owned"] == review["owned"] == review["database_rows"] - review["before_first_header"],
            "Unbalanced indexed rows")
    require(set(review["data_markers"]) == MARKERS and totals["marked"] == sum(review["data_markers"].values())
            and counts["marked"] == review["marked_functions"], "Unbalanced data markers")
    require(totals["more"] + review["listing_only_before_first"] == sum(review["listing_only"].values())
            == review["address_rows"] - review["database_rows"]
            and counts["more"] == review["functions_with_listing_only"], "Unbalanced listing-only rows")
    require(totals["tail"] == review["after_end"] and counts["tail"] == review["functions_with_after_end"]
            and exceptions == review["first_db_exceptions"], "Listing exceptions changed")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database", type=Path)
    p.add_argument("--listing", type=Path)
    p.add_argument("--out", type=Path, help="create two files in a new directory outside the checkout")
    a = p.parse_args()
    if bool(a.database) != bool(a.listing) or (a.out and not a.database):
        p.error("Use --database and --listing together. Generating new files requires both.")
    if a.database:
        for k, path in (("database", a.database), ("listing", a.listing)):
            ni.check_identity(k, path)
        with closing(ni.read_only(a.database)) as db, a.listing.open("rb") as source:
            outputs = compare(db, source)
        if a.out:
            out = a.out.resolve()
            require(not out.is_relative_to(ni.ROOT.parent) and not out.exists(), "Use a new external directory")
            out.mkdir(parents=True)
            for name, content in outputs.items():
                (out / name).write_bytes(content)
            print("Wrote two listing metadata files.")
            return
        for name, content in outputs.items():
            require((ni.STRUCTURE / name).read_bytes() == content, f"Local result differs from {name}")
    count = sum(1 for _ in profiles())
    print(f"Checked {count:,} listing profiles" + (" against both original inputs." if a.database else "."))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error) as error:
        sys.exit(f"Listing check failed. {error}")
