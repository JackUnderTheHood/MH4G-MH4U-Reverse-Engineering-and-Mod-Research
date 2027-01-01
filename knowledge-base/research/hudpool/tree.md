# From LYT records to a runtime tree

`J12-18998` reads a validated layout into private memory. It relocates three section positions, texture names, node names and any text positions. For each group it installs a pointer in the final index. The independently reconstructed bytes agree for the [complete effective population](stock.md).

The builder walks variable records until tag 255. Ownership changes at tag 2. File depth is a word at byte four. In a runtime link it becomes a byte at `+0x11`. The low byte at `+0x10` is a different vocabulary.

| File tag | Bytes | Runtime result |
| ---: | ---: | --- |
| 0 | 108 | Kind 0 ordinary leaf |
| 1 | 56 | Kind 1 group |
| 2 | 40 | Owner at depth zero |
| 3 | 124 | Kind 2 text link followed by a kind 1 group link |
| 4 | 48 | Kind 3 rectangle |
| 5 | 136 | Kind 4 extended leaf |

The cursor workspace stores the owner, five lower levels, current depth and next owner position. The sequence `1, 2, 2, 3, 1` checks a first child, a sibling, a deeper descendant and a return to the root level. The final return clears the unused cursors. A group and text partner can be at the same depth. Check the payload address to establish which transform belongs to the text.

A tag 4 payload carries two coordinates, two dimensions, two multipliers and an anchor byte. Divide modes 0 through 8 by three. The quotient selects how much of the scaled width to subtract, and the remainder does the same for height. Values 0, 1 and 2 mean all, half and none. Mode 9 follows the default of subtracting neither. Negative height reverses the two Y coordinates.
