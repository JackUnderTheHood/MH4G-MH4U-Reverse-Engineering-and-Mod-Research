# Keep projected damage in the camera's coordinate system

Start with a matched slot, manager and draw time. In the [historical damage case](../damage/plugin-rendering.md), a renderer-driver transition value was read as if it came from the camera. An extra origin adjustment then placed two retained hits behind the camera. DF242–DF252 track those errors and the later comparison. The offline controls here test the algebra independently of whether a hit was visible.

## Apply the origin once

Write a row-vector view as a rotation R and a translation T. Call the frame origin O. The selected local view uses translation `T − O × R`. For a world point X, these two calculations agree.

* Use X with the original view.
* Use X + O with the locally adjusted view.

After the second calculation expands, the two origin terms cancel. With a nonzero origin, passing X unchanged to the adjusted view disagreed in the controls. Subtracting O from X again would add another error. Use W of one for a point and zero for the origin in the rotation calculation. Compare the four clip values before any perspective divide or screen rotation.

J12-19022 reads the transition factor at camera manager `+0xD9C`. The two view samples begin at slot `+0x98` and `+0x118`, the projection pair at `+0xD8` and `+0x158`. The controlled translation and projection scales interpolate for a positive factor. Negative and zero controls keep the first pair. The synthetic 1.5 case extrapolates. The tests establish neither a normal game value above one nor the result of blending arbitrary rotations.

## Common has a second coordinate path

J12-19051 takes Common and the active context. The tested reservation appears at context `+0x824`. If the selected slot has an object the first matrix uses the aligned combined address. Otherwise it is identity. The matrix at byte 64 comes from J12-19963. With width W, height H and near and far values N and F, the first two diagonal terms are 2/W and 2/H. The depth scale is 1/(N−F) and depth translation N/(N−F). The Common call uses zero and one for N and F.

When the object is present and context `+0x1BC` bit seven is set, the scalar at byte 128 is height times manager `+0xE04` divided by the values at `+0xDF4` and `+0xDF8`. J12-23942 receives a pointer inside the manager. Its local offsets are `+0x5C` and `+0x4C`. Distinguish this calculation from the published flag at byte 144. That flag also needs bit six of the [applied display word](../screens/findings.tsv). The positive width and height halves at bytes 132 and 136 truncate before conversion to floats. A width of 231 yields 115.

With a 40-word request, a byte at Common `+0xA8` becomes a word at output `+0x90`. Sentinel checks find the last twelve allocated bytes unchanged. Wait for the stores to finish before reading. The [probe](../../tools/matrix_probes.py) and LVF025–LVF044 bound these claims to CPU data. A matched hit time, viewport, eye and draw are still needed for a pixel claim.
