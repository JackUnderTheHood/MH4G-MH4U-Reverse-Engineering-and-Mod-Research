# How a roster sweep picks another hunter

J12-13546 checks a special path when bit 3 at state `+0x1B4` is set. The byte at `+0x797F` must be five to continue at all. Within that path a mode of one at `+0x1D9` permits a replacement search.

## Choose a seat

J12-16285 tries **three** seats. Start at the low byte of the previous seat plus one and fold values at least four to zero. Repeat after each rejection. Starting from 255 tries 0, 1 and 2. Starting from 2 tries 3, 0 and 1.

The seat needs a hunter object, an available body, a zero result from J12-13404 and equal area bytes. The area comparison uses the hunter body at +9 and monster state at `+0x14C`. The session byte at `+0x5A` can disable lookup. A failed search returns 255. This is a handover rule. Separate evidence is needed to explain attack targeting or aggro weights.

With the session selector clear, the proposed seat survives J12-13404 when it equals the sign-extended local byte. With the selector set, quest bit 30 can bypass further rejection. Otherwise a second predicate receives a narrowed proposal. J12-03621 chooses its endpoint by session submode. Both lower endpoints are controlled in the trials.

## Store and publish

On a successful selection, the sweep searches 128 [stored peer rows](../partners/peers.md) of 128 bytes each. The first active row with the full matching key receives the seat byte. **A matching row is a precondition.** The observed miss branch provides no usable base for the following store. These fixtures provision the row. They do not establish that the game can enter a missing-record state.

J12-13469 copies the seat and key into the roster and sets the stored update marker before requesting selector six. J12-13427 takes the roster displaced by 0x350. Its offsets `+0x1EC` and `+0x1EE` therefore read roster `+0x53C` and `+0x53E`. The same number on another object can mean something unrelated.

When enabled the tested path prepares a 32-byte buffer. Bytes 0–3 are zero, the local byte, 9 and 6. Bytes 4–5 hold the option halfword, 6–7 the key and byte 8 the seat. The rest are zero. Event five uses an indexed peer key instead. The delivery endpoint is intercepted. No session is started.

See `select`, `publish` and `retire` in [lifecycle_probes.py](../../tools/lifecycle_probes.py). The probes vary seats, session selectors, area, stored key and availability independently. Continue with the [roster sweep](retirement.md).
