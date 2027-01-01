# A hunter referring to this monster

`J12-16247` scans the counted hunter slots. Check `R1` for the mode and `R2` for an optional output pointer. A positive return and a slot write are separate observations. Without a pointer the match can still succeed.

1. Require a returned hunter in the same room. The hunter slot service also checks the session.
2. Require an available hunter and follow the work pointer at hunter `+0xA29C`.
3. Compare the full referral word at work `+0x31C` with the monster's unsigned spawn key at state `+0x1C4`.
4. Apply the mode check. Mode zero needs bit 17 in work `+0xF0`. Mode one needs class two at body `+0x371` and code 25 at `+0x372`. The tested mode two bypasses both added predicates.

The replay places a candidate in slots zero, one or three, changes the count, disables the session lookup and introduces separate identity and status mismatches. On failure the sentinel in the optional output survives. A hunter referring to a monster does not by itself determine the monster's next target. For that direction, start with [admission](../sensing/candidates.md) and then [target scoring](../scores/README.md).
