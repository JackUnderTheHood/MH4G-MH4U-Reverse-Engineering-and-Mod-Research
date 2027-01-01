# Placement keys, room rules and action requests

The caller can place an actor and start a specific action on the same path. Test these conditions independently. `BIF006` through `BIF010` isolate the lookups from [the full activation](activation.md).

## Placement

Only modes one and five use the supplied placement key in this fixture. The helper rejects exactly 65535 before lookup. A wider argument of 131071 reaches the lookup. A hit must contain a valid pointer at result plus eight. Copy 32 bytes from that pointer plus eight. Missing keys leave the output untouched.

The caller reads the second payload byte as the new room. It transfers XYZ from byte eight to `+0x198` with a zero pad, keeps the Y value at `+0x624` and copies three orientation words from byte 20 to `+0x1A8`. The test uses room 4 and position (8, 12, -27). A miss retains room 2.

## Which action is requested

The primary action service is intercepted. The last column lists group, action and mode sent to `J12-15799` in the fixture.

| Input mode | Source | Request |
| --- | --- | --- |
| 1, 5 | Controlled virtual slot `+0xD8` | 6, 32, 1 |
| 4 | Stored bytes at state `+0x7E52` | 5, 13, 4 |
| 6 | Fixed pair on this branch | 14, 1, 1 |
| 0, 2, 3 | Cleared pair | 0, 0, 1 |

The secondary request is (15, 255, 1). Check [the publication gates](motion.md) before equating a request to an active action. Mode one alone also requests the cleanup at `J12-16226` and skips the tested scale rule.

## Two different room bytes

Follow manager `+0x137C`, then the child's pointer at `+4`. Byte zero gives the room for a session-gated comparison. A null first pointer returns zero, which can look like a valid room. Test the session flag at `+0xCBF` as well.

Byte one indexes a rule table with a strict bound of 65. The scale path requires an active actor and the low owner bit. Follow the selected pointer and its word at `+4`. Each rule occupies twelve bytes. Species zero ends the scan. Match the species and, when requested, the variant. A hit writes one to state `+0x1BC`. The replay includes indices 64 and 65 and a match only in the second row.
