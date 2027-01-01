# How the game remembers a layered appearance

**Back up both your game save and the appearance file for the same character.** Restoring one without the other can leave the mod unable to match an appearance to the right item.

## What happens when you change equipment?

- Two sets that equip the same real helmet share its latest appearance. A set remembers the item's box position and decorations. Recalling the set will not restore a look you cleared.
- Two separate helmets can have different looks. If you move or sort identical copies, the game may have too little information to tell which is which.
- A preview or cancellation leaves the file alone. Applying or clearing a look writes to a separate MTG1 file. Changes to the actual character or equipment still need the normal game save. The switch file `MH4GMods-switches.bin` is separate again.

## Find the right file

Look in the plugin folder for the **same title ID and save slot**. MH4G uses `MH4G-transmog-1.bin` through `MH4G-transmog-3.bin`. MH4U uses `MH4U-transmog-1.bin` through `MH4U-transmog-3.bin`. File names and the inspection tool count from 1. Inside the file the game counts from 0.

## MTG1 version 1

The file normally holds two copies of the data, called banks. Each bank takes 45,048 bytes in little-endian order. A complete file takes 90,096 bytes. An interrupted write can leave one working bank.

| Bank offset | Data |
| --- | --- |
| `0x00` | Magic `MTG1` (`0x3147544d`) |
| `0x04` | Format `1` |
| `0x08` | Zero-based save slot (0 through 2) |
| `0x0c` | Nonzero revision, unsigned 32-bit |
| `0x10` | 24-byte native hunter name |
| `0x28` | Sex, represented by a 32-bit value 0 or 1 |
| `0x2c` | 1,500 item records, each 28 original bytes followed by a 16-bit donor ID |
| `0xaff4` | 32-bit checksum |

The checksum is FNV-1a over all bytes before the final checksum word. Its offset basis is 2166136261 and its multiplier is 16777619. The native implementation folds aligned zero-byte blocks for efficiency. All banks remain compatible with the same bytewise hash.

The reader checks the magic number, version, slot, nonzero revision, sex and checksum. It picks the newest valid bank, keeping the first on a tie. A signed 32-bit difference handles the revision counter wrapping around. Writers skip revision zero.

When you confirm or clear a look, the plugin writes to the other bank. It reads the result back and checks the revision and checksum before switching to it. If the write fails, the last confirmed look remains available. If only one bank is valid, the plugin uses it. If both are invalid, the plugin leaves the damaged file alone. It can start fresh if the file is missing.

## How the mod recognizes an item

Originally the plugin matched all 28 bytes of the item, the hunter name and the save slot. Later builds allow certain male and female armor counterparts, dye changes and removable decorations. They still check locked decorations, models, item categories and fields that should stay unchanged. These checks help prevent a replacement item from inheriting the old look.

| Feedback build | What changed |
| --- | --- |
| test.1 | Match moved items one to one within the same slot. Accept a changed hunter name only when other records support it. |
| test.2 | Follow valid upgrade paths in the smithy. Account for items that moved and changed at the same time. |
| test.6 | Use the same matching rules for the equipment box and title preview. |
| test.7 | Recognize more types of equipment growth. Prefer an exact match when possible. |

These builds still use MTG1 version 1. The extra information goes only in rows with no appearance assigned (donor ID zero). Earlier readers ignore those rows.

- **Character marker.** Byte `0xff` followed by ASCII `MT2` marks an FNV-1a hash of bytes `+0x18` through `+0x2a` in the character block.
- **Item hint.** Byte `0xfe` followed by the first four bytes of the current item helps distinguish a copy that has not moved and has no applied look. When both markers share a row, the hint begins at `+8`.

### Renaming a hunter

The slot and sex must match, the new name must be nonempty and the tracked item records must match exactly. If there is a character marker, it must also match. The plugin needs at least one matching tracked item with ID above 10 for a marked bank, or two for an older bank without a marker. It can then update the name on restore. A bank that fails these checks stays on disk until a deliberate new confirmation.

### Sorting and moving items

The plugin assigns each look to at most one destination. It keeps valid exact matches, favors observed equipped slots and stable moves, then checks possible upgrades. Read-only model and status screens can use this plan without saving it.

Identical items with no distinguishing information use a stable order. Replacing the character or making several unrelated changes at once can leave the result ambiguous. An appearance erased from both banks may be unrecoverable.

## Which upgrades can Feedback test.7 recognize?

These rules come from the Japanese game. The code checks the tables and flags separately for each title.

- Honing changes the two high bits of the halfword at `+0x12`, corresponding to the high two bits in byte `+0x13`. Other six bits and the previous low byte remain protected.
- Kinsect feeding may alter the four lane halfwords at `+0x14` through `+0x1b`, even without an increase in stored level. The recovered byte ceilings of 90 and 108 constrain identity matching and leave food costs to the game.
- Ordinary Kinsect progression follows the recovered two starting families and the level-dependent directed child table. Fixed entries preserve their native species. Weapon forge progression follows independent ordinary weapon child relationships. Unsupported combinations and downgrades are rejected.
- Bowgun attachment changes use bits 3 through 7 of byte `+1`. The other bits remain guarded.
- Relic polishing clears bit 0 of `+0x10` only for native eligible types. Relic weapon levels use the low byte at `+0x0e` and permit native increases through level 3.

The compiled tests checked 972 reachable pairs, 4,788 unreachable pairs and 310 cases that kept the same species per run. Further checks covered 2,600 weapon IDs and 3,315 non-glaive masks.

The [smithy review](source-history.md) checked the same weapon and armor upgrades in the Azahar and Luma3DS files for each region. It found no missing upgrade path in the cases tested.

| What the original games allow | JPN | USA | EUR |
| --- | ---: | ---: | ---: |
| Direct weapon upgrades | 1,926 | 1,911 | 1,911 |
| Armor entries with no level increase | 37 | 86 | 86 |

Those differences come from the original game tables. The final comparison used the correct table location for each region and left Feedback test.7 unchanged. Some armor entries use a schedule created while the game runs. The reviewers simulated those schedules.

These were offline checks with example records. In-game tests still need to verify the visible model, marker, sound, title preview and save/reload behavior after upgrades.

## File inspection

Use [mtg1.py](../tools/mtg1.py) on a copy of your file. For the first character use `--slot 1`. The tool reports which banks are valid, their revisions, which bank it would use, how many appearances are assigned and how many markers it found. It omits hunter names, original records, donor IDs and paths from the JSON. It never saves or converts a bank. See [the command example](../tools/README.md).
