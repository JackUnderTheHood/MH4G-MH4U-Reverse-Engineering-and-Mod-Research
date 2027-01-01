# Admitting a quest companion

`J12-13731` takes a manager, the requested owner and a third argument retained on each admitted actor. It reads candidate count at list `+0x309`. A zero count skips the result store completely. A nonempty scan with no eligible candidates can write zero. Read the [regional offset](slots.md) on the correct object.

## Why the source and slot indices differ

For each source index, compare the owner at `+0x30A + i`. The selected entry begins at `+0x238 + 104 × i`. If mode at `+0x308` is below two, candidate one also requires an occupied first slot. In the other tested modes, candidate one can therefore be the first accepted record. The destination index comes from manager byte `+0x11`. The test starts that count at zero and supplies at most two candidates. It does not establish an independent upper bound check inside the loop.

An empty destination requests `0x4A80` bytes with alignment 16. An existing actor is reused. Failure consumes no ordinal. On success the actor receives the **requested owner** and **destination ordinal** before `J12-16726` reads the source.

| Entry input | Destination | Condition |
| --- | --- | --- |
| `+0x00`, 24 bytes | State `+0x2DC3` | Non-null input |
| `+0x18`, 14 bytes | State `+0x2DDC` | Non-null input |
| `+0x26` | Work `+0x2FD` | Compared against eight during a direct event |
| `+0x28`, 12 bytes | State `+0x2DEA` | Contains three item service arguments |
| `+0x34` or `+0x38`, four bytes | Work `+0x2F5` | Mode two uses the latter |
| `+0x3C`, five bytes | Work `+0x4E0` | A word and a separate byte |
| `+0x46` | State `+0x2E38` | Halfword |

Mode two also compares the service owner to state `+0x24`. A match replaces work `+0x2F9` through `+0x2FC` with list `+0xD6E` through `+0xD71`. A mismatch preserves a prefilled sentinel. The short [affinity query](../palico/affinity.md) ends one byte before this supplement. Work `+0xB29` uses another comparison, with list `+0x2F`. Test the two independently.

The control matrix covers 1,152 combinations of mode, count, candidate ownership, comparison owner, existing actor and failed allocation. Another 32 cases check resource preparation. Only states zero and one admit changes to the four cached values. The second requires a strictly positive signed answer. For the first, zero input at entry `+0x2E` selects 44 when `+0x21` equals one and 35 otherwise. The test intercepts the resource service and has no file-load claim.
