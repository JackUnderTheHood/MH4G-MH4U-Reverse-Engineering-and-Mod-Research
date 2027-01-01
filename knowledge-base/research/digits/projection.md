# From the upper HUD callback to a logical position

Use [digit_policy.py](../../tools/digit_policy.py) against the six local v1.2.8 profiles. The harness runs linked ARM code, supplies synthetic cameras, page-query results and clock values, and checks both camera tables against the regional game. It works before either display path. See DRF001–DRF012 in [the evidence table](findings.tsv).

## Find the first missing transition

1. Start at [the contribution](../projectiles/observer.md) and check the enabled generation and queue depth. The controlled 17-point hit with a world point reaches (200,114). A hit explicitly lacking a point can use the first fixed position (200,130). A known point behind the camera stays hidden.
2. Check the caller of `native123_tail`. An isolated camera copy can use eight [slots](../projections/slots.md). The linked outer check at the upper pass admits the first slot in this fixture. Ten independent stack changes keep the hit in the queue. A second call in the same renderer stamp also leaves the new hit waiting.
3. Check the result of `CopyCamera`. In the tested paths, 1 indicates a frame or slot mismatch, 2 a required unreadable page, 3 an unsuitable viewport, 4 a matrix check, 5 a usable copy and 6 a camera transition. Losing an optional wider range can leave a usable view. Check the slot pointer and stamp again after the copy.
4. At camera +0xD9C read a finite float. The [earlier failure](../damage/plugin-rendering.md) established which object owns the value. The six linked profiles admit both zero and minus one, even with a positive driver value in the zero case. A small positive value, one, infinity and NaN all prevent this copy. The negative input is a control, with no claim that normal gameplay supplies it.
5. Pair the original hit point with the unadjusted camera view. When comparing the [game constants](../projections/constants.md), match the coordinate origin on both sides. Moving only the renderer origin leaves this raw-point fixture unchanged. Duplicating the adjustment introduces apparent motion.
6. Track the frame stamp, contact identifier and packet sequence separately. Another hit at stamp 100 stays queued until stamp 101. Enabling a new odd generation drops the old labels. A disabled generation does not take the pending hit in this test.

## Why a number may stop following a point

The logical surface is 400 by 240. For normalized X and Y in the centered perspective fixture, the first ordinary label starts at `200 × (1 + X)` and `114 − 120 × Y` before margins. A newly visible label is clamped to fit. A top-edge debut can gain room for a further 24-pixel rise. The three origin grids admit 135 points and exclude 96. Nonfinite, behind-camera and near-zero W controls are additional.

An existing label can keep its previous anchor on a consecutive stamp when the projected point was within 24 pixels of the edge it crosses. It can finish the animation at that anchor even if the point returns. This is why freezing the camera or choosing the nearest edge is a poor substitute. The controlled matrix produced 12 carries in 72 combinations. The opposite edge, a broken sequence or an invalid view cannot create this transition.

A gap has another consequence. In five unavailable view states a valid projection can show the label at 769 ms. At 770 ms the same late return stays hidden. An already visible label can still fade. Check the [entry and frame fields](labels.md) before blaming the atlas or the graphics queue.
