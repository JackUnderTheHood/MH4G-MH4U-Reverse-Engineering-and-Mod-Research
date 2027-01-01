# The 108-byte actor record

`J12-16015` uses the same inner key and [part packing](large.md). The layout diverges at `+0x28`. Angles come immediately after the additional position component. Compare the [field rows](findings.tsv) from `SGF055` through `SGF079`.

## Which amount was copied

| Raw species selector | Source or side effect | Body offset |
| --- | --- | --- |
| 24 or 110 | Manager halfword at `+0x32C` replaces state `+0x7976` | `+0x3E` |
| 24 or 110 | Widen manager byte `+0x32E` in place of state `+0x7A76` | `+0x42` |
| 83 or 111 | Consume the signed halfword at manager `+0x334` and clear it in place of reading state `+0x528` | `+0x5A` |

For the last case the helper returns a signed value and the body keeps only its low half. Reading the manager **after** assembly can give zero even though the body contains a nonzero value. The test uses distinct nonzero inputs plus neighboring species controls.

Current HP sits at `+0x60`. The pair at `+0x50` comes from two float timers converted toward zero. The entry also transfers the blast buildup at `+0x4E` and the poison step value at `+0x54`. This is a copy of current state. No damage arithmetic is implied.

Five independent tests contribute to `+0x38` before a virtual call. The byte at `+0x68` is true if argument five equals one, the session comparison succeeds or handover stage equals five. In session mode one, compare the two signed identifiers at `+0x2E` and `+0x2F`. Other tested modes compare two words at `+0x87B8` and `+0x87BC` on the supplied object. Test all alternatives before giving that byte a player-facing name.
