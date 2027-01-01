# Target cycling and native eligibility

Camera targeting and monster hostility have separate owners. Q20 changes the player's camera requests. For the monster's decision to pursue a hunter, follow [the monster studies](../monsters/README.md).

## Resolve a filtered ordinal

J12-21369 scans 32 roster pointers, counts present actors whose resolved definition has bit zero set and scans again for the requested ordinal. A hole, or even a present actor without the bit, does not consume an ordinal. Tests place synthetic actors in raw slots 0, 1, 12 and 31. Q20 uses only the first two qualifying ordinals. The helper has its own counting logic. This does not establish a three-target quest.

## Check both gates

| Test | Native J12-15854 | Released Q20 path |
| --- | --- | --- |
| State `+0x1DD` equals one, or `+0x556` is nonzero | Reject | Calls the same predicate after its earlier checks |
| Status `+0x1C8` is four | Require `+0x180` at least 90% of definition `+0x74` | Same through the native call |
| Availability `+0x7EEC` is zero | With all other gates satisfied, rejects byte IDs 24, 79, 83, 103, 110 and 111 | Rejects any candidate before calling J12-15854 |
| HUD bits, area, positive HP and native exclusion J12-16499 | Outside this predicate | Checked separately |

Read QF259 in its original feature context. The [Seltas scan](../partners/peers.md) supplies a native writer and a worked boundary test for raw 0x19. The extra plugin restriction matters if the native function is reused elsewhere. The threshold probe supplies reference 100 and compares 89, 90 and 91. No physical unit is assigned to the operand.

A Debug edge can activate target maintenance. One target transaction consumes the edge. When both choices qualify, requests follow A, B and then neither. When neither qualifies, the existing request bytes are preserved. The callback does not directly set the current camera target. The [checks](checks.md) distinguish a requested change from the earlier historical observation in QF273.

See RWF015–016, RWF043–046 and RWF050–051 in [the findings](findings.tsv).
