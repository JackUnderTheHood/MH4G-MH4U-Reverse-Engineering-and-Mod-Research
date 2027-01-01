# Which view gets a turn?

J12-19017 takes the scene camera manager, draw context, optional scene argument and requested group. The first camera slot begins at manager `+0x18`. Inspect eight slots at 424-byte intervals. Keep the slot index distinct from the byte in the slot that selects a screen side.

| Offset in slot | Admission check |
| --- | --- |
| `+0x10` | Enabled byte is nonzero |
| `+0x12` | Inhibit byte is zero |
| `+0x16` | Group equals the requested group |

The controlled tests use groups zero and one. The optional object at slot `+4` is independent of these three checks. Its absence can still produce a view marker followed by identity in Common. Distinguish a rejected slot from an admitted slot that later takes this path.

## Watch one slot

In the admitted cases context `+0x1BC` has side in bit zero and index in bits one through five. Keep the rest of that word. It also has a [program variant](../filters/programs.md). Three values from manager `+0xD80` move to context `+0xE0` with a fourth value of zero. Follow J12-19022 through [screen selection](../filters/sampling.md) and J12-11672 into the [view blocks](constants.md). The selected normal route reaches scene preparation and J12-19051. A pointer to Common is available before its last stores.

The [probe](../../tools/matrix_probes.py) separately checks all 256 combinations of index, enabled, blocked, side, requested group and object presence with one candidate at a time. It also checks all 256 active sets on each side. Different slot translations identify the order in the resulting blocks. With simple descriptors and no work from the substituted services, each admitted slot accounts for 512 bytes of view constants, a 144-byte marker, one list entry and a 160-byte Common reservation. The command cursor advances by 816 bytes. The entry uses a separate array. The last accepted slot owns the final Common pointer in the test.

These increments are a fixture budget. The historical [native observations](../damage/plugin-rendering.md) include scene work with additional bytes and entries. A real frame can change both numbers. See LVF001–LVF012, DF207–DF219 and CF128.
