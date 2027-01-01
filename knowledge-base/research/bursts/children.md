# Following the type 3 child

`J12-12946` supplies owner kind zero, an empty rotation, a unit factor and two sentinels. `J12-12880` packs a temporary 44-byte request. Its fourth argument is the subtype. The factory supplies the type separately. The constructor copies the data and checks for secondary requests.

`BRF017` tests four ownership routes. Some lower subtypes request another object. The tested `DE`, `DF`, `ED` and `EE` cases skip that request. An owner option is stored for `DE` through `E4`. The two delayed subtypes skip this extra test.

## Read the child before attributing a hit

`+0x26E` now holds a halfword. A value of 65535 keeps the default contact input. In the [emitter](emission.md) the same offset held a remaining byte. Read the table first.

| Subtype | Tested preparation |
| --- | --- |
| `ED` | Copy one halfword and two separate service bytes |
| `EE` | Copy two words and write a tenfold halfword |
| `DE` | Use the first family of inputs and issue an owner cue |
| `DF`, `E0`, `E1` | Use the paired words, a threefold halfword and an owner cue |

The probe supplies artificial values of 17 and 21 to distinguish the copies. With owner kind zero the mask `0x300000` can set bit zero of the word at `+0x1AC`. A different `0x300` test skips the service that can fill a halfword. The child still reaches the sound and effect entries in these cases.

These numbers describe field transformations. They give no final HP value. For a defensive or active classification compare the earlier [contact identities](../life/phials.md) and the actual event fields. For a presentation question use the [cue routes](cues.md).
