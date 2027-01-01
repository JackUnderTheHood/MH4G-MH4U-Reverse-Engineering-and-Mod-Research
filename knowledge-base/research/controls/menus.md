# Notification, inventory and intro gates

## When can a message reach the dispatcher?

J12-19330 receives the player, kind, ID and detail. It forwards only the low halfword of the ID. Normally the signed local slot at the zone owner `+0x2F` must match the unsigned player slot at body `+0x33`. Two all-ones bytes therefore differ after extension. In mode 2 the player must occupy slot zero and the actor byte at body `+0x30` must differ from three. Kind 3 can continue even for a foreign player.

| Kind | Entry | Class | Detail |
| --- | --- | --- | --- |
| 0 | J12-11206 | 0 | Zero |
| 1 | J12-11204 | 1 | Zero |
| 2 | J12-11204 | 1 | Supplied |
| 3 | J12-11204 | 1 | Actor slot |
| 4 | J12-11200 | 2 | Supplied |

The test intercepts J12-20163. Class zero returns one even when this delegate fails. Classes one and two normalize the delegate result. A routed call does not establish a visible message. For the sharpness use case follow QF197.

## Two superficially similar item layouts

J12-19620 reads a four-byte row at body `+0x236 + 4 * slot`. Slot 255 returns zero without touching the player. Item `0x57` returns 30 regardless of the next halfword. Other tested items return the sign-extended count. Do not extrapolate the sentinel behavior to other invalid indices.

J12-18641 uses a different base. It tests the 48 reward cells at result `+0x4A` or `+0x10A` by ID alone. A zero count does not hide a nonzero ID. The checks moved one record through each position, changed its count independently and kept the other grid empty. Recheck the actual transfer before treating an empty grid as proof of a successful deposit.

## Skip eligibility

J12-01496 takes the demo object. Phase five and a signed, wrapping difference `end - position >= 70` allow it to write one to `+0x18`. Rejection leaves the old request unchanged. The [plugin callback](callbacks.md) checks separate conditions before making this call.

See CYF016–022 and CYF048–052 in [the evidence table](findings.tsv).
