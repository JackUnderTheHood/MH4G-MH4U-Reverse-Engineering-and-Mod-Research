# LANL version 5 layout animation lists

The class is `rLayoutAnimeList`, registered at member type `708E0028`. Use the measured list format here. A separately registered single-animation class has a different identifier. The [file inventory](../file-types/text.md) supplies the outer directory and resource reader.

All measured positions are little-endian and relative to the beginning of the uncompressed member. The [profile reader](../../tools/panel_links.py) checks five consecutive sections. Nonzero program positions appear in slot order.

| Section | Record width | How many |
| --- | ---: | --- |
| Header and slots | 12 then 4 | Count at byte 8, null positions allowed |
| Programs | 32 | One per nonempty slot |
| Direct descriptors | 16 | Sum of program counts at byte 12 |
| Keys | 16 | Sum of descriptor high halfwords at byte zero |
| Named ranges | 12 | Sum of program counts at byte 16 |

In each program the first three words point to the descriptors, optional data and ranges. The middle word is always zero in this population. The reader has code for another shape. Do not assign it the layout of a known section without a sample. The duration at byte 20 is unsigned. The final two words are a signed pair. Both are minus one or both describe an ordered subinterval.

Each direct descriptor has a packed control word, a key-array position and two lookup keys for the owner and node. The high nibble of the first byte takes values zero through three. Every observed key array starts at zero and increases strictly in whole-number float positions. It can finish early. A range row instead holds two lookup keys and two inclusive 16-bit indices into the direct array. Eleven programs have no direct tracks and still contain a nominal zero-to-zero range. Check the count before reading the first descriptor.

The effective files comprise 7,717 programs, 90,385 descriptors, 317,032 keys and 65,585 ranges. The parser requires exact boundaries and a final cursor at the end of each file. The CPU reader checks all relocated positions against predicted bytes. See [target checks](matches.md) for what remains unassigned.
