# Which Palico owns the event

Use the local companion manager to check a [direct event](../palico/origin.md). Keep the manager pointer, its method table and the actor table distinct.

| Address or offset | JPN 1.2 | USA 1.1 | EUR 1.1 |
| --- | --- | --- | --- |
| Manager pointer cell | `0x00F98E4C` | `0x00FB8328` | `0x00FB8328` |
| Manager methods | `0x00E45438` | `0x00E6598C` | `0x00E6598C` |
| Actor methods | `0x00E4AE04` | `0x00E6B358` | `0x00E6B358` |
| Roster admission entry | `0x00683AB8` | `0x0069A7DC` | `0x0069A810` |
| Store inside admission | `0x00683B5C` | `0x0069A880` | `0x0069A8B4` |
| Result object pointer cell | `0x00F9FB1C` | `0x00FBEFFC` | `0x00FBEFFC` |
| Count in result object | `+0xEAA4` | `+0xF2AC` | `+0xF2AC` |

`DF110` is a useful observation point **164 bytes into the admission routine**. At that point a failed allocation can store zero. The owner and ordinal writes follow only if the actor exists. Calling the block directly would skip input filtering, slot selection and setup.

1. Refresh the singleton. Check the manager's first word and the pointers at `+0x24` and `+0x28`. `J12-13734` handles precisely the two signed indices zero and one.
2. Check the actor table, low status bits and the state pointer at actor `+0xE28`. State `+0x24` carries the owner and `+0x25` the **destination** ordinal. Check both against the current roster.
3. Verify the original actor and effective owner in the event. A child adds [separate carrier requirements](../damage/source-recognition.md). Nothing here assigns a network peer.
4. Check the [retirement phase](release.md). A count, an occupied slot or a cached pointer on its own can be stale.

The manager constructor publishes the singleton before clearing both slot records. Reacquire the object after setup and avoid sampling an object between setup and teardown.
