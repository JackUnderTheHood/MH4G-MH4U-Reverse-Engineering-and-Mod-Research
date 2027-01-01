# Find which target an event can reach

The earlier [damage](../damage/damage-arithmetic.md) and [Life Honing](../life/damage.md) records condensed several steps. A useful first check is to distinguish **building shapes**, **choosing an actor**, **testing one pair** and **consuming contact**. The historical address index has no boundary between the first two and an extra one inside the third. CTF001–008 keep both observations searchable.

| Stop | Japan | USA | Europe | Inspect |
| --- | --- | --- | --- | --- |
| Setup J12-21231 | 0x00BDA4A8 | 0x00BF4510 | 0x00BF4560 | Slots in two banks |
| Separate pairing pass | 0x00BDA990 | 0x00BF49F8 | 0x00BF4A48 | Event, slot, actor, gates |
| Monster call inside that pass | 0x00BDAD30 | 0x00BF4D98 | 0x00BF4DE8 | R1 event and R2 target |
| Monster geometry J12-21208 | 0x00BD42B4 | 0x00BEE2DC | 0x00BEE32C | Selected shapes and masks |
| Call into the resolver | 0x00BD49DC | 0x00BEEA04 | 0x00BEEA54 | Contact point, centers, body and event rows |
| Resolver J12-21199 | 0x00BCFBEC | 0x00BE9C14 | 0x00BE9C64 | Contact-specific arithmetic still to come |

The earlier J12-21209 starts with a branch that uses the preceding comparison. The tag one against tag two call at J12-21208 +0x288 supplies its result. The tested path continues in the same frame to the resolver call at +0x728. Treating the intervening label as a fresh register contract loses the event identity.

## Build a minimal mixed roster

1. Pass the contact manager in R0. The first pass clears the tags at +0x24 and +0x2034 and resets the counts at +0x2024 and +0x2834. A two-event control tests all four active combinations. Each untouched last slot keeps its remaining 31 bytes. Ignore old coordinates after a clear.
2. Follow the primary head at +0x2028 and next pointer at event +0x2C. A virtual update precedes the check of event +5. The second chain at +0x202C uses a different preparer. Only its static route was reviewed here.
3. Populate one hunter in the four-slot manager, one monster in the last of 32 positions and one companion in a two-slot manager. The hunter count is at +0xAA8, with four pointers starting at +0xA98. Session +0x5A equal to one prevents a hunter lookup. Check indices yourself before the signed upper-bound comparison. The monster and companion pointer arrays begin at their respective managers' +0x18 and +0x24.
4. The synthetic roster builds a shortened hunter segment, a monster point with radius, then two companion shapes. See [transforms](transforms.md) for the coordinate controls. Hunter readiness uses the pointer at actor +0xE30. The monster and companion both use +0xE28 but lead to different records. Only the monster uses the [AI lifecycle](../exits/retirement.md) flags at +0x140 and +0x143.
5. Call the second entry with the same manager. Vary the event target mask through zero to seven. In the intersecting fixture the hunter, monster and companion consumers are J12-21193, J12-21199 and J12-21201. Each responds to its own bit. Change one room key and only that target drops out. These destinations are observation points. Their real responses are replaced in this test.

## What a reset keeps

| Target | Resolve from actor | Contact control | Cursor | Twenty ID halfwords |
| --- | --- | --- | --- | --- |
| Hunter | pointer at +0xA29C | +0x490 | +0x492 | +0x494 |
| Monster | pointer at +0xE28 | +0x480 | +0x482 | +0x484 |
| Companion | pointer at +0x3C78 | +0x316 | +0x318 | +0x31A |

The reset J12-21216 reaches J12-16295 for a present monster. That helper clears the eight contribution entries at +0x4B4, takes the low half of +0x1AC into +0x4B2 and preserves the adjacent 42-byte history. The tests alternate all eight roster presence patterns. In the other two targets, the first byte clears, the 42 bytes starting at the cursor survive and the following tested ranges of 56 and 36 bytes clear (CTF009–011, CTF025–026, CTF100–107).

The small independent routine at J12-21197 +0xB8 uses R1 for the cursor base and R2 for the new ID. It handles six starting cursors, including 20 and 255, through 22 appends each. A comparison of the current event ID against the retained history can suppress another contact even after the numerical ledger has cleared. See [filtering](filtering.md) for the bypass and boundary controls.

**Evidence.** CTS001–005 are the three supplied program identities, the [pair tests](../../tools/geometry_probes.py) and the [roster tests](../../tools/roster_probes.py). CTS006 and CTS007 preserve the earlier account behind DF003 and LF045. The tests replace external joint positions, event updates, one session decision and response services. They do not establish the timing of live frames, damage or a displayed number.
