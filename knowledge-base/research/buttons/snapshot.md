# From controller input to a command

For the stock snapshot use `J12-19416`. The [gathering hook](../qol/02-gathering.md) begins at the same address. The button decoder has a separate entry. Both take the player in R0. The outer entry also reads R1 to decide whether to use a fresh sample.

| Role | JPN | USA | EUR |
| --- | --- | --- | --- |
| Refresh or reuse input | `0x00B05B88` | `0x00B1CDA0` | `0x00B1CDF0` |
| Decode flags | `0x00AFF754` | `0x00B1696C` | `0x00B169BC` |
| Resolve a requested roll | `0x00B20844` | `0x00B37A70` | `0x00B37AC0` |

1. Resolve body at player `+0xE30` and work at `+0xA29C`. With R1 zero, move the saved control word to body `+0x3CC`, clear four outputs starting at `+0x3D4` and copy four words from `+0x3F4` to `+0x3E4`. The eligibility test can still fail after these writes.
2. For a permitted refresh, read the device subobject at device `+0x30C`. Its held and pressed halfwords at zero and four expand into working words at body `+0x3A0` and `+0x3A4`. The retained low copies are at `+0x3A8` and `+0x3AC`. The old press halfword moves to `+0x3AE`. Check [veto conditions](policy.md) before using the result.
3. A nonzero R1 skips the initial refresh. Both paths update eight hold states and timers, then process filters and direction keys. Work `+0x588` can restrict several button copies to mask `0x94`.
4. Decode [immediate and pending inputs](pairs.md). The outer routine still calls virtual offset `+0xC0` and can remove commands. Check the masks on each side of this call. The virtual response and selected service decisions are controlled in the fixture.

## The duration survives one release sample

The eight masks in order are `0x200`, `0x100`, `0x80`, `0x40`, `0x20`, `0x10`, `0x08` and `0x04`. Their one-byte states start at body `+0x406` and durations at `+0x410` with stride four. The first held sample starts at one. A continued hold adds the actor step up to 999. Release clears the state and preserves the duration for this update. Another inactive sample clears the duration. A short-release test can therefore succeed even though the button is no longer held.

The repeated sample controls feed synthetic device values to the stock update. These are observations of the input machinery. They do not measure device latency, polling frequency or the moment an animation becomes visible.
