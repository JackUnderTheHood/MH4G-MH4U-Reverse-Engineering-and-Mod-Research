# From a saved count to a sequence of positions

Opening the two tables in a clean image shows zeroes in both planar components. That is an incomplete view. `J12-24900` fills the components before the emitter uses them. Its two literal destinations independently agree with the reader in `J12-22496`. The probe checks twelve rows, then poisons the two coordinates and repeats the initializer. Only those eight bytes change in each 20-byte row.

| Selected path | Thresholds in order | Planar placement relative to the emitter |
| --- | --- | --- |
| `04` to `EE` | 0, 18, 20, 38, 40, 42 | Start 100 forward. Use pairs at 220 and 340 with lateral distances 80 and 120, then the center at 340. |
| `05` to `ED` | 0, 9, 18, 27, 36, 45 | Start 70 forward and add 100 per request with no lateral offset. |

The emitter already begins 200 forward from the actor. Rotate the row by the saved yaw before adding it. At a quarter turn, a local positive Z moves along positive X. `BRF011` covers a separate height adjustment. Here both ground requests miss, so the earlier height survives.

## A timing example

Let update one be the call from the table start. With profile two, a unit step and six cached charges, the `04` route spends 46 units before its first request. It can send on updates **46, 63, 65, 83, 85 and 87**. The `05` route spends zero and can send on **1, 9, 18, 27, 36 and 45**. The first eligible update both ends the wait and advances elapsed time. A large step never allows two requests in a single call. The next update after the last request sets the stop state.

The linked replay covers 168 combinations in each region. Vary the weapon byte across three values, the initial load from zero through six, yaw between zero and a quarter turn, step between one and five, and the actor predicate across both results. Each run starts at the [action dispatcher](choice.md) and uses the actual factory and child code. It deliberately changes the current quantity after the snapshot. The 4,968 updates issue 504 child requests with the expected constructor and position. Only the guest copy of a checked non-code page receives the schedule writes.

This resolves a sixth **request** under the tested inputs. The earlier five-contact sample remains a five-contact sample. The game scheduler, surfaces, collisions, object limits and final HP were not reproduced here.
