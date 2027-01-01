# Select the active camera before computing a direction

The high mask byte at owner `+6` supplies eight choices. For index `i` try the pointer at directory `+0x1C + 424*i`. An enabled but empty slot does not stop the search. The first live enabled camera wins. With no matching pointer the selector leaves both matrices unchanged.

Member `+0x110` mask `0x1000` requests the adjustment. Mask `0x2000` chooses the point route. It reads three floats at camera `+0x40` and another vector at `+0x50`. For the first vector subtract the group origin to obtain the facing direction. This convention runs opposite to [mode nine](orientation.md). With mask `0x40`, the second group is reoriented from its own position. Otherwise the first result is copied to both groups.

## A scale exception

The point helper measures the incoming row lengths. For an ordinary oblique direction and a diagonal basis of lengths two, three and four the new rows retain those lengths. Move the point exactly to the origin. The third row is now used directly before applying its original length again. The test sees a third row of length **sixteen**. Do not assume that a zero direction is neutral.

The [180 direct camera cases](../../tools/basis_probes.py) vary mask, live pointers, group count and route. The other camera route calls a method at table offset `+0x48`. That method returns identity in the controls. Its projection and rendering consequences are open. For a separate view of camera fields see [the preview lens](../preview/lens.md).
