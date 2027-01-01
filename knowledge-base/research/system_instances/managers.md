# From a manager name to the correct field

Each address below is a cell that received the supplied instance pointer. Dereference the cell before applying an object offset. Check the class and lifetime first. A system object and an individual actor have different layouts.

| Class | JPN cell | USA and EUR cell | Independent context |
| --- | --- | --- | --- |
| `sQuest` | `0x00F9FB1C` | `0x00FBEFFC` | [Active quest and counters](../quests/state.md) |
| `sGameControl` | `0x00F976B8` | `0x00FB6B7C` | [Frame admission](../frame_dispatch/entry.md) |
| `sUserData` | `0x00FB02A8` | `0x00FCF7EC` | [Quest storage](../qol/07-guild-quests.md) |
| `sEnemy` | `0x00F12214` | `0x00F32004` | [Monster manager](../monsters/objects-lifecycle.md) |
| `sPlayer` | `0x00F98F08` | `0x00FB83E8` | Player manager publication, with no local actor selection test |

## Three different shifts in one object

The allocation for `sQuest` grows by `0x808` in Western programs. The notice suppression byte from `HGF012` moves by that amount, from +0xDD69 to +0xE571. The active quest code from `QNF031` moves by four bytes. The dispatch pointer stays at the beginning.

In Japan the constructor clears four bytes at +0xAD4C. Both Western programs clear two bytes at +0xAD4C and four at +0xAD50. The setter and its readers identify the quest code. These different write widths corroborate the [terrain input discrepancy](../quests/terrain-policy.md). An occupied quest cell skips the watched stores, including the notice byte.

## A zero can be misleading

The `sGameControl` admission byte receives its own one-byte store at +0x2F0D or +0x2FB1. In Western programs the old Japanese position is also zeroed, as part of a wider word. `sUserData` clears words at both candidate temporary prefix offsets. Use the character owner and the verified [Q22 layouts](../qol/07-guild-quests.md) before choosing a position. A bulk fill does not identify a field or validate a saved record.

In [system writes](../../objects/system-writes.tsv), `offset` is the watched byte and `begin` is the start of the last store covering it. Numeric offsets and values are in decimal. A blank PC means there was no such write. The occupied test follows a previous successful creation, including for objects that replace the published pointer.
