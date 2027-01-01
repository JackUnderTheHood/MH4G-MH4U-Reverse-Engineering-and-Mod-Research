# Find a setting by its registration

Follow J12-21251 with the device in R0 and an empty property collection in R1. There are 16 entries, 11 of them plain method pairs. Each pair identifies its own device, reader and writer. This makes the setting name recoverable even when the callback starts in the middle of an old catalog range.

| Offset in a 56-byte node | Meaning in this experiment |
| --- | --- |
| +0x00 | Name pointer |
| +0x04 | Type in the low half and flags in the upper half |
| +0x08 | Method owner for the plain pairs |
| +0x0C, +0x10 | Getter and zero adjustment |
| +0x1C, +0x20 | Setter and zero adjustment |
| +0x30, +0x34 | Next and previous node |

For these eleven pairs the packed type is `0x800003`. J12-00847 builds the paired descriptor. J12-04980 copies just the first 48 bytes, attaches a new node and changes collection +4. Traversal from there visits the newest first. Reverse it to compare registration order. J12-04978 takes a recycled node before drawing from fresh storage. The initial 2,048-node span occupies 0x1C000 bytes. The next slab requests a 16-byte header and 1,024 additional nodes.

Do not call every value at +0x0C as a function. J12-22254 registers 43 properties for the scene filter. The first five point inside the supplied object. Eight directional endpoints point to consecutive words at +0x5C through +0x78. In the other tested builders J12-00848 and J12-00849 some words retain their previous values. An unused word can still look like a pointer.

The [property test](../../tools/property_probes.py) follows each chain, changes the object address, checks both directions of insertion and verifies all [33 regional rows](../../regional/display-controls.tsv). To investigate a setting start at [the requested and applied flags](settings.md).
