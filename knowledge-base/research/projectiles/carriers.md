# Follow a type 22 projectile

Start at J12-12949 with a live hunter in R1. R2 supplies the requested subtype. R3 becomes an additional argument on the subtype-ten path. The launcher reads the hunter body through +0xE30 and places byte +9 in the request. It reaches the final object at +0x130. The [area controls](area.md) vary this value without moving the player.

## One request can launch several objects

With R2 zero, the low byte of the session stage selects the branch. The controls set a nonzero higher byte as a check. All numbers below are decimal.

| Stage | Subtype | Carriers requested |
| --- | --- | --- |
| 6 | 0 | 1 |
| 10 or 19 | 5 | 2 |
| 12 | 6 | 3 |
| 14 or 21 | 7 | 1 |
| Other values tested from 0 through 22 | None | 0 |

Nonzero requests in the sweep issue a single allocation, including a synthetic 255. That tells us what the factory accepts. It says little about which cases ever cause damage. When allocation fails, registration never happens. On success the caller reaches group 18. The controlled allocator supplies an aligned destination and the registrar records the pointer.

## Construction and ownership

J12-12873 dispatches type 22. The allocation is 656 bytes with requested alignment 16. J12-22458 initializes it through J12-17055, J12-14247 and the shared J12-12263 base. The last of these also appears in the [hunter timing work](../life/native.md). A step of 1.0 at +0x14 is an initial value. Read the actual step again before doing timing arithmetic.

| Carrier offset | What the construction path establishes |
| --- | --- |
| +0xFD, +0xFE | Subtype and type. Inspect the dispatch table as well |
| +0x130 | Area supplied by the launcher |
| +0x134, +0x138, +0x139 | Owner pointer and two byte tags. J12-17053 starts both tags with the same low byte |
| +0x168 | J12-19948 creates an event. A default ID of 65535 and origin of 255 precede contact |
| +0x200 | J12-21064 creates the second record. Both constructors use J12-19949 |
| +0x240 | J12-21203 clears a cursor, skips one byte and fills twenty halfwords with 65535 |
| +0x26C | Ordinal for the stage fan-out, extra request input for subtype ten |

The 152 bytes between the two record starts give a span for inspecting the event. They do not prove that every byte belongs to a field. In a separate history test the intervening byte and the two bytes after the twenty entries retain their old fills. Earlier [bomb experiments](../damage/source-recognition.md) show why ownership must be sampled again after the parent retires.

PJF020–039 cover the launch, constructors and reset. The [display classifier](fallback.md) imposes further requirements at the time of contact.
