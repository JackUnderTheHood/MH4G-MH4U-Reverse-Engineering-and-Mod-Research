# Direct text and its two state objects

Start with a two-word [handle](../lexicon/panes.md) and distinguish three calls.

| Entry | Arguments used here | Observable effect |
| --- | --- | --- |
| `J12-18859` | Handle, UTF-16 pointer, count, transform, stack inputs | Initialize a style window and forward the direct request |
| `J12-18912` | Node, owner, text, count, workspace on stack | Resize children and dispatch layout, or clear the list |
| `J12-18900` | Node, text, count, workspace | Copy values to the partner header, seed work pointers, expand the string and apply alignment |

The node points at state through `+8`. The style begins **another eight bytes** into that state. The wrapper places 400 and 240 at style `+0x28/+0x2C`, equivalent to state `+0x30/+0x34`. Neither position names a child.

The layout occupies the separate workspace. `J12-18901` initializes a pen, bounds, requested size, two colors, a font slot and two mode words. A selected font with nominal size 16 accepts both 16 and 16.5 for the tested axes. Truncating 15.5 gives 15 and triggers the mismatch path. The test uses a valid synthetic font.

Compare the [field records](findings.tsv) with the [character walker](../letters/lines.md). Layout `+0x70` selects alignment and its `+0x74` byte feeds an extent flag. The separate node state uses those two offsets for [pool counts](children.md). Using one base for both was an error in the earlier notes.
