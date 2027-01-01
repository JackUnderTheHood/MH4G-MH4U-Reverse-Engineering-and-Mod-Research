# What a reaction test can prove

The [outer HP routine](../monsters/combat-hp.md) calls J12-16022 after processing contribution entries. One path can produce raw response **3**. It is a useful place to investigate capture. A player-facing label still needs evidence of the accepted action, its outcome and the reason for removal.

## Follow the amount and the two gates

1. J12-16022 passes the signed halfword at S+0x4EA to J12-15995. S+0x7A74 must be positive and bit 3 at +0x7E80 clear. A positive addition arms the [decay clock](decay.md).
2. Crossing the threshold returns one. If any byte from +0x41A through +0x41C is nonzero the stored amount becomes the threshold minus one. Otherwise the threshold is stored. A later read can therefore be below the threshold even after a successful crossing.
3. A crossing or bit 3 at +0x7E81 allows J12-15907. Its mode-one check accepts specific action pairs. S+0x5E2 equal to one blocks the restricted subset, while group 10 action 110 can use its own path. The [second percentage](percentages.md) is a separate requirement.
4. In the isolated path the five-action predicate and +0x7E80 test must still permit response three. Other status sources have controlled negative responses. The 240 cases vary HP, amount, action, override and lock.
5. In J12-15953 the comparison with three at JPN 0x0090A1A0 is downstream of a test on +0x41A and J12-16520. One continuation can publish halfword six at +0x426. Another takes a different path. Never translate a return directly into a final action ID.

J12-16520 can bypass the ordinary checks in a species-94 case. Depending on the actor flags it can also require matching rooms and additional conditions before calling method +0x148. The offline test supplies that method. Its controlled answer cannot prove the method used by a living actor.

## Distinguish nearby events

J12-16332 also modifies a timed state. In the admitted path it sets bit 1 of +0x7A38 and bit 4 of +0x7E19. If +0x7A34 is nonpositive, it resets +0x1FC and arms 3600 at +0x7A34. Repeating the event on a positive clock preserves the remaining value. This path supplies an input to the [peer decision](../ecology/decisions.md). The initiating event needs its own identification.

For death or capture research, keep the following boundaries separate. Record a contribution, all HP writes, the raw response, acceptance or rejection of an action, any life-stage change, the instance before and after a callback, removal and the quest result. A zero intermediate HP, a matching action subset, a hidden actor or an empty slot can each have another explanation. See [object ownership](../monsters/objects-lifecycle.md) and VTF021–036.
