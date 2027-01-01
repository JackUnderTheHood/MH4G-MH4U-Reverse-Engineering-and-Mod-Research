# What the text interpreter saves

The command path starts after [bank resolution and length measurement](../lexicon/records.md). `J12-18897` passes the request, command stream and **request plus 128** to `J12-18902`. That third argument points to a working layout. `J12-18904` also advances to this embedded layout and then enters the character walker.

| Command | Effect in the fixture |
| --- | --- |
| 1 and 2 | Expand a literal or a replacement. A zero-length replacement still consumes its slot. |
| 3 | Change the font index. The saved index is at request +0x11C. |
| 4 | Save six layout words at request +0xFC and build a new rectangle and dimensions. |
| 5 | Save the first color at +0x114 and assign a common color. Restore sets both endpoints from that one word. |
| 11 | Save the address of the line transition at +0x128 and stop this pass. |
| 16, 17, 18 | Assign alignment four, zero or one respectively. |
| 20 and 21 | Choose a literal using the first or second gate. |
| 22 | End the scan. |

For tags three through five, bit 30 selects restore. On tag four the six words at layout `+0x28` cover a rectangle and two dimensions. With an input of eight and the zero anchor they become 0, 0, 8, 8, 8 and 8. The undo pass restores the initial bytes. A leaf's scale pair at two numerically similar offsets has a different address.

On completion the indexed path writes the logical and requested counts. One option clears the saved stream. The other resets two working cursors. See [the direct tests](../../tools/typeset_probes.py) for the exact buffers, tag combinations and limits.
