# Why two gathering selectors disagree at a boundary

A tool that predicts a selected row must use the comparison made by the actual caller. With two weights of one, remainder one selects the **first** row in J12-11433 and the **second** row in J12-11440. The two inputs also have different record sizes and termination rules.

## Trace the resources

Start at the [placement study](../maps/placements.md). The manager supplies the IPS resource at +0x14 and a separate list resource at +0x18. Both refer to a backing buffer through +0x64.

1. J12-02478 takes the IPS section offset at +0x7C. J12-02479 uses +0x88. Each checks room R1 against the count at +0x68.
2. Add that section offset to the buffer. The room directory uses eight-byte records. Its displacement locates a group directory relative to the **same section base**. R2 selects another eight-byte entry there. The data offset in that entry is also section-relative.
3. R3 and the first stack argument point to the two outputs, address and count. An invalid room leaves both untouched. The native readers did not check the group index separately. Validate the room, both directories, the group, both counts and every multiplication before following a file offset.
4. J12-03445 uses the other resource. Here +0x78 is the section offset and +0x7C is a **count**. Option byte one selects a list. An out-of-range key returns zero.

See FTF637–656 for the file tables and WCF021–024 for the runtime readers. A zero length at a valid location still needs a separate rejection.

## Choose a position and an option

On the tested path, J12-11433 uses one remainder to select a 28-byte location. It sums the unsigned first bytes of the six-byte options and rejects a zero total. With the second remainder r it stops at the first cumulative weight **at least** r. A leading zero can therefore win when r is zero and a later weight makes the total positive. The test includes that case.

| Source | Destination in the node |
| --- | --- |
| Location +0, +12 and +16 | XYZ at +0x34, radius +0x4C and full height +0x50 |
| Location halfwords +20 and +22 | Separate words at +0x40 and +0x44, then zero at +0x48 |
| Location byte +24 | Mask at +0x56 |
| Option +1 | Resolved list address at +0x28 |
| Two signed bytes at option +2 | Signed halfwords at +0x30 and +0x32 |
| Final two option bytes | Classification at +0x54 and +0x55 |

The [node pool](gathering.md) has a separate activation path. These assignments alone say nothing about the eventual reward.

## Counterexample

J12-11440 reads four-byte records until a weight byte of 0xFF. It keeps a halfword sum and uses the first cumulative sum **greater than** the remainder. It returns a row address or zero. Require a terminator inside the validated buffer and reject sums that would wrap.

The two probes use synthetic groups, controlled draw values, missing resources, zero totals, invalid references and an intercepted member callback. The native remainder, position and list arithmetic run in all three original images. This establishes conditional selection, without estimating live probabilities or the distribution of the random source.
