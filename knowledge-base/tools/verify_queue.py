"""Compare ten early research packets to their native records without exporting code."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path

from native_index import (FHEAD, ROOT, STRUCTURE, check_identity, file_hash, function_key,
                          lines, parse_id, read_only, records, require)

OUTPUT = STRUCTURE / "queue.tsv"
HEADER = "packet queue_id native_id address end rows evidence_id saved_digest table_digest review".split()


def entries():
    result = {}
    for data in lines(STRUCTURE, "inventory"):
        r = dict(zip(FHEAD, data))
        result[parse_id(r["id"])] = r
    return result


def check():
    rows = list(records(OUTPUT))
    inventory = entries()
    require(len(rows) == 10 and len({r["native_id"] for r in rows}) == 10
            and sum(int(r["rows"]) for r in rows) == 372, "Incomplete queue")
    slots = [1, 4, 5, 8, 9, 10, 2, 3, 6, 7]
    for i, (r, slot) in enumerate(zip(rows, slots), 1):
        native = inventory[parse_id(r["native_id"])]
        require(list(r) == HEADER and r["packet"] == f"candidate_{i:03d}" and
                r["queue_id"] == f"mh4.fn.unknown.structural_high_fan_in_{slot:03d}"
                and r["evidence_id"] == f"EV-PHASE4-CAND-{i:03d}"
                and r["saved_digest"] == ("different" if i == 10 else "matches")
                and r["table_digest"] == ("matches" if i in (1, 5, 9, 10) else "absent")
                and r["review"] == ("XF074" if i == 10 else "XF075")
                and r["address"] == native["start"] and r["end"] == native["end"]
                and r["rows"] == native["instruction_count"], f"Bad packet identity {i}")
    return rows


def packet_rows(path):
    content = path.read_text(encoding="utf-8-sig")
    window = content.split("## Complete function instruction window\n", 1)
    require(len(window) == 2, "Missing packet window")
    block = window[1].strip().split("\n\n", 1)[0].splitlines()
    require(block[0] == "address bytes mnemonic operands", "Unexpected private window format")
    for line in block[1:]:
        address, raw, *_ = line.split()
        require(len(raw) == 8, "Unexpected row width")
        yield int(address, 16), bytes.fromhex(raw)


def compare(archive, database, image):
    index = archive / "evidence/phase5a_canonical_identity_mapping.json"
    table = archive / "tables/phase5a_canonical_identity_mapping.tsv"
    original = {r["id"]: r["sha256"] for r in records(ROOT / "research/methods/sources.tsv")}
    require(file_hash(index) == original["XS006"] and file_hash(table) == original["XS007"],
            "Wrong historical mapping inputs")
    check_identity("database", database)
    title = json.loads((ROOT.parent / "catalog/targets.json").read_text(encoding="utf8"))["jpn"]
    require(file_hash(image) == title["code_sha256"], "Wrong native image")
    base = int(title["image_base"], 16)
    packets = json.loads(index.read_text(encoding="utf-8-sig"))["package_to_queue"]
    selected = {int(r["source_function_id"]): r for r in records(table)}
    inventory = entries()
    result = []
    require(len(packets) == 10 and len(selected) == 4, "Bad packet selection")
    with closing(read_only(database)) as con, image.open("rb") as binary:
        for i, packet in enumerate(packets, 1):
            name = f"candidate_{i:03d}"
            require(packet["package_ordinal"] == name, "Wrong packet order")
            src = packet["source_function_id"]
            item = inventory[src]
            path = archive / "evidence/static_windows/phase4" / (name + ".md")
            require(file_hash(path) == packet["package_file_sha256"].lower(), f"Changed packet {name}")
            require(item["alias"] == packet["source_name_alias"] and item["start"] == packet["start_address"]
                    and item["end"] == packet["end_address"], f"Native record differs in {name}")
            for k, v in packet["structural_summary"].items():
                field = item[k]
                if k == "structural_tags":
                    require(set(field.split(";")) == set(v), f"Tag mismatch in {name}")
                else:
                    require(int(field) == v, f"Metric mismatch in {name} for {k}")
            source = list(packet_rows(path))
            saved = list(con.execute("SELECT address,bytes FROM instructions WHERE function_id=? ORDER BY address",
                                     (src,)))
            require(source == saved and len(saved) == int(item["instruction_count"]), f"Rows differ in {name}")
            h = hashlib.sha256()
            for j, (addr, word) in enumerate(source):
                require(addr == int(item["start"], 16) + 4*j, f"Gap in {name}")
                binary.seek(addr - base)
                require(binary.read(4) == word, f"Image mismatch for {name} at row {j+1}")
                h.update(word)
            actual = h.hexdigest()
            recorded = packet["function_hash"].lower()
            diff = [n + 1 for n, (a, b) in enumerate(zip(actual, recorded)) if a != b]
            require(len(recorded) == 64 and diff == ([44, 45] if src == 11470 else []),
                    f"Unexpected hash mismatch in {name}")
            ref = selected.get(src)
            if ref:
                require(actual == ref["instruction_bytes_sha256"].lower()
                        and ref["queue_candidate_id_by_address"] == packet["canonical_queue_stable_id"],
                        f"Separate table differs for {name}")
            result.append(dict(packet=name, queue_id=packet["canonical_queue_stable_id"],
                               native_id=function_key(src), address=item["start"], end=item["end"],
                               rows=str(len(saved)), evidence_id=packet["package_evidence_id"],
                               saved_digest="different" if diff else "matches",
                               table_digest="matches" if ref else "absent", review="XF074" if diff else "XF075"))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, help="original research archive")
    p.add_argument("--database", type=Path)
    p.add_argument("--image", type=Path)
    p.add_argument("--write", action="store_true", help="replace the ten reviewed identity rows after comparison")
    a = p.parse_args()
    if any((a.archive, a.database, a.image, a.write)):
        if not all((a.archive, a.database, a.image)):
            p.error("supply the archive, database and image together")
        observed = compare(a.archive, a.database, a.image)
        if a.write:
            text = "\t".join(HEADER) + "\n"
            text += "".join("\t".join(row[k] for k in HEADER) + "\n" for row in observed)
            OUTPUT.write_text(text, encoding="utf8", newline="\n")
        require(check() == observed, "Queue receipt differs")
        print("Verified 372 rows against the database and image. Packet 010 has a known JSON digest error.")
    else:
        check()
        print("Verified 10 public queue identities. The private packet bodies were not read.")
