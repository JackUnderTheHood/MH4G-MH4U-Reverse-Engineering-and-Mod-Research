"""Audit every listed Japanese instruction or data row against the stock update."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import struct

import native_index as ni
import stock_flow as sf
from native_index import STRUCTURE, address, require, function_key

# The labels describe observable effects. They do not attribute the source of an edit.
NOTES = {
    0x93EB1C: ("predicate", "Nonpositive branch gives zero", "True on the nonpositive path", "OPF028"),
    0xB02160: ("arithmetic", "Negate the input from r6", "Return zero in r0 at this step", "OPF025"),
    0xB13858: ("condition", "Equality required", "Always take the same destination", "OPF030"),
    0xB139E0: ("condition", "Equality required", "Always take the same destination", "OPF030"),
    0xB54360: ("arithmetic", "Sum the two input registers", "Load through a base plus displacement", "LF041"),
    0xB70704: ("condition", "Equality required", "Always take the same destination", "OPF031"),
    0xB802AC: ("predicate", "Initial result zero", "Initial result one", "OPF031"),
    0xB802D8: ("call", "Test selector 0xBE", "Force result one", "OPF029"),
    0xB851A0: ("call", "Test selector 0xBF", "Force result one", "OPF029"),
    0xB8D36C: ("call", "Test selector 0xD9", "Force result one", "OPF029"),
}
HEADER = "site native_id category stock listing target evidence"


def audit(database, image):
    ni.check_identity("database", database)
    original = sf.read_image(image, "jpn")
    db = ni.read_only(database)
    totals = Counter()
    changes = []
    try:
        for pc, group, data in db.execute("SELECT address,function_id,bytes FROM instructions ORDER BY address"):
            pos = pc - sf.BASE
            require(0 <= pos < pos+len(data) <= len(original), "Listing outside the program")
            totals["listed"] += 1
            totals["in_text" if pc < sf.TEXT_END[0] else "after_text"] += 1
            current = original[pos:pos+len(data)]
            if current == data:
                continue
            require(pc in NOTES and len(current) == 4 and group, f"Unreviewed difference at {address(pc)}")
            kind, behavior, historical, ref = NOTES[pc]
            target = ""
            stock = sf.decode_arm(pc, int.from_bytes(current, "little"))
            old = sf.decode_arm(pc, int.from_bytes(data, "little"))
            if kind == "call":
                require(stock == (0xCE782C, True) and not old, "Unexpected selector target")
                target = address(stock[0])
                load = pos - (8 if pc == 0xB8D36C else 4)
                word = struct.unpack_from("<I", original, load)[0]
                require(word >> 8 == 0xE3A010 and (word & 255) == int(behavior.split()[-1], 16),
                        "The caller no longer supplies this selector")
            elif kind == "condition":
                require(stock and not stock[1] and old == stock and current[3] >> 4 == 0 and data[3] >> 4 == 14,
                        "Changed conditional branch")
                target = address(stock[0])
            else:
                require(not stock and not old, "Unexpected control transfer")
            changes.append([address(pc), function_key(group), kind, behavior, historical, target, ref])
    finally:
        db.close()
    require(len(NOTES) == len(changes) and [r[0] for r in changes] == list(map(address, sorted(NOTES))),
            "Discrepancy set changed")
    info = dict(totals, differences=len(changes), owners=len(set(r[1] for r in changes)),
                agreed=totals["listed"]-len(changes))
    return sf.table(HEADER, changes), (json.dumps(info, indent=2, sort_keys=True)+"\n").encode()


def attach(w):
    values = list(ni.records(STRUCTURE / "stock-differences.tsv"))
    require(len(values) == len(NOTES), "Unexpected stock difference list")
    for r, pc in zip(values, sorted(NOTES), strict=True):
        idx = ni.parse_id(r["native_id"])
        require(int(r["site"], 16) == pc and w.bounds.owner(pc) == idx and
                tuple(r[k] for k in ("category", "stock", "listing", "evidence")) == NOTES[pc],
                "Drift in stock correction")
        key = r["evidence"]
        w.items[key].values.setdefault("stock_review", []).append(r)
        w.site(key, "jpn", r["site"], "review")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database", type=Path, required=True)
    p.add_argument("--image", type=Path, required=True)
    a = p.parse_args()
    data, counts = audit(a.database, a.image)
    require(data == (STRUCTURE/"stock-differences.tsv").read_bytes() and
            counts == (STRUCTURE/"stock-audit.json").read_bytes(), "Different stock audit")
    print(counts.decode().strip())


if __name__ == "__main__":
    main()
