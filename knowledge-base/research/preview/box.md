# Why a larger box can still lack a preview

The home and compact routes enter the same constructor. The embedded state starts at menu `+0xE8B8`. The constructor clears 7,592 bytes and puts the mode at byte two of this state. The adjacent command group is initialized in both routes.

| Condition tested | Additional panel | Equipment camera | Extra observation |
| --- | --- | --- | --- |
| Mode zero | Requested | Runs | Local selection copied into the box |
| Mode one | Skipped | Skipped | State marker at byte ten is four |
| Mode two, synthetic control | Skipped | Skipped | Same marker is seven, like mode zero |

An item count change alone cannot restore the omitted calls. Check the [previous implementation and tests](../appearance/menus.md) for local-player selection at each hall. A call to the stock selection helper reads one shared slot even if the caller passes another value. That observation alone does not identify the human player in every scene.

## Distinguish an armed control from a held button

The rotation entry checks the mode and then queries a shared button mask. A nonzero halfword at menu `+0x97D6` prevents a positive mask match. A neutral sample arms rotation. With the latch set, bit 11 subtracts and bit 10 adds an integer amount from the timing scale times 512. Both can cancel. The accumulator is actor `+0xA358`.

This path and [the camera controls](view.md) write different objects. The [state tests](../../tools/preview_probes.py) exercise both and intercept the panel, command services, allocation and cue so they have no external effects.
