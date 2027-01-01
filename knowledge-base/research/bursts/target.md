# Which slot sends the request?

The normal selector `J12-22945` needs a pending owner byte at `+0xACE0`. It visits two markers 152 bytes apart, starting at weapon offset `+0x35D`. A marker must equal one. Both slots use the same target pointer and the same eligibility service.

Set both markers and reject the service. It runs twice, the pending byte remains set and no request follows. Accept the first test and return zero from the final packet call. The pending byte still clears and the second slot receives no call. One invocation can send **at most one** request.

| Mode | Weapon byte `+0x16C` is one | Other tested values |
| --- | --- | --- |
| 0 | 0 | 1 |
| 1 | 2 | 3 |
| 2 control | 0 | 0 |

Use [Life](../life/phials.md) for the earlier ED-I, ED-II and AED observations. These controls do not separate two moves that share a row. The two delayed subtypes enter from a different caller.

## Following a target

The extended request carries a signed reference expanded from a halfword. With a reference of 255, a virtual lookup replaces the direct lookup. A valid frame lets the constructor recover a local point. In the scaled test the original coordinates `(22,24,28)` become `(10,20,5)`. Moving the frame by two units on all three axes gives `(24,26,30)` after the update. A second control uses three mixed axes to detect transposed components.

The low three state bits accept one or two. Nine also passes because of the mask. A rejected target is cleared. At update state one a positive hold defers the count change. Otherwise a remaining count of two drops to one and adds eight units to the next delay. A count of one can stop the object.

Subtypes 4 and 5 discard the target and reference. Starting at `(1,3,5)` gives `(1,3,205)` at yaw zero and `(201,3,5)` at a quarter turn. Follow their [separate clock](emission.md).
