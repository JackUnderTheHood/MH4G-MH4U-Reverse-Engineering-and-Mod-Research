# Matching and retiring an owner registration

The collection contains two slots at `+0x1058` with a 216-byte stride. See `AEF044` through `AEF048` for the checked members. `J12-21355` scans **both** even after a hit. It requires an active slot, exact owner pointer and matching kind.

- With R3 zero, set the byte at slot `+0xD2` and preserve the active byte and reference.
- With R3 nonzero, clear the active byte. If a reference is present, request release and clear the reference.

The synthetic service intercept records the reference. It does not prove that a remote owner stopped using anything. Compare [other reference consumers](../birth/references.md) before assigning a backend or an asset type.

## Why the same two bytes can produce opposite answers

| Requested kind | Compared with the signed local byte | Effect |
| --- | --- | --- |
| 4 | Unsigned state byte `+0x78E6` | On equality overwrite the byte with 255 and forward the option |
| 6 | Signed state byte `+0x1DA` | On equality forward the option |
| 2, 3, 17, 18 | Unsigned type-one descriptor index | On equality request all four in order |
| 7 | No comparison in this wrapper | Forward the caller's option |

If both bytes are 254, the comparison for kind six sees -2 on each side. The kind-four check compares -2 and 254. The same difference prevents a missing descriptor at 255 from passing the type-one check when the session byte denotes -1. The presence check for kind four uses the same comparison as its release and reaches a separate interior search.
