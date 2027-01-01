# Follow both groups from one transform member

A member occupies 304 bytes. Use [the allocation evidence](../generators/transforms.md) before reading it. The owner pointer is at `+0x100` and the transform descriptor at `+0x104`. The first two 64-byte areas contain output matrices.

The first stored transform uses translation `+0x80`, key `+0x8C` and quaternion `+0x90`. The second uses `+0xA0`, `+0xAC` and `+0xB0`. The local helpers supply translation and matrix in different outputs. `J12-02992` can also sample animated inputs. The earlier [shoulder study](../valor/presentation.md) describes a particular use of this general mechanism.

## Compare a pair of attachments

Give the owner scale (3, 1, 2) and the member scale (2, 0.5, 0.25). The combined factors at `+0xE0` are (6, 0.5, 0.5) and the maximum at `+0xFC` is 6. The position tests keep both rotations at identity to isolate the contributions.

| Input | Primary | Secondary |
| --- | --- | --- |
| Local position | (4, 9, 10) | (1, 7, 8) |
| Parent position | (101, 51, -5) | (10, 20, 30) |
| Position for identity parent basis and option zero | (105, 60, 5) | (16, 23.5, 34) |
| Position for parent scale (2, 3, 4) and option zero | (105, 60, 5) | (22, 30.5, 46) |

The options are the four-bit selections at bits 20 and 28 of `+0x10C`. Changing both to two removes the additional parent scale from the secondary offset. If the corresponding attachment selection at bit 16 or 24 equals three, the owner lookup is skipped and the controlled output keeps the local position. If member `+0x110` bit six is clear, the second result repeats the first.

The mirror gate requires owner `+0x118` mask `0x04000000`, owner `+0xF0` mask `0x00800000` and member `+0x110` mask `0x100` together. The resulting `0x400` bit is also cleared when a condition is lost. The local path reverses Y and Z after extracting angles. The attached position test sees the X contribution reverse. Do not apply the same sign change blindly to all three vectors.
