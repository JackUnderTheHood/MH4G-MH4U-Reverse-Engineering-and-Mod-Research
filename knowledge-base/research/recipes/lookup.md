# Which pairs are real recipes?

An address limit in a plugin can extend past the object it protects. Recover the table from the native readers before using it to size a tool.

| Recovered base | JPN | USA | EUR |
| --- | --- | --- | --- |
| Eight-byte recipe rows | `0x00F0BEE2` | `0x00F2BCD2` | `0x00F2BCD2` |
| Four-byte ingredient groups | `0x00F0C422` | `0x00F2C212` | `0x00F2C212` |
| Four-byte item pairs | `0x00F0C532` | `0x00F2C322` | `0x00F2C322` |

All three addresses come from the corresponding program. The [stock tests](../../tools/recipe_probes.py) recover the code and compare literal references and calls before they read any rows. Both Western builds happen to use the same three data addresses. Their code still needs separate verification.

## Independent bounds

1. RCF001 orders two valid IDs and checks bit `0x20` in the item byte at offset two. The stride here is 20 bytes. From zero through the highest ingredient used, the bit selects exactly the same 128 items as the independent pair list. RCF002 accepts all 128 in the test.
2. The smaller ID selects one of 68 ingredient groups. A group holds a 16-bit ID, an unsigned byte count and a byte starting index. The indexed runs begin at zero and cover 168 consecutive rows with no gaps. The very next bytes belong to the group table itself.
3. RCF003 and RCF004 read a separate pair list. All 168 pairs resolve to distinct rows. Reversing their arguments yields the same pointers. The list ends in an all-ones word. Validate indices before calling. The negative control substitutes an empty pair in a private CPU instance.
4. In a row the second ingredient and output are halfwords at offsets zero and two. Bytes four through seven select the base percentage, output distribution, character bit and rate flags. See RCF020–025 and [the rate study](rates.md). The 168 bit indices independently cover 0 through 167.

## Discovery and capacity

Resolve the current save owner before reading it. The active character is at owner offset `+0x58` in Japan and `+0x5C` in the West. The tested recipe bits start a further `+0x11E` into the character. For index `i` take byte `i >> 3`, mask `1 << (i & 7)`. The 168 observed indices need 21 bytes. This is a measured span, not a declaration of any larger save field. All 168 synthetic cases set one bit twice and read it back. Neither neighboring guard changed.

The capacity helper RCF009 has a different input. It receives the character in R1 and tests the word at `+0xF220`. Each of bits 6 and 7 adds 100 to a starting count of 1200. This describes a capacity calculation, without establishing which flags a particular save can attain.

Keep QF105 as evidence of the earlier **plugin** bound. RCF014 gives the native bound. No player file is needed for either check.
