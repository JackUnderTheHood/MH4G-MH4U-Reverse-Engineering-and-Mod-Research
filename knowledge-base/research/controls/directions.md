# Which direction does the cancel use?

Start with the original two direction tests. Both take a player, a stick index and a pair of inclusive 16-bit endpoints. Follow the body pointer at player `+0xE30`. The direction is at `+0x3C0 + 2 * stick` and the strength at `+0x3C4 + 2 * stick`. A value of 49 fails. A value of 50 reaches the sector comparison.

| Entry | Angle before the test | When to use it |
| --- | --- | --- |
| J12-19632 | Raw stick direction | Screen-aligned controls |
| J12-19532 | Raw direction minus a conditional shift | Normal controls and Q18 fallback |
| J12-19653 | Stick zero plus the current bearing minus `0x4000` | Update the player heading, a separate write |

For J12-19532 the shift is zero unless either the fifth argument is nonzero or the body setting at `+0x451` is on while work bit `+0xF0 & 0x4000` is clear. When selected, the shift is the work heading at `+0xB0` minus the bearing from J12-19365. The work pointer comes from player `+0xA29C`.

Use `u16(angle - shift - low) <= u16(high - low)`. A signed interval check fails around zero. The controls cover two stick slots, a single-point interval, the full circle and a sector crossing zero. They also check which calls reach the bearing helper. See [the released override](callbacks.md) for the command filter.

## From two points to one heading

J12-19365 reads a stored bearing only when the flag is set **and** work byte `+0x150` equals one. Otherwise follow the camera singleton to `+0x1C`. A missing current view yields zero. For a present view, subtract the first X/Z pair from the second pair, ignoring height. J12-10206 computes a quantized angle comparable to `atan2(deltaX, deltaZ)` with 65,536 steps per turn. This also explains the generic angle calculation at the contact site in VF113.

J12-10198 interpolates between 32 steps per octant in a scale of 256 per turn. The independent reference used 65 ratios from 0 to 1 with error below 0.005 units. For 513 integer vectors, including zero, circular error in the resulting heading was at most two of the 65,536 units. These are numerical checks on stock CPU behavior. They say nothing about camera animation or the user's physical pad calibration.

See CYF001–006 and CYF023–038 in [the evidence table](findings.tsv).
