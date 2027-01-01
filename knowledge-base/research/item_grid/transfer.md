# When selecting a cell changes the pouch

The action checks masks, item ID and room before choosing its local or deferred route. A quantity greater than the available space asks for cue 3 and leaves the source in place. With room, the session flag and bit 30 of the manager override decide which path runs.

| Observation | Local | Deferred |
| --- | --- | --- |
| Offered cell | ID and quantity cleared | Retained |
| PlayerWork `+0xE8`, mask `0x1000` | Cleared | Set |
| First and third timer | 0 and 30 | 1800 and 0 in the fresh control |
| Pouch writer | Called | Skipped |
| Follow-up | Cue 9 | Captured request |
| Dirty byte | 1 | 1 |

The initial branch matrix intercepts the pouch call to check its arguments. Another 24 calls per program keep the native writer and its actual two-bank update active. IDs 8 and 88 exercise both an empty inventory and an existing stack with two units of room. Offering three against that stack fails. Successful transfers update the slot count and item history. A pending request leaves both untouched.

The [pouch study](../inventory/bags.md) covers the independent writer and its other callers. This linked test uses a synthetic store and supplied selection refresh helpers. It does not touch a save. The event preparation and handoff services are intercepted. No reply or remote state is inferred, and timer values carry no assumed wall-clock unit.

A bound animation object can receive a lookup, bind request and interval selection. A missing animation pointer skips all four services. These endpoints do not establish an animated result.
