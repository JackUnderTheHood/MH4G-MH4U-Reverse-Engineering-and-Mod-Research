# Hit direction, health mutation and reaction boundaries

## Source and target identity

The first cross-monster assignment diagnostics found transient changes in owner field O+0x1AC8, including hunter references during ordinary play. A first peer filter displayed an invalid old reference because its filtering logic reused the register. The corrected probe preserved it and isolated one outgoing event while the hunter did not attack. The peer victim's HP fell by eight and the originating actor's HP was unchanged. In that scope the owner carrying O+0x1AC8 was the outgoing hit actor and the reference identified the participant hit by that actor. It can clear rapidly, so persistent hostility requires another observation. (IS019)

An independent fixed Najarala/Rathian HP logger used 0x00925148. It admitted reductions where the counterpart's transient outgoing reference pointed to the victim and recorded ordered pair, old HP and raw HP. The recorder accepted seven writes. Subtracting each raw result, floored at zero, from the old HP gave reductions of 18 for Najarala and 9 for Rathian. The last accepted pair was 2,357 to a raw 2,355 on Rathian. HP at helper return and any later changes in that update were outside this measurement. The preceding Najarala visual experiment showed collateral contact even when the attack remained hunter-directed. The logger tested a particular association rule and window. It does not establish all-source attribution. (IS026, IS027)

## HP fields and phases

S+0x3E8 is current HP, S+0x3EC its upper bound, and S+0x3F8 a float factor used to derive a floor. The delta helper at 0x00925128 reads old HP, adds a signed delta, may clamp to zero or the supplied upper bound, then enforces a floor derived from max HP and the factor.

| Native site | Phase |
| --- | --- |
| 0x00925138 | Old value read |
| 0x00925148 | Raw old plus delta store |
| 0x00925158 | Conditional zero clamp |
| 0x00925168 | Conditional upper clamp |
| 0x00925194 | Last helper store, enforcing floor |

A logical helper invocation can span two or three physical stores. The last is a reliable phase boundary for the invocation. Absolute setter 0x0090455C has three mutually exclusive stores at 0x00904568, 0x00904598 and 0x009045A0. The negative-request branch commits zero; other branches use the bound and floor. A request of zero or one can be raised by the floor on relevant branches. (IS003–IS005)

The outer update 0x00909930 holds the affected owner and makes ten calls to the two HP writers in its indexed range.

| Call site | Writer and role |
| --- | --- |
| 0x009099F8 | Absolute setter on special raw species branch |
| 0x0090A224 | Delta helper with negated indexed signed halfword |
| 0x0090A24C | Conditional absolute request of one |
| 0x0090A26C | Delta helper with negative amount |
| 0x0090A2C0 | Species-branch absolute set |
| 0x0090A2EC | Additional species-branch absolute set |
| 0x0090A344 | Absolute set before ordinary gate |
| 0x0090A3C0 | Conditional request of one |
| 0x0090AA28 | Delta helper with computed amount and optional factor |
| 0x0090AA44 | Conditional request of one following nonpositive HP |

The last pair is a counterexample to treating the helper-final result as event-final damage. After the 0x0090AA28 helper returns, the caller reads HP again and can invoke the absolute setter. Multiple HP mutations may occur in one outer update. Matching by value, frame proximity or last known attacker risks incorrectly associating several contributions. The saved audit found these ten direct calls by combining exact code review with the literal-store index.

The ordinary tail reaches 0x00923378, while special raw 0x18/0x53/0x6E/0x6F reach manager-coupled 0x009322CC. Both dispatchers contain indirect calls. Universal post-reaction final HP is therefore unresolved even after every directly proven setter phase. (IS004, IS008, IS009)

## Contribution and reactions

The ledger at S+0x4B4 plus two times slot holds accumulated contributions in the bounded actor-slot path. It does not carry a direct per-hit final HP value or body-part name. The historical R3 framework already owns contribution site 0x0090B7E4 independently of its dynamic manifest, and Duel T2 adopts that upstream stream prior to clamping. Final loss, credited contribution and UI damage are different phases.

Outer update 0x00909930 writes reaction code S+0x426 and checks flags at +0x420. The ordinary and manager-coupled dispatch tables have 50 entries each, with 49 distinct ordinary handlers because two codes share a handler. Resource-specific actions, animation, body part, status and hit source cannot be recovered from one raw reaction code. Poison, paralysis, sleep, stun, mounting, traps, breakage, rage and fatigue are still unnamed where only a raw flag or response code is proved. (IS001, IS003, IS015–IS017)

## Proposed observer

The historical R3 handoff proposes a read-only helper-entry/helper-final stream, separate absolute-set phases and cause-neutral publication/removal events. Copy old HP, signed delta, bounds and final value under an invocation token with instance and stream epochs. Handle nesting and suppress correlation when identity changes, a token is lost or the ring overflows. A new object must not inherit removed state or pending damage. Hook owners and displaced execution require independent qualification; a site outside a dynamic manifest can still be owned.

A proposed model passed ten artificial host sequences covering generation reuse, duplicates, missing or out-of-order inputs, wrap, overflow, third actor, tie, late damage, task replacement and callback-time tuple mutation. This is C-grade evidence for the proposed rules. Universal DamageResolved, native producer order, concurrent publication, hook capacity and attribution across all native paths remain open. (IS016, IS017)
