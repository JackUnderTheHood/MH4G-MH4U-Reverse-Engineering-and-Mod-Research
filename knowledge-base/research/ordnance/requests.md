# Two shell requests with different layouts

The wrapper `J12-12894` copies 28 bytes from the current item and passes the low two bits of its fourth input to a signed selector. The sign matters. The [bounded test](../../tools/ordnance_probes.py) includes negative bytes on the accepted alternate path. Only the returned value and control flow are tested. The lookup contents in this exercise are synthetic.

`J12-12940` has two producer paths.

* Mode one queries the current item class with `J12-22854`. It sends a single type `0x11` request with subtype 16 below the threshold of two and subtype 15 at or above it. Both the turn and ordinal are zero.
* The other tested modes iterate five candidate bytes. A value of 18 skips a submission. The reverse ordinal still advances through that slot. A bounded selector chooses an input factor, multiplies by a signed byte and stores the low half. Removing a candidate must not shift subsequent ordinals.

## Temporary storage at the factory

| Offset | Parent request | Child request |
| --- | --- | --- |
| `+0x00` | Owner pointer | Owner pointer |
| `+0x04` | Turn halfword | Parent pointer |
| `+0x06` | Subtype byte | Part of the pointer |
| `+0x07` | Reverse ordinal byte | Part of the pointer |
| `+0x08` | Class halfword | First coordinate |
| `+0x0A` | Mode byte | Part of the first coordinate |
| `+0x18` | Outside the tested parent fields | Child subtype byte |
| `+0x19` | Outside the tested parent fields | Two child options |

The child helper `J12-12900` reads the position via a separate stack argument, copies three components and clears the fourth. It truncates the subtype and option values to one byte each. The [constructor](dispatch.md) reads state from the parent pointer separately. The temporary packet dies when the caller returns.

To isolate the behavior, compare the same actor and four item classes, then change the parent mode alone. The ordinary test includes noncontiguous skip masks. Check every call, including an empty request group. A returned value by itself cannot count the objects that were created.
