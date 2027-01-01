# Follow a monster selection to a page

The selection position chooses one of 123 eight-byte rows. The first byte is the species code used for the [name and description banks](../lexicon/names.md), icon selection and profile readers. The selection position can differ from that code.

| Path | Page bits set from a clear word | Requests |
| --- | --- | --- |
| `J12-12195` | 0, 2, 4, 5 | Fixed banks six and seven, final option one |
| `J12-12194` | 0, 2, 4, 6 | Name, optional icon, statistics and labels, final option zero |
| `J12-12160` | 0, 3, 4, 5 | Two tip records from bank eleven |

At the statistics page only, an all-ones input takes a separate blank path. The test requires no name or icon lookup in that case. The normal icon helper copies a temporary index table. A result of 127 suppresses the lookup and all six writes. The signed upper-bound check does not protect a negative index.

For a normal statistics row, byte one plus 22 gives the first label, except for species code 28 which uses record 20. The second label uses byte two plus eleven. Byte six picks the [count presentation](numbers.md). Byte seven controls the [size rows](sizes.md). They can differ. In the tested tables, 86 rows have neither flag, 30 have both, six have only the first and one has only the second.

Each [test](../../tools/notebook_probes.py) starts with synthetic handles. Populating the profile changes the presentation requests. It gives no evidence for unlock conditions, the values on any real save or the screen layout.
