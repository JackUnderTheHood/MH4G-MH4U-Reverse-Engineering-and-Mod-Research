# Which transforms the released ring keeps

The [original observations](../ring/orientation.md) describe a sloped actor, a measured source effect and several recipient revisions. The comparison here asks what the shipped 1.2.8 helpers compute if given specific poses. It cannot identify which pose the other game samples on every frame.

## Create the reference once

1. Use [the committed rotation](rotation.md). From the actor matrix take its translation and add 100 times the sum of rows one and two, numbering from zero. This rotates the local offset (0, 100, 100) with the actor.
2. `GpNativeParentV827::Inputs` adds the authored half-turn to Y. The single-precision value has bits `0x40490FDC`. Keep the original anchor. The [caller](../../../weapons/charge-blade/shared/src/gp_circular_effect.cpp) sets X and Z to zero on the new owner.
3. Use order four in the setter. Compare the output of `Make` with both native owner matrices in mode three and with unit scale. Change the parent matrix and the stored offset, then repeat the update. The original root still matches.

The [linked and native comparison](../../tools/ring_pose.py) applies step two's caller decision explicitly between helpers. Each profile covers 72 births, four bad actor inputs and three bad rotations. It checks preservation of the reference on quaternion rejection. It does not simulate registration, a live hook or the precise birth time of a real action.

## Identify the row before comparing matrices

| Recipient row | Source | Index count | Orientation in the controlled comparison |
| ---: | --- | ---: | --- |
| 0 | 3, flare | 65 | Builder times supplied facing |
| 1 | 2, bowl | 246 | Builder with its parent already accounted for |
| 2 | 0, smooth annulus | 288 | Builder times parent |
| 3 | 1, pointed annulus | 209 | Builder times local transform matching parent |
| 4 | 4, cross | 121 | Builder times supplied facing |

The composition comparison varies the axis sign, a scale component, the intermediate matrix, the local transform and the facing input independently. The three X scales are 0.000495, 1 and −1. A rejected call keeps the destination matrix. Rows that do not consume the modified input give useful positive controls.

For position, start with an identity parent basis. After the first observation move the object by (6, −7, 8) and replace the current parent translation with a deliberately different value. The placement follows the saved anchor plus object motion. Rows two and three first add 32.75 and −28.75 on Z respectively. They then shift 2.5 and 5 toward the camera. A coincident camera avoids normalizing a zero vector. These axis-specific numbers describe the identity-basis fixture.

There are 40 accepted placements and 220 single-word identity failures in each profile. Check generation, owner, row, role, thread and context before carrying a reference. The complete identity is in the [position helper](../../../weapons/charge-blade/shared/include/gp_native_position_v825.hpp). Per profile the suite makes 501 linked and 432 native calls. For a brightness discrepancy continue to [the indexed draws](treatment.md).
