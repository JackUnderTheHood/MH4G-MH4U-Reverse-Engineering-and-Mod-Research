# Which position and gains reach the output service?

Separate the gain terms in [a selected sound voice](../sound/voice.md) from the adapters that prepare output settings.

- `AQF014` starts with the scalar at voice `+0xAC`. For a group value of one it multiplies four terms at `+0x12C`. With 0.5 and the vector 2, 4, 6, 8 the first block gets 1, 2, 3, 4. Otherwise the tested scalar path writes to separate slots. Two option bits at `+0x120` route the additional term.
- `+0x20C` contains a low count and a separate mask `0x04`. Values 4 through 6 take the first-handle path. Do not interpret that word as an unrestricted count.
- `AQF016` compares settings before refreshing the adjacent 48-byte parameter records. Enable is mask `0x10`. The next three bits select a mode. The test converts 7.75 to 7 and preserves 0.5 and 0.25 as float inputs. Calling again without changes produces no second refresh.

## Owner and listener

Use `AQF015` with the actor command described in [the queue study](queues.md). A valid provider in mode two gets the slot index through the virtual method at `+0x54`. Zero local XYZ takes the translation directly. A controlled transform with scale 1, 2, 3 and translation 6, 7, 8 maps local 2, 3, 4 to 8, 13, 20. An invalid link clears the owner while preserving the prior position in the tested case.

Distance can still update without an attachment. A vector of 3, 4, 12 relative to the listener gives 13 when enabled. Mode zero keeps a decoy distance of 4. Select the listener through voice `+0xEC`. The tested positions start at manager `+0x9110` and are 144 bytes apart. [The curve study](../cue_events/curves.md) continues from the listener data.
