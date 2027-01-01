# Conditional request IDs and profile flags

Trace the call from `J12-16021` to `J12-21158`. When both departure bytes equal one and the room matches, the caller requests ID three with option one. The queue starts at a different position in the overseas manager. These are relative offsets on **two different objects**.

| Property | Japan | USA and Europe |
| --- | --- | --- |
| Queue inside the quest manager | `+0xDA18` | `+0xE220` |
| Quest code inside the manager | `+0xAD4C` | `+0xAD50` |
| Flag word inside the manager | `+0xAD60` | `+0xAD64` |
| Separate quest record bitset in the profile | `+0xDC4C` | `+0xDC50` |
| First excluded nonnegative request ID | 326 | 330 |

## Admission

A twelve-byte rule has a session filter at byte one and a signed flag key at offset eight. A negative key skips the profile checks. For a nonnegative key the caller can reject an already recorded item when the input option is set. In the overseas builds IDs 326 through 328 use the session filter. ID 329 does not. IDs 328 and 329 share a flag key. The tests keep the actual tables local.

The caller also checks the quest. For IDs below 17, bit 18 of the flag word can require a full code in the inclusive range 11 through 24. Bit 30 independently blocks ID two. Code 100 has a separate test. The checks here isolate these conditions with controlled manager services. Special substitution cases are outside the sweep. See [quest flow](../quests/state.md).

## Immediate and waiting requests

If both busy bytes at queue `+0x30` and `+0x31` are zero, the code stores the ID at `+8`, the incoming scalar at `+0x2C` and one in the second busy byte. Otherwise it checks the active ID and all eight waiting IDs at `+0x0C`. An existing ID prevents insertion even with an earlier hole. With no duplicate, the first minus-one slot takes the ID. A full list stays unchanged.

The [tests](../../tools/aftermath_probes.py) vary both busy flags, duplicate location and first hole. They intercept profile changes. No result here establishes the user-visible meaning of an ID, whether a later frame consumes the queue, or whether a bit is persisted.

## The other kind of key

`J12-21899` scans a list of 488 distinct halfwords ending at 65535. Use the **position** of the matched quest code, divide by 32 for the word and use the remainder for the bit. The list is not sorted numerically. The tests set the expected bit for every key and check that the paired neighbor is still rejected. A missing key and a high-word alias fail. This method uses a synthetic profile buffer. It neither reads nor needs a player save.
