# Which actors enter a candidate mask?

J12-15846 refreshes eligibility. See [score inputs](../scores/README.md), [selection](../selection/README.md) and [program choice](../routing/programs.md) for later consumers. The test varies the current room, slot, actor qualification, distance, local activity, segment result and quest independently.

## The first clear happens early

The byte at state `+0x28F` clears before even the rejected groups 11, 12 and 14 return. The other three bytes retain old bits. An action predicate can still stop the update. A positive `+0x5DC` or `+0x5E4` prevents the scans. The actor loops require bit zero at `+0x28D` and agreement between the low two bits of session `+0x40` and state `+0x1C2`.

| Slot family | Distance | OR the slot bit into | Seed float at |
|---|---|---|---|
| Hunter | `+0x37C + 4i` | `+0x28F` and `+0x290` | `+0x354 + 4i` |
| Companion | `+0x38C + 4i` | `+0x291` and `+0x292` | `+0x364 + 4i` |

The hunter count uses the low half of the manager word. The four-slot test sets upper bits deliberately. The companion loop visits two slots. A negative cached distance rejects. For a successful slot the species and variant select a record, whose `+0x50` pointer leads to a signed halfword. A synthetic -3 becomes -3.0 in the slot timer. This does not establish elapsed seconds.

## Direct and geometric admission

A nonnegative distance strictly below the current direct limit suffices after qualification. If `+0x34E` is nonzero, multiply the direct limit by five when `+0x34F` is zero or seven otherwise. Equality takes the slower path. Hunter bit `0x8000` on the owner flags at state `+0x1B4` can bypass the distance comparison. A different bit, `0x02000000`, consults two hunter predicates.

The slower path uses [ordinary geometry](geometry.md) and then [a segment request](segments.md). A zero segment result admits. The local activity check scans ten eight-byte entries from the world base plus `0x2EC`. A positive float and matching area four bytes later restrict the slow path. A nonzero cached hunter score can lift this restriction for that hunter. Companion logic does not use this exception.

The hunter branch has a further fallback for the **full quest word** `0xEF16`. This exception can admit after a blocked segment, a failed volume or a matching local restriction. It cannot undo a rejected seat, an unusable actor or a negative distance. The companion branch has no equivalent fallback. The code reads quest `+0xAD4C` in Japan and `+0xAD50` in both overseas builds. Cross-check [terrain policy](../quests/terrain-policy.md) before transplanting a reader.

## Separate location scan

Bit two in state `+0x420`, a nonzero action mode, no matching local restriction and bit one at `+0x28D` allow the next scan. Mode four also needs bit three in the control word. Check eight rows from world `+0x22C` with stride 24, requiring exactly one at row `+0x15` and the current area at `+0x14`. Use the first row passing strict geometry. The ninth control is ignored.

On success set `+0x5E0` and select a signed base duration through active parameters `+0x58` then `+4`. Use 1800 if missing, the second halfword for style one or two, the third for the preliminary mode predicate, otherwise the first. Subtract 300 times the old `+0x5E1` and floor at 300. Increment the level with byte wrap before capping at three. The tests check a pending event and program request separately. They do not establish a live stimulus name.
