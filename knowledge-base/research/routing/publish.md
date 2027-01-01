# From requested action to published pair

At J12-15799, record owner, requested group and action, mode and first stack option separately. The common state comes from owner `+0xE28`.

* If the current group is 11, an ordinary request can fail without any store. Mode one, group 14 and pair (12,255) bypass this first block.
* The deferred marker at `+0x1CF` clears before a second rejection. Modes zero and five require nonzero `+0x1D9`.
* When the retention byte at `+0x1CE` is clear, copy the old pair at `+0x1CA` to `+0x1CC`. Mode two sets retention on acceptance. The other tested modes clear it.
* Outside modes two through four, visit both target descriptors. A virtual service can revise the requested bytes. In mode one, or when `+0x1D9` is one outside mode three, repeat until both bytes stabilize. The probe changes one request and checks the extra call.
* Modes three and four keep the seed. Other modes call the random service. With the event bit set, modes zero and five store the revised pair and seed before notifying the event service.
* A pending area hold copies the room byte and starts 3600 at `+0x79A4`. Publication clears three transition bytes. The revised pair goes to `+0x1CA` and the seed to `+0x1D2`. The [weighted scale](weights.md) is written before the factor, action and facing services.

## Status exceptions

For mode three the test varies every action ID in groups ten and eleven with four flags set. The following IDs keep the indicated bit at `+0x7E80`. Values use hexadecimal. The independent `20` bit is a preservation control.

| Mask | Group | IDs |
|---|---|---|
| `04` | `0A` | `1F 23 28 36 3B 41 65 7F 85` |
| `01` | `0A` | `1D 1E 21 22 26 27 34 35 39 3A 3F 40 63 64 7D 7E 83 84 8F` |
| `08` | `0B` | `10 11 12` |
| `10` | `0A` | `20 24 29 37 3C 42 66 80 86` |

For mask `10` the native retirement helper clears the bit, optionally increments a count with byte wrap and cap 30, and sets a bounded threshold. A separate factor still applies when the optional row is absent. Compare [status thresholds](../ailments/thresholds.md) and `VTF051` before naming a slot.

The facing endpoint clears both cached words. Groups 10, 11 and 12, resolved program 13, nonzero R1 and negligible squared distance can suppress the updates. Otherwise the two direction requests use negative vertical difference with planar length, then the X and Z differences. See [the separate turn step](../decisions/departure.md). The test stops at numeric service arguments and stored results.
