# One selector, three copies

The weapon [request](../apparel/pending.md) ends with a mode at avatar `+0x234`. `J12-12856` returns if it is zero. Modes 1 and 2 both cause a 28-byte copy from `+0x1DC` to `+0x1C0`. The consumer then clears the request and updates the avatar class at `+0x31`.

The next two model elements begin at `body + 0x5BF8 + i × 0x10F8`. `J12-03922` copies the record to each element at `+0x10D4` and sets the resolved model key at `+0x1094`. The following color copy at `+0x10F0` lies just outside the record.

With the body inline at player `+0xE38` the following three views agree immediately after this handoff.

| Relative to player | Derivation of the 32-bit word |
| --- | --- |
| `+0x1008` | `0xE38 + 0x1C0 + 0x10` |
| `+0x7B14` | `0xE38 + 0x5BF8 + 0x10D4 + 0x10` |
| `+0x8C0C` | Second element, `0x7B14 + 0x10F8` |

Check the live body pointer before using any of these examples. Synthetic tests deliberately place the body elsewhere. The two high bits of the **little-endian word** at record `+0x10` are the same bits as the two high bits of the **halfword** at `+0x12`. Reading a halfword at `+0x10` would miss them. Only the active record is read by the [Life gate](event.md). An edit to a mirror can disappear at the next refresh.
