# Three ways to turn an effect

Use the exact entry, mode and starting matrix. The helpers here update rows at offsets zero, 16 and 32. None moves the origin in the last row.

| Entry | Input | Direction or lock |
| --- | --- | --- |
| `J12-18821` | Matrix and mode | Fixed X for 2 and 6, Y for 3 and 7, Z for 4 and 8 |
| `J12-18823` | Matrix, point and mode | Mode 9 uses the origin minus the point |
| `J12-18826` | Matrix, point and up vector | Point minus the origin, with row lengths applied |

For the first entry, modes 1 and 5 return without writes. The regular path forms two cross products. With a parallel input the helper changes which row supplies the first usable direction. A nonunit input on that fallback can leave one row with its old length. If both available rows are parallel to the locked axis, two output rows can collapse to zero.

For the second entry, mode 10 removes X from the direction and holds X fixed. Mode 11 does the equivalent for Y. Mode 12 fixes the last row of the basis to Z after calculating the first. Try an identity matrix and a point at (1, 0, 0). The first and third basis rows both become Z. The middle becomes zero. A successful call is therefore an insufficient test for an orthogonal basis.

## Rotation orders

`J12-00682` takes an output pointer, a three-angle input in radians and a selector. The orders are XYZ, XZY, YXZ, YZX, ZXY and ZYX, starting at zero. `J12-00686` accepts a quaternion and uses the corresponding angle extractor. Test the reconstructed rows, since quaternion signs and equivalent angle sets can differ. The order-four positive X pole reproduces the [known loss of orientation](../optics/rotation.md). Unselected orders copy an identity matrix or a zero angle vector in the two paths.

The [probe](../../tools/basis_probes.py) runs `J12-24717` to initialize the axes and fallback matrix. It compares regular results within 0.00001 per lane. The [ring comparison](../ring/orientation.md) describes why matching an orientation branch alone does not settle the rendered result.
