# Which equipment slot changes?

Start from the character block, not the top-level save owner. See AF002–AF010 for the regional difference. `J12-21789` takes that block in `r1`, the box index in `r2` and an output byte pointer in `r3`. It reads the kind at `+0x173E + 28 × index` and clears the output. The read assumes a valid box index.

| Kind | Destination relative to the character | Change byte |
| --- | --- | --- |
| 1–6 | `+0x104 + 2 × kind` | Zero |
| 7–20 | `+0x104` | See below |
| Other byte | No assignment, return zero | Zero |

Valid kinds return one. For weapons, read the previously equipped index before changing it. The old and new records fall into two groups. A change away from the group {11, 12, 16} gives 1. A change into it gives 2. A change inside a group gives zero. Test this with two distinct box indices even when the item IDs match. The byte does not report a generic weapon swap.

The older AF019 describes the armor use. APF001 extends that scope. In `apparel_probes.py`, 21 old kinds, 23 incoming bytes and three indices give 1,449 cases per build. The fixture also protects the other six index halfwords. The helper does not establish unique ownership, outfit validity or disk persistence.

## Check the ID before copying

`J12-04264` returns an exclusive count. `J12-12841` rewrites the source ID in place when the comparison fails. It chooses zero for armor and one otherwise, including an invalid kind. `J12-04213` turns kind zero into slot 255. Reject an invalid kind **before** reaching either [refresh routine](pending.md). A normalized ID alone is unsafe.
