# VFT1 reversible quest edits

Read the [regional callback warning](../quests/terrain-policy.md) as well. Correct VFT1 contents do not guarantee correct stage admission in v1.2.8.

Flattened Terrain changes static floor data and also has to move selected quest placements. A VFT1 file describes the latter. It belongs to the mod. The original quest member still uses the native 0xA0 and v005 header. The separate [SBC and spawn study](../maps/) explains the floor, collision and quest evidence. EXF030–EXF034 document the additional checks.

## Decode

Read little-endian words. At offset zero expect ASCII VFT1 (0x31544656), then a u32 record count. Start the first record at byte 8. There is no outer bank, implicit padding or global column of edits. Each seven-word record owns the edit tuples immediately after it. Advance by 28+12n at each step.

| Record offset | Meaning |
| --- | --- |
| +0x00 | Quest ID, compared with the low 16 bits of the member word at +0xC0 |
| +0x04 | Stage, compared with the member byte at +0xC4 |
| +0x08 | Exact uncompressed member length |
| +0x0C, +0x10, +0x14 | Three expected member words from +0x28, +0x2C and +0x30 |
| +0x18 | Number n of edits, 1 through 50 |
| +0x1C | Start of n triples of u32, each containing a member offset, the old word and its replacement |

The [reader](../../tools/mod_formats.py) checks the current release profile. Require a file below 0x8800 bytes, unique quest IDs, stage in 1, 2, 4, 5, 15, 17 or 18, a word-aligned member of 0xC8 through 0x2800 bytes and strictly increasing aligned edit offsets from +0xC8 to length−4. Reject a redundant replacement or trailing bytes. These are the reviewed encoder and route constraints. No other authoring mode is implied.

## Apply or revert

Verify the native header, length, stage, quest ID and all three expected words. Check **all** edit positions before changing a byte. Every word must match its original state or every word must match its replacement state. Reject a mixture. Stage the requested state in a copy. A repeat application must produce identical bytes. Reversal must recover the original member byte for byte. The table has no embedded checksum. Verify the surrounding route and package separately.

Use [the original transfer tool](../../../terrain/shared/transfer.py) for generation and the [independent checker](../../tools/check_vft.py) for the release comparison. A route can be correct in isolation yet unsafe to combine with a different floor or spawn overlay.

## Scope and reproduction

The [comparison matrix](../../formats/terrain.tsv) records the effective archive and table hashes. Each of six v1.2.8 packages has two tables. Quest00 has 126 records from 207 members and 1,976 edits in 27,248 bytes. Quest01 has 179 from 301 and 2,300 edits in 32,620 bytes. The Japanese tables differ from the corresponding Western tables. USA and EUR agree for these routes. Repeated platform and regional instances count as 1,830 row checks, not 1,830 distinct quests.

```text
python -B tests/test_mod_formats.py
python -B knowledge-base/tools/check_vft.py --titles TITLE_ROOT --packages JPN_A.zip JPN_L.zip USA_A.zip USA_L.zip EUR_A.zip EUR_L.zip
```

Replace the placeholders with a private unencrypted title directory and the six original ZIPs identified by [their hashes](../../regional/packages-128.tsv). ZIP order is immaterial. The program reads just the necessary effective quest members and VFT1 entries in memory after identifying the packages. Use `--json` for machine output. This checks reversible words. It makes no claim about movement, quest completion, crowding or the final screen.
