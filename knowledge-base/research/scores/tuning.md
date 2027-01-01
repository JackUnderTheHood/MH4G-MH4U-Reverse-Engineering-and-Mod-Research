# Read the tuning data behind a monster's choices

Use the parameter key in [the command lookup](../../formats/enemy-keys.tsv). Match it against [the parameter index](../../formats/enemy-parameters.tsv). The numeric part of the command name is not a substitute for this key. EMD and ETD share a name in the same archive and have different type identifiers.

## Follow the pointers

All offsets in the file are little-endian bytes from the start of that decompressed member. Zero means absent only where an optional slot has been checked. The [reader](../../tools/enemy_parameters.py) checks spans and alignment before following a reference. At runtime the stock loader relocates these words, so adding the file base again would be wrong.

| Source | Follow | Meaning |
| --- | --- | --- |
| EMD +0x58 | Signed halfword at the referenced location | Seed for a lane clock. 106 records use 2700. Keys 103, 107, 108 and 109 use 3600. |
| EMD +0xBC | Initially zero in the measured files | A successful tune lookup supplies ETD data plus 16 here. The published parameter record begins eight bytes into EMD. |
| ETD +0x30 | Pair of references | Four distance cutoffs and optional seven signed words for [threshold increments](distance.md). |
| ETD +0x34 | Three references | Hunter, secondary and peer overrides for [score updates](accumulation.md). A present profile can have absent children. |
| Class profile +0, +4, +8 | Optional cutoffs, eight signed words and extra conditions | The additional conditions are class specific. The index records their presence only. |

There are 32 distinct sets of four threshold cutoffs. The fourth cutoff of key 73 is zero. Test the stored order, including equality, and stop on the first match. Sorting the numbers changes the answer. Keys 33 and 116 supply rate replacements. For the other 108 the threshold routine uses its defaults.

Thirteen hunter profiles and seven secondary profiles have their own bands and rates. Another 37 hunter and four secondary records have condition data only. Every measured peer slot falls back to the program defaults. The runtime override reachable from S+0x580 can take precedence. Check the live root separately.

## Verify the measurements

Run [the parameter tool](../../tools/enemy_parameters.py) with the same private title root and program configuration as the [command survey](../programs/commands.md). It accepts `--titles` and `--config` together. With no arguments it checks the retained counts and links. See SCF055 through SCF069 and [the regional totals](../../formats/enemy-parameters.json).

- Each version has 110 EMD and 110 ETD members. Corresponding uncompressed bytes agree. The native readers process every file in a controlled allocator and stream. The checks compare 671 selected EMD reference cells and 953 ETD cells per version, including absent ones. A synthetic manager supplies a tune handle for the linkage check.
- Whole files have their own bounded execution budget. The longest observed reader took 19032 steps for EMD and 1544 for ETD. Guard checks and balanced teardown still apply.
- Each version runs 1100 threshold cases and 180 additional profile cases. The latter isolate the bands with condition blocks disabled. The tests compare the native result to a separate calculation using the file values.
- The [synthetic tests](../../../tests/test_enemy_parameters.py) include a nonascending cutoff, absent and invalid references, signed values, duplicate keys and missing sentinels.

The tables contain derived facts. No archive, decompressed member or complete per-species tuning profile is required for the default checks.
