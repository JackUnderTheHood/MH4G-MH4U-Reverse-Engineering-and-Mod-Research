# Text, layout and keyboard resources

A message index, a text descriptor and a rendered glyph live in different tables. The [field inventory](../../formats/native.tsv) uses a separate base for each. The most useful first check is to compare the counts in the LMD header.

## LMD

Use little-endian 32-bit words. Offsets in this section are decimal byte positions.

| Offset | Meaning |
| ---: | --- |
| 4 | Measured version 0x1010B |
| 8 | Count of eight-byte index rows |
| 12 | Count of the next 16-byte rows |
| 16 | Count of 12-byte text descriptors |
| 20 | Start of the first directory, 36 |
| 24 | End of the first directory and start of the next |
| 28 | Start of the text descriptors |
| 32 | Upper bound for the text region |

The two counts at 8 and 16 differ in 279 of 364 Japanese files and 1,410 of 1,830 files in each Western build. A weaker check using the first count can still fit 359 and 1,805 files respectively. This is a useful false positive to keep in a parser test.

Use the word at 16. Each descriptor carries a file offset, length and capacity. Check alignment, both bounds in UTF-16 code units, and the terminating zero. The measured population has 62,586 descriptors for Japan and 310,692 for each Western build. The synthetic case has one key and two strings. The reader converts both string pointers. With the test callback returning one the expected version is 0x1010B. With no callback the synthetic header must use 0x1010A. This does not identify the callback's policy. See [the localization study](../resources/localization.md) for the specific equipment name extraction and mod-owned name file.

## LYT, LFD and LANL

LYT 0x70C uses an eight-byte texture directory, a variable node list and a final word index. Tags 0 through 5 occupy 108, 56, 40, 124, 48 and 136 bytes respectively. Stop at a word of 255. Validate each nonzero name position at node +12. A tag-0 node can have no name. The text position at tag-3 +20 can be zero when both lengths are zero. The counts at 8, 20, 24, 28 and 32 agree with tags 2, 0, 5, 3 and 4. The index at the offset in word 44 has four bytes per tag-2 node.

Use **tag 1 plus tag 3** for the transform count at byte 16. A text record makes an extra group. The earlier `count_1` control agrees in only 284 of 477 Japanese files and 1,368 of 2,268 files per Western build. Those are exactly the files without text records. See the [full population and native allocation check](../hudpool/stock.md) and the earlier [layout edits](../resources/layouts.md) for readback and overlap controls.

LFD version 3 has a 40-byte header and 20-byte glyph rows. Keys are nondecreasing. All three Japanese files have strictly increasing keys. Five of 15 files per Western build have repeats, ten extra rows in all per build. Keep their order. The synthetic font case also checks a value from a supplied context. A table match cannot prove the font cache is ready. LANL version 5 uses a directory of nullable offsets. A nonzero target has room for at least 32 bytes. Its full record width remains open.

## Software keyboard

The lower-case signatures skmt, skst and sksg all use version 1. The first uses a count of 20-byte groups. Each group has a count and four array offsets. The count sum equals the total at header +8. The reader converts the four array bases, then converts the individual entries in the first and fourth arrays. The middle two are not treated as extra pointers in this test. The style file uses 40-byte rows with a pointer at the beginning. The subgroup file uses 12-byte rows with a pointer at +8. These describe native keyboard resources. They do not describe a plugin's phonetic dictionaries or how an IME commits input.

## Western GUI family

The class keys are 0x22948394 for GUI, 0x242BB29A for GMD, 0x2D462600 for GFD and 0x07F768AF for GII. In USA and EUR, changing byte 0 or byte 4 of each minimal fixture rejects it. The admitted test values at +4 are 0x2150C, 0x10201, 0x10905 and 0x10000 respectively. No member with any of those keys was seen. They are program evidence only.

The GMD case has a 40-byte header followed by a title and a zero byte. The two group counts at 20 and 24 are 2 and 3. The string byte totals at 28 and 32 are 5 and 7. The word at 36 gives the title length before its terminator. Two eight-byte key records precede the two test pools. The reader preserves the keys, rebuilds the adjacent pointers to the first pool and constructs an array of three pointers into the second. This fixture uses ASCII. It cannot identify a required encoding for arbitrary text. Do not apply GMD rules to the LMD files that actually appear in the inventory.
