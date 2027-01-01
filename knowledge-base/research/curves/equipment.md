# From an equipment track to its node

Start at the motion list handle at `+0x27C`. On the measured linked-service path the caller supplies a model selector and bank index. The model base lies at collection offset `0x5BF8` plus selector times `0x10F8`. Keep this stride separate from the **168-byte node stride**.

Use the top byte of the descriptor's first word as a source key. Read the remap pointer at model `+0x228`. A result of 255 skips the write. Otherwise select a node in the array at `+0x224`. Byte one of the descriptor chooses the destination.

| Selector | Node offset | Measured write |
| --- | --- | --- |
| 0 or 3 | `+0x58` | Four rotation components |
| 1 or 4 | `+0x78` | Three words, followed by zero |
| 2 or 5 | `+0x68` | Three words, followed by zero through a setter |

The [controls](../../tools/curves_probes.py) set a nonzero fourth input and initialize the entire node array to a known byte. They distinguish a cleared fourth lane from a copied input. They include an out-of-range bank slot, absent handle, negative position, missing remap and selector six. Check a real model and its socket ownership independently. Similar model fields alone do not identify the shield, an attachment or the trajectory on screen.
