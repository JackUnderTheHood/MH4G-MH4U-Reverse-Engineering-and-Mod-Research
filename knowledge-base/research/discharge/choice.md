# How the delayed phial family is selected

**The tested SAED route chooses one free subtype before construction.** Weapon byte `+0x16C` equal to one selects `0x1C/04`, which later requests `3/EE`. The other tested values select `0x1C/05` and then `3/ED`. The claim that two free emitters are created and one must be suppressed later fails this control.

| Role | JPN | USA | EUR |
| --- | --- | --- | --- |
| W14 dispatcher | `0x00CA7FC8` | `0x00CC3070` | `0x00CC30C0` |
| Shared action handler | `0x00CAD108` | `0x00CC81B0` | `0x00CC8200` |
| Timed call to the long request | `0x00CAD574` | `0x00CC861C` | `0x00CC866C` |
| Separate code `0x45` handler | `0x00CACBCC` | `0x00CC7C74` | `0x00CC7CC4` |

Start at `DCF002`. The dispatcher reads the action code at body `+0x372`. Codes `2D`, `2E`, `3B`, `3C`, `3E` and `3F` reach one handler with modes 0 through 5. The old open card at Japanese `0x00CA8578` covers the `3B` stub. Its three instructions select mode 2 and transfer to the handler. The next stub selects mode 3. This distinction matters for placing a hook.

The dispatcher and the quantity initializer start at **different addresses** in the historical `J12-22943` interval. The shared handler is inside `J12-22965`. Its three addresses above come from following each of the six switches independently. They do not prove the start or the full extent of that enclosing interval.

## Mode 2 and the 108 threshold

1. Phase zero copies weapon `+0x514` to body `+6`. The separate capacity setup writes five or six at `+0x515` and leaves the loaded count alone.
2. During phase one, a completed action can divert the handler. Otherwise the ordinary timing wrapper tests 108. With a unit step, 107 to 108 passes. Starting at 108 misses this crossing.
3. `J12-12888` first sends `0x0B/0x0B`. Its table `0x00E4D158` in JPN is also present in [a measured Gunlance event](../ordnance/dispatch.md) with subtype **zero**. Treat the owner and subtype as part of the key.
4. The action clears the shield timer, the state halfword and the loaded count. It calls `J12-12904` once with the selected subtype. The [constructor](../bursts/identity.md) copies the saved byte for class 4, code `3B`. In the negative control the current load changes between these calls. The cached byte still matches the earlier quantity.
5. The [initialized schedules](sequence.md) feed the child builder. Requests are upstream of collision, Life admission and final damage.

The comparison covers 324 phase and timing combinations for the six modes plus 24 for the separate follow-up. The test uses an independent, controlled answer for auxiliary services. The actor state, dispatch, threshold comparison, selection, constructors and table-driven child route execute in the stock programs. Refer to [the contact evidence](../life/phials.md) for move names. These controls do not classify every live observer sample.
