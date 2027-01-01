# Original source, effective owner and serial

An active contact can carry two different actor pointers. The source kind at `+0x10` helps select a comparison key. The effective owner at `+0x68` can change in an outer builder.

| Source byte at `+0x138` | Event code at `+0x67` | Effective owner |
| ---: | ---: | --- |
| 0 | 0 | Related actor at source `+0x134` |
| 1 | 1 | Related actor |
| 2 | 3 | Related actor |
| 3 | 2 | Original source |

Change the next source byte at `+0x139` separately. The same code permutation reaches `+0x7C`. It does not select the effective pointer. The 16 combinations keep the original source at `+0x0C`. Both source references supplied to `J12-17038` must exist before initialization. The probes use a single blank synthetic input and never infer an attack type from a shared constructor.

At `+0x80` the word passes through a scalar register unchanged. The next stage uses it as an address. Inferring its type from that register alone would produce a nonsensical floating value.

The [contact manager](../contacts/roster.md) issues a halfword at `+0x2030`. A value of 59998 advances to 59999. The following call returns zero. The receiver keeps only a recent history. To investigate duplicate damage, retain the event, both owners, active time and target together. A serial alone can recur.
