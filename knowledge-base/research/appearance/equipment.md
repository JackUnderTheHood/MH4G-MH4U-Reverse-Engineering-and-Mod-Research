# Equipment records, tables and model selection

## Character and inventory

The usable equipment identity is an item in a particular save slot and box position. JPN v1.2 places the current slot index at character owner `+0x50`, its save block at `+0x58`, the first equipped index at `+0x15c`, and its first inventory record at `+0x1796`. Western USA and EUR initialization shifts the save block by four bytes to `+0x5c`, moving equipment indices and records to `+0x160` and `+0x179a`. The relative offsets inside the save block are invariant, `+0x104` and `+0x173e`. The byte holding sex is save block `+0x18`. These were traced from the character initialization and native equip index arithmetic, not inferred by an address delta alone. [AS013, AS036, AS037]

| Object or field | Recovered representation |
| --- | --- |
| Inventory item | 28 bytes, with kind at `+0`, definition ID at `+2` (u16) |
| Ordinary removable decorations | Three u16 words at `+6`, `+8`, `+0xa`; eligibility requires native bounds and unlocked slots |
| Native armor custom pigment | RGB565 at `+4`, and mode byte at `+0x13` |
| Character equipped array | Seven u16 indices, including the weapon and talisman |
| Appearance slot order | Head, chest, arms, waist, legs, weapon; native armor kinds 5, 1, 2, 3, 4 |
| Native weapon kind | 7 through 20, in order Great Sword, Sword and Shield, Hammer, Lance, Light Bowgun, Heavy Bowgun, Long Sword, Switch Axe, Gunlance, Bow, Dual Blades, Hunting Horn, Insect Glaive, Charge Blade |

The original JPN equip assignment at `0x00c0325c` addresses armor types 1 to 5 with halfword offsets `+0x106` through `+0x10e` within the character block. The grid index calculation is `page × 100 + row × 10 + column`. The native capacity check must admit the chosen cell. Unoccupied entries, unsupported kinds and mismatched equipped indices are refused. Appearance code never substitutes a donor ID into the item the game uses for skill, damage, ammo, attack or save calculation. [AS002–AS004, AS009]

## Catalog discovery

The first head prototype enumerated 987 JPN head definitions, including 977 named records, nine dummy positions and the no-equipment index. Flag `0x40` aliases were compared using the male/female model pair. Every excluded alias had a corresponding included pair. The remaining 895 selectable head IDs maintained separate identities even if two choices shared a model. Family joins checked the native model family, class, rarity, variant flags, label prefix and a legal member for the same body part. If a unique join was unavailable the associated cell stayed empty. This technique does not identify crafting unlocks or complete event provenance. [AS002]

The five-part expansion produced 933 family rows and 4,373 populated cells, including 58 pieces uncovered by the earlier head-first grouping. A six-row scroll view showed rank bands and the five slots. A weapon picker then opened only for the equipped kind. JPN's weapon definition pointer arrays were `0x00f391dc` for 40-byte records (types 11, 12 and 16; grade at byte 4), and `0x00f391a4` for the 24-byte records (grade at byte 19) for other types. Model archives, usable definitions and nonempty labels were checked. The first broad weapon list contained 2,786 entries and 1,423 distinct within-kind model IDs. Shared model numbers across different weapon kinds do not imply identical assets. [AS003, AS004]

The next catalog stages included relic appearances, sex-specific rows and revised search metadata. Later pinned inputs reported 1,015 JPN armor family rows and 2,783 weapon entries; the Western lists contained 4,734 armor pieces in 994 rows and 2,740 weapon choices, 432 of them relics. The mature lists include compatible unowned choices. Rarity bands group 1–3, 4–7 and 8–10 for convenient browsing, with separate relic choices. The numbers belong to catalog versions, and an entry count and a model-pair count have different denominators. [AS005, AS013, AS016]

Integration.14 called the original relic-armor classifier `0x002ef088` for each named definition. A 40-byte definition has zero-based rarity at byte 5, with bits `0x40` or `0x80` of byte 6 qualifying as relic. Earlier aliases were shown separately, yielding 4,783 named armor definitions including 1,660 relic pieces in 332 complete rows. The weapon catalog contained 432 visible relics and 2,351 ordinary choices. Three identical-model aliases remained valid base IDs for restoration. [AS005]

The independent shape experiment validated mesh strides, indices, vertex count and bounds across 2,128 model components in 1,423 available archives. It compared indexed position sets of each relic against all available non-relic models of the same class at a tolerance of 0.001 model units, ignoring order, duplicate positions, UVs, normals and material. A second measure centered each set, normalized its longest axis, and sampled extremal points along 26 directions. Twelve relics had position matches in the full mesh comparison; removing components whose descriptor byte `+11` was `0x44` increased that number to 31. The flag's exact rendering role remains unknown. This supports visual-geometry variation and careful alias identification without establishing visible color, animation or asset equivalence. [AS005]

The armor and weapon definitions are independent of saved equipment records. The shared map converts real item kind plus donor definition ID to the appropriate native model. It must check bounds and sex-dependent armor eligibility. A zero model can mean that a native piece intentionally has no mesh and is not in itself a dummy record. The initial 40-byte chest comparison showed model 366 for the male Ark X ID 546 and female Philia X ID 547 in different sex fields. The flags allow one sex. The prior unfiltered catalog offered the inappropriate variant and the native resolver rejected it. [AS002, AS004, AS006]

## Native renderer request ABI

JPN avatar parameters `+0x34` supply the low sex bit at `0x00af39bc`. The regular equip refresh `0x00af3944` receives a genuine armor item. The weapon refresh `0x00af3d38` copies the genuine record into pending weapon storage at avatar parameters `+0x1dc`, while the active weapon record sits at `+0x1c0`. `0x002ec1d4` is the model-read interception. Pending and active lookups have different admissible return addresses: pending `0x00648048`, `0x006495b8`, `0x00649660`, active `0x002d1fec`. The handler checks the exact record pointer and local actor/parameters before projecting the donor. Ordinary model callers retain their native lookup. [AS004, AS036]

An early linked test entered the original request builder at `0x006496b0` and captured arguments at `0x00647a5c`. It compared all 2,786 then-eligible donors. Both Charge Blade requests followed the donor, and Insect Glaive retained its original Kinsect request. Separate armor checks exercised 8,746 sex/definition combinations. The queue endpoint was modeled, so these establish the requests, with resource loading and geometry still independent. [AS003, AS004]

In the mutable inventory, changing equip position during a box visit requires resolving the current binding from the real item. The formal Feedback update tested immediate reads across all fourteen kinds and five armor types. The visual reader is independent of the actual equipment writer. See [identity.md](identity.md) for movement and progression, and [models.md](models.md) for the additional default-palette and audio readers. [AS016]
