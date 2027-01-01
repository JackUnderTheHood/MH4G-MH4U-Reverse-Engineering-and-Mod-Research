import importlib.util
import json
import tempfile
from pathlib import Path
import struct
import unittest
import zlib


location = Path(__file__).resolve().parents[1] / "terrain/shared/transfer.py"
spec = importlib.util.spec_from_file_location("terrain_transfer", location)
transfer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transfer)


def arc(entries):
    header = bytearray(12 + 80 * len(entries))
    struct.pack_into("<4sHH", header, 0, b"ARC\0", 19, len(entries))
    content = bytearray()
    for index, (name, kind, data) in enumerate(entries):
        offset = 12 + index * 80
        header[offset:offset + len(name)] = name.encode("ascii")
        packed = zlib.compress(data)
        struct.pack_into("<4I", header, offset + 64, kind, len(packed), len(data), len(header) + len(content))
        content.extend(packed)
    return bytes(header + content)


def quest_entries(quest_archive, changed=False):
    start = 1 if quest_archive == "quest00" else 10001
    result = []
    for index in range(transfer.QUESTS[quest_archive]):
        quest = start + index
        data = bytearray(0xD0)
        data[:8] = b"\xA0\0\0\0v005"
        struct.pack_into("<III", data, 40, 12, 34, 56)
        struct.pack_into("<I", data, 0xC0, quest)
        data[0xC4] = 1
        struct.pack_into("<II", data, 0xC8, 83, 91)
        if changed and index == 0:
            struct.pack_into("<II", data, 0xC8, 800, 901)
        result.append((f"synthetic{quest:05}", transfer.QUEST_TYPE, bytes(data)))
    return result


def fixture(region):
    before, parent, complete = {}, {}, {}
    metadata = dict(title=transfer.TITLES[region], files={})
    for name in transfer.names():
        original = arc(quest_entries(name)) if name in transfer.QUESTS else arc([("fixture", 123, name.encode())])
        result = arc(quest_entries(name, True)) if name in transfer.QUESTS else original
        before[name] = original
        public = transfer.root(region, "Azahar") + transfer.romfs_key(region, name)
        parent[public] = original
        complete[public] = result
        metadata["files"][name] = dict(path=public, original=transfer.sha(original),
                                        previous=transfer.sha(original), result=transfer.sha(result),
                                        action="replace" if original != result else "keep")
    return before, parent, complete, metadata


class TerrainTransferTests(unittest.TestCase):
    def test_recorded_regional_identity_chain(self):
        repo = Path(__file__).resolve().parents[1]
        recipes = repo / "terrain/flattened-terrain/recipes"
        chain = json.loads((recipes / "release-chain.json").read_bytes())
        expected = {
            "0.12.2-web-restoration": {"m02", "m15", "m02a04", "m15a04", "m01a09", "em_data", "quest00", "quest01"},
            "0.12.3-dunes": {"m17", "m18"},
            "0.12.4-ford": {"m01", "m01a04", "quest00", "quest01"},
            "0.12.5-pond": {"m02", "m02a09", "em_data", "quest00", "quest01"},
            "0.12.6-vista": {"m01", "m01a08", "em_data", "quest00", "quest01"},
            "0.12.7-terrace": {"m01", "m01a08", "em_data", "quest00", "quest01"},
            "0.12.8-meadow": {"m01a08"},
        }
        previous = {}
        prior_revision = None
        for record in chain:
            revision = record["revision"]
            folder = recipes / revision
            self.assertEqual(record["previous"], prior_revision)
            self.assertEqual(transfer.sha((folder / "inventory.sha256").read_bytes()), record["original_inventory_sha256"])
            metadata = json.loads((folder / "regional-hashes.json").read_bytes())
            for region in transfer.TITLES:
                rows = metadata[region]["files"]
                self.assertEqual(len(rows), 47 if prior_revision is None or revision == "0.12.2-web-restoration" else 45)
                if prior_revision is None:
                    previous[region] = {key: row["sha256"] for key, row in rows.items()}
                    continue
                self.assertEqual(set(key for key, row in rows.items() if row["action"] == "replace"), expected[revision])
                for key, row in rows.items():
                    if key in previous[region]:
                        self.assertEqual(row["previous"], previous[region][key], (region, revision, key))
                    if row["action"] == "keep":
                        self.assertEqual(row["previous"], row["result"])
                    if row["action"] == "stock":
                        self.assertEqual(row["original"], row["result"])
                previous[region] = {key: row["result"] for key, row in rows.items()}
            prior_revision = revision

    def test_all_regions_and_platforms(self):
        for region in transfer.TITLES:
            stock, parent, complete, meta = fixture(region)
            for platform in ("Azahar", "Luma3DS"):
                files = transfer.routed_overlay(complete, stock, region, platform, meta)
                descriptor = transfer.describe_overlay(files, region, platform)
                self.assertEqual(len(files), 45)
                self.assertEqual(descriptor["title"], transfer.TITLES[region])
                self.assertEqual(len(descriptor["files"]), 45)
                self.assertEqual(descriptor["files"][transfer.romfs_key(region, "m01a08", routed=True)]["room"], 8)
                self.assertEqual(set(files), {transfer.root(region, platform) + transfer.romfs_key(region, n, routed=True)
                                              for n in transfer.names()})
                for name in transfer.QUESTS:
                    key = transfer.root(region, platform) + transfer.romfs_key(region, name, routed=True)
                    self.assertEqual(files[key][:8], b"VFT1\x01\x00\x00\x00")
                    self.assertEqual(descriptor["files"][transfer.romfs_key(region, name, routed=True)]["check"], transfer.header_check(files[key], quest=True))
            for name in ("m02a05", "m15a05", "m17a07"):
                self.assertNotIn(name, transfer.names())
            delta = {k: v for k, v in complete.items() if v != parent[k]}
            rollback = {k: parent[k] for k in delta}
            self.assertEqual(transfer.verify_delta(parent, complete, delta, rollback, region, meta), set(delta))
            with self.assertRaisesRegex(ValueError, "Delta or rollback"):
                transfer.verify_delta(parent, complete, delta, {}, region, meta)

    def test_quest_reversal_and_repeat(self):
        original = quest_entries("quest00")[0][2]
        changed = quest_entries("quest00", True)[0][2]
        record = dict(quest=1, stage=1, length=len(original), headers=(12, 34, 56),
                      edits=[(0xC8, 83, 800), (0xCC, 91, 901)])
        self.assertEqual(transfer.apply_quest_record(original, record, True), changed)
        self.assertEqual(transfer.apply_quest_record(changed, record, True), changed)
        self.assertEqual(transfer.apply_quest_record(changed, record, False), original)
        self.assertEqual(transfer.apply_quest_record(original, record, False), original)
        mixed = bytearray(changed)
        struct.pack_into("<I", mixed, 0xCC, 91)
        with self.assertRaisesRegex(ValueError, "Mixed or unknown"):
            transfer.apply_quest_record(mixed, record, False)

    def test_refuse_unrecognized_source_or_region(self):
        stock, parent, complete, meta = fixture("JPN")
        with self.assertRaises(ValueError):
            transfer.inventory(complete, "USA", meta)
        bogus = dict(stock, quest00=b"wrong source")
        with self.assertRaisesRegex(ValueError, "Wrong regional original"):
            transfer.routed_overlay(complete, bogus, "JPN", "Azahar", meta)

    def test_initial_ownership_and_web_fallback(self):
        region = "JPN"
        root = transfer.root(region, "Azahar")
        stock, parent, _, _ = fixture(region)
        rows = {}
        for name in (*transfer.names(), "m02a05", "m15a05"):
            path = root + "data/" + name + ".arc"
            payload = parent.get(path, b"fictional earlier room")
            parent[path] = payload
            rows[name] = dict(path=path, sha256=transfer.sha(payload), source="steppe" if name.startswith("m01") else "combined")
        combined = {row["path"]: parent[row["path"]] for row in rows.values() if row["source"] == "combined"}
        steppe = {row["path"]: parent[row["path"]] for row in rows.values() if row["source"] == "steppe"}
        steppe.update({rows[name]["path"]: b"different companion value" for name in ("em_data", "quest00", "quest01")})
        original = transfer.assemble_initial(combined, steppe, region, dict(titleId=transfer.TITLES[region], files=rows))
        self.assertEqual(original, parent)
        complete = dict(parent)
        fallback = {rows[name]["path"]: b"fictional original room" for name in ("m02a05", "m15a05")}
        for key in fallback:
            complete.pop(key)
        changed = {rows["m01a09"]["path"]: b"fictional restored room"}
        complete.update(changed)
        metadata = {name: dict(path=row["path"], previous=transfer.sha(parent[row["path"]]),
                               result=transfer.sha(fallback[row["path"]] if row["path"] in fallback else complete[row["path"]]),
                               original=transfer.sha(fallback.get(row["path"], b"original")),
                               action="stock" if row["path"] in fallback else "replace" if row["path"] in changed else "keep")
                    for name, row in rows.items()}
        self.assertEqual(transfer.verify_web_restoration(parent, complete, {**changed, **fallback}, changed, region,
                                                         dict(title=transfer.TITLES[region], files=metadata)),
                         (set(changed), set(fallback)))

    def test_official_route_comparison_and_export_readback(self):
        stock, parent, complete, metadata = fixture("JPN")
        region, platform = "JPN", "Azahar"
        delta = {key: value for key, value in complete.items() if parent[key] != value}
        rollback = {key: parent[key] for key in delta}
        routes = transfer.routed_overlay(complete, stock, region, platform, metadata)
        official = transfer.describe_overlay(routes, region, platform)
        prefix = transfer.root(region, platform)
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            for path, data in routes.items():
                target = directory / path[len(prefix):]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            report = transfer.verify_routed_delta(parent, complete, delta, rollback, stock, region, metadata,
                                                   platform, directory, official)
            self.assertEqual(report["routes"], 45)
            self.assertEqual(len(report["changedRoutes"]), 2)
            self.assertEqual(sum(report["questRows"].values()), 2)
            changed = directory / transfer.romfs_key(region, "m01a04", routed=True)
            changed.write_bytes(b"different")
            with self.assertRaisesRegex(ValueError, "Official routed bytes differ"):
                transfer.compare_private_routes(routes, region, platform, directory, official)
            first, second = directory / "first.zip", directory / "second.zip"
            transfer.write_zip(first, routes)
            transfer.write_zip(second, routes)
            report = transfer.compare_exports(first, second)
            self.assertEqual(report["members"], 45)
            self.assertEqual(report["generatedZip"], report["expectedZip"])

    def test_arc_truncated_and_repacked(self):
        data = arc([("first", 7, b"first payload"), ("second", 8, b"second payload")])
        self.assertEqual(list(transfer.parse_arc(data).values()), [b"first payload", b"second payload"])
        with self.assertRaises(ValueError):
            transfer.parse_arc(data[:50])
        self.assertEqual(transfer.header_check(b"hello"), "0x4f9f2cab")


if __name__ == "__main__":
    unittest.main()
