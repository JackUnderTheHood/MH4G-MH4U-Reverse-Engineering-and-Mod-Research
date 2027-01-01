# Recover an actor rotation without guessing the order

A tilted ring can come from the input pose, the way the owner keeps it or a later per-row adjustment. Read the [mounted root](../mounts/root.md) and the actor at the same update. The field at +0x38 selects an order. It is not an angle.

## Match the native pair

J12-14245 stores the rotation quaternion at +0x50. J12-24185 reads it and fills four floats at R0 from the actor in R1. The first three are X, Y and Z in radians, even when the matrix uses a different multiplication order. The fourth is zero. For row vectors the leftmost rotation acts first.

| Selector | Apply axes | Matrix reader | Middle axis |
| ---: | --- | --- | --- |
| 0 | XYZ | J12-24370 | Y |
| 1 | XZY | J12-24371 | Z |
| 2 | YXZ | J12-24372 | X |
| 3 | YZX | J12-24373 | Z |
| 4 | ZXY | J12-24374 | X |
| 5 | ZYX | J12-24375 | Y |

The [probe](../../tools/pose_probes.py) rotates unit vectors independently, constructs the native quaternion and checks the matrix produced by each route on 64 triples per order. It compares the VFP helpers for arcsine and the two-argument arctangent separately. Invalid orders 6, 7 and 65535 select a fallback with an injected zero vector. Do not rely on the value of an uninitialized fallback in another environment.

## Keep the input when the middle angle reaches a pole

Try two exact XYZW quaternions with order 4.

| Quaternion | Matrix element 9 | Recovered XYZ |
| --- | ---: | --- |
| (0.5, 0.5, −0.5, 0.5) | −1 | (π/2, 0, 0) |
| (0.5, −0.5, 0.5, 0.5) | −1 | (π/2, 0, 0) |

The matrices differ. Near a pole many sets of angles can describe the same orientation, so the test rebuilds each matrix before declaring a discrepancy. At this exact positive X pole the fallback uses matrix elements 8 and 0, which are both zero here. The reconstructed matrix loses a real difference. The negative controls match their originals, as do the other ten tested order and pole pairs. These are controlled limits, with no measured frequency during gameplay.

## Follow the owner one step later

J12-02672 checks the linked parent's state at +4, masked by seven. States one and two pass, including the supplied value nine after masking. On the root joint, modes zero and one take the parent basis. Mode two still moves the offset through that basis but keeps a local rotation. Mode three keeps the stored world position and local rotation. The first three rows at owner +0xB0 include scale from +0x60. The unscaled matrix at +0x120 carries the same translation at +0x150.

With an inactive linked parent the update drops the link and records bit 25 at +0x118. Inspect that word's low nibble next. Zero reaches J12-19149, one sets +0xF0 bit five, two reaches J12-19120 and three avoids both calls. A null parent from the start skips this loss path. Retain that control when reproducing a disappearing effect.

Continue with [the release's birth policy](anchoring.md). LQF001–018 identify the entry, field and boundary tests.
