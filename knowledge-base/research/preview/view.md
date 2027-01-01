# Camera distance and hunter rotation

The preview block starts at manager `+0x1380`. Snapshot the source camera before setting up the blend. Read the selected actor and follow its model pointer at `+0xE30`. A word at the same offset in the camera manager stores an activity flag. Mixing the owners produces plausible-looking but unrelated values.

Take the horizontal difference from the model position to the camera reference. In the nondegenerate case normalize it and extend it to length 300. The initial target sits 120 units above the model position. The eye is another 50 units above the target plus the horizontal displacement. The target lens angle is 30. The default transition span is 20 in caller units.

| Stage | Tested behavior |
| --- | --- |
| Inactive | No output write |
| Active, zero | Mark the manager, clear direction and active bytes |
| Active, one | Adjust offsets, consume input, advance and blend |
| Active, two | Mark the manager without that blend |

Direction bits zero and one change the vertical offset within −100 to 50. Bits three and two adjust the radial distance within −170 to 140. Increase wins over decrease in each pair. Both changes use the manager advance with factors two and five. The blend restores the starting eye, target and angle at zero progress and approaches the adjusted values at the span. A helper inside a separate structural span computes the final vectors. The test counts one update per call.

The [hunter rotation entry](box.md) changes an actor accumulator independently. The preview controls cover all 16 direction combinations at three starting positions and three stages, both active and inactive. They do not prove what a player sees on an actual display.
