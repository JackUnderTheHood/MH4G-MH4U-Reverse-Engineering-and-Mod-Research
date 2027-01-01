"""Reject cross-region guesses and invalid class observations without any private assets."""
from collections import Counter
from pathlib import Path
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "knowledge-base/tools"
sys.path.insert(0, str(TOOLS))
try:
    import class_directory as directory
    import function_table as table
    from native_index import records
finally:
    del sys.path[0]


class ClassSurvey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.slots = list(records(directory.STARTS))
        cls.types = list(records(directory.CLASSES))
        cls.proposals = directory.compare(cls.slots, cls.types)

    def test_reader_and_all_three_regions(self):
        self.assertEqual(Counter(r[1] for r in self.proposals.values()),
                         {"startup": 1, "initializer": 675, "factory": 950})
        self.assertEqual(self.proposals[0x1013B8], ((0x1013B8,)*3, "startup"))
        self.assertEqual(self.proposals[0xCE31D4], ((0xCE31D4, 0xD008B0, 0xD00900), "factory"))
        self.assertEqual(Counter(r["first_bytes"] for r in self.types),
                         {"4": 2403, "1": 389, "": 145})
        self.assertEqual(directory.render(directory.SLOTS, self.slots), directory.STARTS.read_bytes())
        self.assertEqual(directory.render(directory.COLUMNS, self.types), directory.CLASSES.read_bytes())
        self.assertFalse({0xCBEEA4, 0xD294C8} & self.proposals.keys())

    def test_siblings_and_parent_are_not_interchangeable(self):
        def change(data, position, **fields):
            changed = list(data)
            changed[position] = dict(changed[position], **fields)
            return changed

        def index(**filters):
            return next(i for i, r in enumerate(self.types) if r["region"] == "jpn" and
                        all(r[k] == v for k, v in filters.items()))

        q = index(class_name="sQuest")
        second = index(ordinal="1")
        for i, fields in (
                (q, dict(type_id="077F013E")),
                (q, dict(selector="8")),
                (q, dict(parent="sQuest", parent_descriptor=self.types[q]["descriptor"])),
                (q, dict(size="62144")),
                (q, dict(first_offset="60085")),
                (q, dict(first_bytes="2")),
                (q, dict(factory=self.types[q-1]["factory"])),
                (q, dict(type_table=self.types[q]["return_table"])),
                (index(outcome="null"), dict(first_offset="0")),
                (index(outcome="base"), dict(parent_descriptor=self.types[q]["descriptor"])),
                (second, dict(call=self.types[second-1]["call"])),
                (second, dict(ordinal="0"))):
            with self.subTest(position=i, fields=fields), self.assertRaises(ValueError):
                directory.compare(self.slots, change(self.types, i, **fields))
        for i, fields in ((0,dict(reader="0x001013BA")), (1,dict(slot=self.slots[0]["slot"])),
                          (939,dict(mode="ARM")), (234,dict(registrations="2"))):
            with self.subTest(position=i, fields=fields), self.assertRaises(ValueError):
                directory.compare(change(self.slots, i, **fields), self.types)

    def test_route_must_reach_the_exact_native_pair_and_mode(self):
        rows = {r["id"]: r for r in table.rows() if r["id"] in
                {"J12-00058", "J12-24176", "J12-24262", "J12-25038"}}
        table.check_types(rows.values(), self.proposals)
        for key, changes in (
                ("J12-00058", dict(dc_mode="arm")),
                ("J12-00058", dict(basis="prefix")),
                ("J12-24176", dict(usa="0x00D008B4")),
                ("J12-24176", dict(basis="initializer+slot")),
                ("J12-24262", dict(grade="A")),
                ("J12-25038", dict(basis="initializer"))):
            with self.subTest(key=key, changes=changes), self.assertRaises(ValueError):
                table.check_types([dict(rows[key], **changes)], self.proposals)

    def test_system_profile_rejects_incomplete_dispatch_or_false_pairs(self):
        classes = self.types
        tm = table.type_methods
        systems = tm.read(tm.SYSTEMS)
        marks = tm.read(tm.SPOTS)
        methods = tm.read(tm.METHODS)
        pairs = tm.read(tm.PEERS)
        native = list(table.rows())
        constructors = tm.validate(native)
        table.check_constructors(native, constructors)
        self.assertEqual(len(constructors),10)
        self.assertEqual(Counter(x["observed"] for x in methods), {"system":103,"resource":269,"pointer":2869})
        self.assertEqual(len({(x["region"],x["getter"]) for x in methods}),2932)

        def altered(rows, match, **fields):
            copy = list(rows)
            pos = next(i for i,r in enumerate(rows) if match(r))
            copy[pos] = dict(rows[pos], **fields)
            return copy

        with self.assertRaises(ValueError):
            table.check_constructors(altered(native, lambda r:r["id"]=="J12-03654", grade="A"), constructors)
        with self.assertRaises(ValueError):
            table.check_constructors(altered(native, lambda r:r["id"]=="J12-14067", usa="0x006BCCBC"), constructors)
        with self.assertRaises(ValueError):
            tm.check_methods(classes,altered(methods,lambda r:r["observed"]=="pointer",observed="system"),systems)
        with self.assertRaises(ValueError):
            tm.check_construction(classes,altered(systems,lambda r:r["class_name"]=="sQuest",repeat="replaced"),marks)
        with self.assertRaises(ValueError):
            tm.check_construction(classes,altered(systems,lambda r:r["status"]!="returned",getter="0x00CE3220"),marks)
        with self.assertRaises(ValueError):
            tm.check_construction(classes,systems,altered(marks,lambda r:r["offset"]=="44364" and
                                  r["region"]=="usa" and r["phase"]=="empty",width="4"))
        with self.assertRaises(ValueError):
            tm.check_peers(native,classes,methods,altered(pairs,lambda r:r["support"]=="multiple accessors",
                                                         usa="0x00D008B0"))
        with self.assertRaises(ValueError):
            tm.check_peers(native,classes,methods,altered(pairs,lambda r:r["support"]=="interval only",
                                                         dc_line="100"))
