# Secondary action publication and the motion call

Use `J12-15863` for the secondary pair and [the primary path](../routing/publish.md) for the main pair. The 72 secondary trials per build vary the incoming mode, the local gate, a rejected current pair and the retention marker.

1. Mode one bypasses the current action exclusion. A rejection before the first store leaves the whole watched range intact.
2. Clear `+0x1E3`. Modes zero and five can still stop on a zero gate at `+0x1D9`. This rejection changes one byte.
3. Preserve the old secondary pair at `+0x1E0` only if `+0x1E2` was clear. A virtual adjustment can rewrite the requested bytes. The fixture changes (15, 255) to (3, 9) and tests that a second visit leaves them stable.
4. Modes three and four keep the prior seed. The other tested accepted modes use the supplied draw. With bit three at `+0x1B4`, modes zero and five also store the event pair and seed at `+0x799A` and `+0x799C`.
5. Mode two sets the retention marker. Clear four transition bytes at `+0x147`. Commit the current pair at `+0x1DE` and seed at `+0x1E6`. The observed service argument in R3 is signed. A session byte of 254 arrives as minus two.

## Motion arguments

A separate entry, `J12-15896`, stops if state `+0x1B4` contains bit two. Otherwise the request receives the magnitude of S0 and the original S1. Negative S0 sets option bit one. S2 is the product of `+0x404` and `+0x40C`. Selector two at `+0x79AF` allows an extra factor through the active parameters at `+0x2C` except in groups 10, 11 and 13.

The fixture uses 2 and 3 as the basic factors. With an optional 1.25 it produces either 6 or 7.5. It also checks the stores around the motion call, including the two zero writes to owner `+0x3B8`. The intercepted service provides no animation timing or visual result.
