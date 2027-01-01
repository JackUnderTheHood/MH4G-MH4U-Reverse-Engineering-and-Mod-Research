# What changes when the HUD toggles a group

The updater receives a group number, an array of eight-byte descriptors, its count and a visibility value. For the three stock calls the counts are 5, 5 and 7. A descriptor pairs a type with an index. A synthetic call with no header still visits the requested members.

| Type tested | Pair address relative to the bank | Visibility bit on the node |
| --- | --- | --- |
| 2 | `0x10 + 8 × index` | `+0x24`, mask `0x01` |
| 1 | `0x40 + 8 × index` | `+0x58`, mask `0x80` |

Read the handle at pair `+4`, then the node at handle `+8`. Check the existing queue link at handle `+12` independently. A nonzero link gets the byte 3 at `+0x12`. With no link, the updater calls the [queue operation](../operations/README.md) recorded as OPF009. The replay catches that request before allocation.

Showing a header asks for order (1, 24), except group 3 which asks for (1, 21) and placement. Hiding it omits both follow-up requests. The tests vary header presence, link presence, descriptor count, visibility and group, and protect a neighboring flag. Check the underlying [frame](frame.md) for eligibility. Membership and amount changes are CPU evidence only.
