# When A and B resolve

Use the same owner for the complete sequence. Capture the working edge word at body `+0x3A4`, primary commands at `+0x3D4`, pending state at `+0x452` and resolved **halfword** at `+0x454`. A new B edge can set the roll request immediately while the resolved halfword still contains zero.

| Starting with no pending input | Immediate resolved value | Later resolved value in the control |
| --- | --- | --- |
| Press A | 0 | `0x02` |
| Press A while holding B | 0 | `0x02` |
| Press A and B in the same sample | 0 | `0x12` |
| Press B while holding A | 0 | `0x10` |
| Press X, A and B together | `0x08` | The tested chord wins immediately |

The delayed rows keep the same held mask and supply no new edge on the next two updates. The two maintained W14 reads in [valor_ed.cpp](../../../weapons/charge-blade/valor/src/valor_ed.cpp) use `u16` and remove the independent resolved B flag before testing plain A. A neighboring upper halfword filled with `0xABD5` survives every tested priority case. The earlier four-byte entry `VF013` was too wide. See [the action recovery case](../valor/dispatch.md) for the separate decision to prefer a high-output chord.

## Priority and pending decisions

The direct scan tests **all bits** of each input in order. The first match wins.

| Working edge bits | Resolved addition |
| --- | --- |
| `0x1A0` | `0x200` |
| `0x120` | `0x008` |
| `0x180` | `0x040` |
| `0x0C0` | `0x100` |
| `0x0A0` | `0x080` |

Without an immediate match the ordinary route clears the resolved halfword. A nonempty masked edge starts a timer of two and saves the edge at `+0x45C`. The delayed path subtracts one. A fresh second edge supplies its own single-key flags and tests the union of old and new edges for a chord. Without a fresh edge, continued holding can postpone resolution until expiry. Releasing early can resolve the saved singles sooner.

Single-key inputs `0x200`, `0x100`, `0x80`, `0x40` and `0x20` contribute `0x04`, `0x01`, `0x20`, `0x10` and `0x02` respectively. This is why the order of two different edges can matter. In a fresh two-sample sequence A then X can yield `0x09`, while X then A can yield `0x0A`.

The isolated controls cross 32 saved masks with 32 incoming masks, two held states and two timer values. Full refresh tests separately cover the delay, simultaneous and staggered samples. Neither proves that a downstream command or attack passed its own conditions.
