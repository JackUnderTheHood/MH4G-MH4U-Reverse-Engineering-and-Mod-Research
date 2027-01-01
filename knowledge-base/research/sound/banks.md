# From an SNDB group to eligible samples

A request selects a group by a **key**, then tests a **selector** and a **velocity** against the members of that group. A positive group weight adds another test. These operations answer different questions.

## On disk and in memory

SNDB version 11 has type `14B5C8E6` and suffix `sbk`. The first 20 bytes hold the four-byte signature and four little-endian words. After the version come the counts of groups, sample records and trailing records. The reader J12-03449 (FTF534) allocates three arrays. J12-03450 drops their references and storage (AUF009).

| Location | Rule |
| --- | --- |
| Group directory at byte 20 | 12 bytes per group. In the first word, the low 16 bits are the key. Bits 17 through 26 count samples. Bit 31 can suppress a repeat. Preserve all other bits. |
| Group `+4` | Starting ordinal on disk. At load it becomes a pointer into the 84-byte sample array. Check `first + count <= sample_count`. |
| Group `+8` | Total weight. All 35,804 effective group rows equal the sum of the weight bytes in the indicated range. |
| Sample data | Each record starts with a terminated source name followed by 80 bytes. The longest measured name before its terminator was 57 bytes. A loaded record starts with a four-byte source pointer instead, followed by the 80 bytes. |
| End of file | Eight bytes per trailing record. The member scan checks the end exactly. Their complete semantics are still open. |

The following positions refer to the **loaded** sample. To find the equivalent metadata on disk, subtract four from the offset and count from the byte after the name terminator. The request and sample tables have different bases.

- `+0x0C` is the weight. `+0x46` and `+0x48` are inclusive 16-bit draw limits. Measured positive weights form consecutive intervals with those widths.
- `+0x15` and `+0x16` give the inclusive selector range. Selector 255 bypasses that pair. `+0x20` and `+0x21` give the inclusive velocity range. The request callback caps velocity at 127 for selection.
- Bit zero of `+0x0A` marks a secondary row. A nonzero `+0x13` can cause an extra pass for matching secondary rows. Synthetic controls exercised both branches. Neither flag was needed for the observed stock populations.

### Why a count-based parser goes wrong

[The original scan](../file-types/audio.md) rejected the idea that the third group word was an ordinary length. At group level that formula overran 299 rows in Japan and 916 rows per Western program (AUF120). Several failures can share one file. J12-23269 uses the value to bound a draw. Both the group size and total weight are now independently testable.

For weights 2, 3 and 4 the tickets are 0–1, 2–4 and 5–8. With the repeat flag and a history hit on the middle row, the draw has six possible positions. The iterator skips that row and adds its weight before testing later intervals. With only one weighted sample, a repeat can leave no selectable row. J12-24457 searches the preceding history entries, stopping at the cursor or a null bank. A zero group total skips the random draw. J12-19985 supplies a state update. The tests fix its return only to target particular draw boundaries.

## What the file population establishes

| Effective population | JPN | USA | EUR |
| --- | ---: | ---: | ---: |
| Banks | 3,234 | 3,569 | 3,569 |
| Groups | 9,968 | 12,918 | 12,918 |
| Sample metadata records | 51,629 | 75,257 | 75,257 |
| Weighted groups | 3,553 | 4,511 | 4,511 |
| Mode-one requests | 57,113 | 61,068 | 61,068 |
| Single range match before a draw | 52,829 | 55,406 | 55,406 |
| Multiple range matches | 4,272 | 5,650 | 5,650 |
| No initial range match | 12 | 12 | 12 |

[The metadata join](../../formats/sound-links.tsv) prefers the matching name in the same archive. In Japan 2,216 occurrences required a name outside the containing archive. All measured Western requests had a local candidate. The check compares the selected parts of the metadata. It does not assert identity of the encoded audio or runtime load order. One duplicate group key per region makes the first-match rule important.

J12-23266 and J12-23268 convert between an ordinal and a pointer. Neither proves membership. J12-23267 takes the first key match. J12-23269 visits eligible rows, hands each to a callback and stops at a refusal. Its result counts accepted callbacks. See AUF006–012 and [the tests](../../tools/sound_probes.py).

The second measurement grouped repeated identical selection conditions and tested both endpoints of each positive interval with empty history. It used 10,677 distinct conditions and 11,673 calls in Japan, then 10,932 conditions and 11,936 calls in each Western build. Endpoint tests include 17 calls without a callback per build. The denominator differs from the 12 initial empty ranges. These counts measure CPU paths. Audible delivery remains untested.
