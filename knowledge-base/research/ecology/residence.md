# Trace the time a monster stays in a room

Start with [the parameter member](../scores/tuning.md). The first published EMD record starts eight bytes into the file. Its +0x3C is file +0x44. J12-16120 finds a scene by S+0x14B, maps S+0x14C to a room and loads one eight-byte row. The synthetic converter returns its input. A real scene can remap room numbers.

| Row | Type | Initial effect |
| --- | --- | --- |
| +0 | Byte | Mapped room number. A final 255 row is the fallback. |
| +2 | Signed halfword | Convert to float at S+0x370. One eligible peer can halve this value. |
| +4 | Signed halfword | Convert to float at S+0x374. Several reasons check it as an elapsed minimum. |
| +6 | Signed halfword | Convert to float at S+0x36C. A nonpositive value can trigger reason two. |

An absent scene in the fixture gives 0, 0 and 18000. A matching scene with an unmatched room can use its own final triple. Of 341 scene lists, 84 have a nonzero third value on that last row. Initialization also clears +0x378 and stores a fresh draw at +0x799E. Do not drop the last row when round-tripping data.

The halving test supplies a peer in a different slot. With a nonzero active byte at +0x140, an action outside groups 11, 12 and 14, and low bit set at +0x1B4, it still halves 31 to 15.5 when the peer is in a different room. The [reason-zero scan](decisions.md) has its own same-room requirement.

## Advance the clocks

J12-15865 receives the actor in R0. A periodic caller can skip this work. The fixture holds unrelated services and earlier gates fixed. The step is the float at **actor** +0x14. All amounts here are in native update units.

- If +0x34C equals one and the allowance is positive, subtract the step from +0x36C. On the first eligible hunter in the same room with bit 25 set in the word at hunter body +0x478, also subtract the step times tune root +0x84. Two matching hunters still apply that extra decrement once. The default root makes this ETD +0x94, with 72 twos and 38 zeros. A runtime override may replace it.
- Increase +0x378 while its prior value is below 54000. The multiplier is 0.6 when the mode-zero predicate at J12-16530 succeeds, otherwise one. The probes use bit 0 at +0x7E80 and the byte at +0x554 independently. The final update can cross 54000. The threshold is checked before adding.
- Advance +0x1F8 and +0x1FC with J12-19237. These countdowns stop at zero. The residence allowance can go negative.

## Decide

J12-16207 asks for reason two whenever +0x36C is nonpositive. A separate route requires +0x34C equal to zero and +0x378 **strictly greater** than +0x370. The retained historical sample had allowance 14400, threshold 5400, accumulated amount about 5871.162 and mode zero. That crosses only the second condition. The probes cover both sides and equality.

J12-16362 uses the other threshold. With mode one, an accumulated 99 against 100 blocks reasons three and four. Reaching 100 allows the rate comparison if +0x1F8 has expired. In controlled cases a failed comparison then stores 1800. The rate test covers two positive inclusive bounds and a terminator. A zero bound uses its own status tests. See ECF005–006 and ECF020–026.
