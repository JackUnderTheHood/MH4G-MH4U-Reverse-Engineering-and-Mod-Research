# A visible item can have no decimal quantity

Use the selected item's 20-byte descriptor and the row state at the same instant.

| Condition | Observed action |
| --- | --- |
| Zero returned count or item type outside 1 and 4 | Clear the two text controls and three indicators on the tested blank route |
| Type 4, ID 124 | Request the item name, skip the amount and suppress the colored icon |
| Type 1, ID 87 | Fixed count 30 and a template request for key 88 in bank zero |
| Type 1, ID 88 with a nonzero count | Signed decimal through the [selected count path](count.md) |

The flag at item descriptor `+2`, mask `0x40`, selects a message for a qualifying amount. The byte at `+3` is the highlight threshold. For ID 88, 98 still uses the ordinary color in the matched test, while 99 takes the global highlight. The icon uses the palette index at `+5`. It can be present even when the decimal call never runs.

The first three of six descriptor indices select glyph handles in the bank at offset `0xB4`. The next two use the text bank at `0x14`. The last selects an optional highlight in the glyph bank, with 65 as a skip value. Both banks use an eight-byte stride. A text update follows its handle through `+0x14` before testing the queue link.

Check the [additional indicators](gate.md) independently. A selected category match, an equipment exception and a valid stock count can all give different answers. The test supplies label and queue endpoints, so the resulting icon flag does not certify a displayed symbol.
