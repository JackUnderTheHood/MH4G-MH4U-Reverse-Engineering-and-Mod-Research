# Follow one unit through the packet

Use a separate token interpretation for the unit group. The lowest 12 bits identify the selected unit. Bits 12 through 21 and 22 through 31 are the two dependency positions. The higher position identifies the primary pointer. With no primary object, the call clears that pair of cached pointers.

The synthetic packet has a 62-word base cost on a cold call without a changed prelude. The test can add a marked four-word prelude and eight control words. These are selected cases, not a fixed price for every frame.

| Selected unit | Extra words on the ordinary cold route | Control |
| ---: | ---: | --- |
| 0 | 18 or 20 | The test changes the primary word at `+0x58` and checks the extra pair. |
| 1 | 12 | The packet supplies separate primary and secondary references. |
| 2 | 12 | This exercises a different unit with the same length. |
| 3 | 928 | The primary reference at slot 12 supplies its table at `+0x7C`. |

The conditional prefix uses its own mode in the low three bits at consumer `+0xCCC`. Only three admits the 52-word group. Position 43 remains untouched. Do not add the maximum of every branch to a measured trace without checking which tests ran.

## The seven source intervals

`J12-21269` takes a table in R3. For interval `j` from zero through six it reads a leading word at `0x34 + j * 0x200` and an adjacent 508 bytes. The last read ends immediately before `+0xE34`. The test varies the initial position, including the historical 862-word prefix, and uses a different value in every source word.

The append reserves 928 words and writes 920. Relative to its beginning, the eight retained positions are 7, 139, 271, 403, 535, 665, 797 and 927. They are not guaranteed zero. An 862-word prefix plus this append requires 7,160 bytes before any later work.

A separate table helper, `J12-21283`, retains pointers per selector. On a cold call it reserves 262 words. A newly supplied pointer can replace the previous one without data emission when both leading words are equal. When the keys differ, the earlier of the two recorded boundaries is rounded down to an even word. Only the required suffix is transferred.
