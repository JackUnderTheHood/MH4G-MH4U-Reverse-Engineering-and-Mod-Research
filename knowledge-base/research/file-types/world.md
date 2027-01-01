# Archive identity, quests and scene data

## ARC v19

Check [the input hashes](../../formats/inputs.tsv) before reproducing the counts. Each region uses its own update first. These are effective files and member occurrences. They include repeated assets and localized copies.

| Region | Effective files | ARC files | Members | Member types |
| --- | ---: | ---: | ---: | ---: |
| JPN | 9,279 | 8,576 | 94,455 | 43 |
| USA | 11,429 | 10,592 | 112,419 | 43 |
| EUR | 11,445 | 10,592 | 112,427 | 43 |

The little-endian header starts with ARC and a zero byte, u16 version 19, u16 count and a zero word. An 80-byte directory row contains a 64-byte label, type key, compressed size, packed length and flags, and absolute byte offset. Take the low 24 bits for the expanded length. The observed high bytes are 0x20 and 0xA0. Keep the original flags, name bytes, order and every unedited compressed member.

All 319,301 members consumed exactly their declared zlib extent. For these inputs the first member begins at the next 32-byte boundary after the table. Each later one starts at the previous end. The last ends at the file boundary. A modified bank can have different padding rules. Check [archive editing](../resources/archives.md) before choosing an encoder. Placement alone cannot prove the dependency order that a live resource manager expects.

## Quest data

The observed member key 0x1BBFD18E selects `rQuestData` and gives the suffix `.mib`. All 508 members per build start with 0xA0 followed by the four-byte label v005. Their sizes are divisible by four and within 0xC8–0x2800. The three words at +28, +2C and +30 in hexadecimal are aligned in-file starts at or beyond 0xA0. Their complete nested meanings remain open.

The instance reader keeps the bytes at +64 and length at +68. An empty stream failed. A single byte and the mutated synthetic headers passed. Therefore validate the structure separately. The native resource, the 304-byte Guild Quest save record and the [expanded journal](../extensions/guild-editor.md) have different owners and lifetimes. A successful buffer load gives no permission to overwrite save records.

## Placement and collision

* IPS and IPL both have version 0x2003. In IPS the 52-byte header leads to three sections with the same area count. The first has 36-byte records. The middle has a second directory with 28-byte records. The third uses 20 bytes. Offsets at both directory levels are relative to that section's start. In IPL the 36-byte header leads to two sections with separate counts. Each list ends with an additional word of 255 after the counted words. The empty sections also fit these rules.
* The SIS path has version 6. For its placement arrays and transition predicates use MF101–MF115 in the [terrain studies](../maps/README.md). SAI uses version 7 and 26-byte records from byte 12. SCD has four count and offset pairs in separate arrays. The scheduler SDL header checks a program-side key. Changing the file key alone rejected the synthetic schedule. LCM has 256 nullable offsets. Keep the empty slots.
* The collision class is `rCollision`, suffix `.sbc`. The measured member tag is SBC followed by 0xFF. The reader tests the three letters and a separate version. A label ending in G00 is unsafe as a type test. For each region 143 of 148 such names belong to that collision class. The narrower ending `-g00` agrees for 143 of 143. Treat this as a naming observation. There is no separate G00 member type in the survey.
* Use the part counts and ranges in MF028–MF044. Each region has 625 mode-2 members with a single BVHC marker and one mode-0 member with one marker per part plus one. All occurrences have the same version. This is a structural count. Searching for a string cannot tell you where a tree begins. The zero-part test reads a 72-byte SBC header and a 64-byte BVHC header. Changing either tree identifier or version makes that test fail.

Grass has several distinct classes. `rGrass2Setting` begins with a count of eight. Its reader handles eight child objects after accepting the count. The resource signature column says `count-8` to distinguish it from an ASCII signature. PGRS and GRW have separate headers and stream tests. Geometry, wind units and placement policy are not identified by a header.

## Enemy links

The `.emd` resource contains a map directory at +48 hexadecimal. Each eight-byte row points to 16-byte room rows. Both lists use a first-byte 255 terminator. Counted positions require 12 bytes each. The bounds walk covers 14,894 position records per region across 110 members. This does not assign every record to a spawn event.

There is a separate lifetime change at +BC. All measured EMD files store zero there. In the synthetic reader, a manager call requests `rEnemyTuneData` in mode 1. Either result allows the empty test to load. On a returned resource, the reader holds it at instance +68 and writes its data pointer plus 16 into the loaded EMD at +BC. On a miss it leaves that link null. Only the supplied resource produces a matching manager release. Never serialize a runtime pointer back into EMD.

EMC command data has version 0x20120804 and 23 groups from byte 16. Each 16-byte group has a count and a directory offset. A 16-byte row's second word identifies the payload. The runtime reader turns each populated group into an array of pointers ending in null at instance +68 plus four times the group number. All 23 groups work with two synthetic entries. The 124 members per region contain 13,501 entries, including none in groups 15 and 22. Availability in the reader is independent of stock use. Neither count nor row order establishes action probability.
