# Read a monster command file without executing it

Use the [species lookup and slot study](binding.md) to choose a file. The original resource reader is FTF590. A loader can accept more cases than the measured stock data contains. The [reference parser](../../tools/enemy_scripts.py) deliberately enforces the narrower stock layout.

## How to walk the file

All offsets below are byte offsets. Read unsigned little-endian words within the decompressed member.

| Base | Offset | Interpretation |
| --- | --- | --- |
| Member | 0, 4, 8 | EMC with a zero byte, revision 0x20120804 and group count 23 |
| Member | 0x10 | Start of 23 group descriptors, 16 bytes each. This gives a fixed prefix of 384 bytes. |
| Group | 0, 4 | Entry count and directory position from the start of the member |
| Directory row | 0, 4 | Entry length including its end marker and payload position from the member start |
| Either 16-byte row | 8, 12 | Both words are zero in these files. Other uses remain unknown. |

Start at byte 384. In each group the directory starts at the current cursor. Advance past all of its rows before reading its first payload. Each payload starts on a 16-byte boundary and has zero padding to the next one. The next group follows the last padded entry. An empty group consumes no bytes. Reject a length beyond the member, an overlapping directory, an unexplained gap, an unknown opcode or trailing data. Check all arithmetic before allocating memory.

### Decode a command

Read an opcode only at a proven command boundary. FF there ends the entry. Otherwise use the [lengths](../../data-tables/ai/opcodes.tsv) for codes 0 through 0x91. If the count depends on the next byte, select the mode 0, mode 1 or other column. Move by one plus the operand count. A mode of FF is still an operand. The end marker must occur at the last byte of the declared span. Retain a partial final command as incomplete when checking an old recording. It cannot complete a file.

The native helper J12-16164 returns 255 for the out-of-range codes. Its result alone cannot distinguish a true interpreter terminator from an unsupported opcode. The [ARM11 tests](../../tools/monster_probes.py) compare 1,024 code and mode inputs per region. The parser and its [negative tests](../../../tests/test_enemy_scripts.py) work without an ARM library.

## What can be counted

Each region supplies the same 124 EMC members by archive and command key. The 123 numbered archives contain 74 distinct command keys and 69 distinct complete files. Each release accounts for 13,501 entries, 5,096 distinct entry bodies and 571,793 commands before the 13,501 end markers. Count an entry shared by several archives once per appearance when comparing these totals. The three regional copies provide port checks. Do not triple these figures when counting different scripts.

| Table | What a row means |
| --- | --- |
| [Resource keys](../../formats/enemy-keys.tsv) | One numbered archive and command key. `requested` identifies the resource selected through the tested bundle. Archive 24 also includes key 83. `content_class` groups byte-identical complete files in this release. |
| [Programs](../../formats/enemy-programs.tsv) | One group across all members. `members` counts nonempty directories. `empty` counts one-byte entries. `length` includes terminators and excludes padding. Groups 15 and 22 contain no entries. |
| [Opcode census](../../formats/enemy-codes.tsv) | Static occurrences, including zero counts. End markers have their own role. 116 regular codes occur. Opcode 0x19 appears 38 times even though the historical sample lacked it. |
| [Totals and comparison](../../formats/enemy-summary.json) | The denominator for each count. In the comparison section only, historical records include complete end markers. |

The command 0x00 has 597 distinct group and action operand pairs across this set. At 0x14 the one-byte operand fits program 1 in all 143,497 instances. For 0x20 the operand fits program 0 in all 4,328 instances, all inside program 0. Count each ordered source program and entry, destination program and entry once per member to obtain 32,453 possible direct links. Repeated command positions can point to the same entry. This graph does not track branches, virtual conditions, recursion limits, probabilities, action admission or runtime frequency.

## Check your inputs

With Python 3.12 run the first two commands on a plain checkout. For the full test supply your own [six verified title containers](../../formats/inputs.tsv) and the code paths from [the private configuration](../../../docs/rebuilding.md). The tool walks effective archive directories, reads parameter and command members in memory, checks both Western builds against the Japanese file set and compares the four generated summaries byte for byte.

```text
python -B knowledge-base/tools/enemy_scripts.py
python -B -m unittest discover -s tests -p test_enemy_scripts.py
python -B knowledge-base/tools/enemy_scripts.py --titles PRIVATE_TITLES --config PRIVATE_CONFIG.json
```

[Recovered file boundary](capture.md) · [Resource loader and header details](../file-types/world.md) · [Measurements](findings.tsv)
