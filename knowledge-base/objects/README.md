# Find an object, then its fields

A value such as `+0x34C` is a distance from a particular base. Two offsets can look identical even when one is relative to a character and the other to a nested structure. Start with an owner, game version and lifetime. Check the field width before using a value.

```sh
python -B knowledge-base/query.py --offset +0x34C --details
python -B knowledge-base/query.py --object PlayerBody --offset +0x34C --details
python -B knowledge-base/query.py --id group.monster-state --details
python -B knowledge-base/query.py --object GuildQuestJournal --offset +0x08 --details
python -B knowledge-base/query.py --type extent --object "quest row"
```

Start with [the field guide](fields.md) for a worked example and SQL. The main entry points are [player and combat](hunter.md), [monster and ecology](monster.md), [equipment and appearance](equipment.md), [quest state](../research/quests/state.md) and [resource and extension formats](../formats/README.md).

## Three common mistakes

1. **Following the wrong base.** The historical hunter HP path includes a pointer step at `+0xE30` followed by `+0x34C` on the body. The query indexes the second displacement against `PlayerBody` and preserves the original expression. For monsters, check the actor's state pointer and whether the slot still belongs to the same monster. See [monster lifetimes](../research/monsters/objects-lifecycle.md).
2. **Confusing row size with field meaning.** One Q22 save bank spans 39,568 bytes. The shared header has a four-byte member at `+0x08`. The historical `QF377` left it open. The [editor and replay check](../research/extensions/guild-editor.md) identifies the zero-based character slot in `EXF003`. The 304-byte quest row also contains many unclassified bytes. See the [Guild Quest study](../research/qol/07-guild-quests.md).
3. **Applying one game's dimensions to another.** The allocation in `RF019` belongs to an MH4G path. The control bytes at `+0x358` and `+0x359` belong to the MHXX reference path (`RF126` and `RF127`). Read [request dispatch](../research/ring/request.md) and [orientation](../research/ring/orientation.md) separately.

## Reading the tables

| Table | How to use it |
| --- | --- |
| [Original object cards](../indexes/objects.tsv) · [layout notes](layouts.tsv) | Read the 27 descriptions, roots, reset conditions and unresolved ownership questions. All 27 retain U at the aggregate level. |
| [Object groups](groups.tsv) | 119 groups contain 978 member references across differently named bases. One group can contain several types, file versions or games. |
| [Object dependencies](relationships.tsv) | 77 directed associations. Read the cited records for the actual pointer step, lifecycle or dependency. |
| [Measured layouts](extents.tsv) | 240 storage bounds. These cover 127 native memory records, two interfaces, 24 mod records, 85 resource records and two reference records. The authority column supports the span. Each member keeps its own grade. |
| [Historical fields](../indexes/fields.tsv) · [access notes](../fields/access.tsv) | Original 159 field records with storage and reader or writer context. Compound expressions retain their original syntax. |
| [Relationships](../fields/relationships.tsv) · [additional study access](../fields/study-access.tsv) | Distinguish reading, writing, membership, a related layout, and a limited lifetime. A generic access has no proved direction. |
| [Regional offsets](../regional/offsets.tsv) | Look up the object and its layout domain before transferring an offset to another build. |

The [registry](registry.tsv) has 1,422 named views. Of these, 1,024 have a confirmed member. The [field summary](../fields/registry/summary.json) counts 4,725 claims, including 4,606 grade A claims. Of those, 4,595 have an exact offset and 4,595 have a measured width. The intersection contains 4,584 fields. Several records may describe the same storage from different builds, paths or projects. A pointer, a bit mask and a byte value can also share an offset.

The [layout check](../tools/sheets.py) verifies the owner, source grade and member offsets of each recorded span. For simple scalar types and known arrays it also checks the end of the member. When the width is unknown the check covers only the start. A documented stride can include padding and unclassified fields. The index makes no claim that any entire game object has been reconstructed.

[Query and SQL examples](../tools/README.md) · [Evidence definitions](../validation/README.md) · [Data tables](../data-tables/README.md)
