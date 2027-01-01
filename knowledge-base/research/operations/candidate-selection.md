# What a candidate search actually changes

Start at J12-15949. The six calls in OPF007 split into two different searches with a shared request path. The primary search can save a hunter index. The secondary search writes a sentinel. Neither is a general formula for aggro.

In the original cards below, group 5 means **script program 5** and a member means a script entry. The pointer at +0xB08 is a command cursor. See [the program and action distinction](../selection/continuations.md).

## Follow one decision

1. Read the monster state through owner +0xE28. Bit 7 at +0x1B4 or value 5 at +0xB0C blocks the operation. With a zero option, byte +0x34F receives one if +0x34C is zero and zero otherwise.
2. After the alert helper, check whether group 5 exists. A missing table or group ends the request. A mask of 0xFF bypasses candidate scanning.
3. On the primary path, scan up to the signed low half of the manager count. Skip missing or disallowed rows. On the secondary path, scan indices 0 and 1 only. A match stops the scan. An empty scan does not reset the old byte at +0x3E0.
4. If the option is nonzero and member 1 exists, request it. Otherwise request member 0. This path does not independently check for a null member 0.
5. Distinguish a changed +0x3E0 from a copied action pointer at +0xB08 and a later accepted action. Log them separately if an independent controlled test becomes available.

A useful negative control starts with +0x3E0 equal to 7, group 5 present and a mask of zero. Both helpers can report one with the old 7 still present. The synthetic tests exercise that case. They make no estimate of how often it occurs in play.

See [the original target-selection study](../monsters/target-selection.md).

## OPF001 · Check a primary candidate mask and request action group 5

J12-16347 at 0x0092A6BC. The gate checks +0x1B4 bit 7 and +0xB0C. It reads the signed low half of manager +0xAA8. The loop tests mask bits and calls 0x009090E8 with r2 zero. The first success stores the index to state +0x3E0. With an available group, the later request also runs on bypass or exhaustion.

A mask of 0xFF skips the search. A successful return need not imply a new target, a score maximum or an executed action.

## OPF002 · Check a two-slot secondary mask and request action group 5

J12-16346 at 0x0092A548. The secondary route checks at most two indices. It screens each occupied, masked candidate through 0x0095B4EC, the byte behind candidate +0x3C78 then +0x7CB, and the area pair +0x14C versus +0x27. It writes 0xFF to state +0x3E0 on a match.

The marker cannot distinguish the two slots. Failure to find a candidate can still reach the request. No weight follows from order.

## OPF003 · Screen a hunter and compare its area with a monster

J12-15948 at 0x009090E8. The hunter body comes from +0xE30. The lookup with body +0x33 can reject first. With r2 zero, byte +0x371 equal to 8 rejects. Otherwise state +0x14C behind monster +0xE28 must equal hunter body +9.

Skipping one state check cannot skip the area test. The other predicate is not classified as an aggro weight.

## OPF004 · Check whether an action group pointer exists

J12-16381 at 0x0092DC98. Follow +0xE28 and read the table at state +0xB04. A null table or null word at table + 4 times group returns zero. Any nonzero entry returns one.

The caller is responsible for the index range. This test does not validate a member pointer.

## OPF005 · Check whether an action group member pointer exists

J12-16430 at 0x00931170. After checking the same two pointers as OPF004, load the selected group word at four times r2. Convert a nonzero member to one. Both candidate paths ask specifically about group 5 member 1.

Used to choose one request variant on an enabled path. No index bounds or asset residency checks.

## OPF006 · Save the current action selection and install a group member

J12-15841 at 0x008FE794. Save +0xB0C, +0xB0D and +0xB08 at +0xB94, +0xB95 and +0xB98. After a conditional byte update at +0xB9C, write the selected bytes and load the pointer through +0xB04. Set bytes +0x3E2 and +0x1DC to one.

The lookup uses a reloaded group byte and the member register. Do not infer full-width group support, safe arbitrary indices, animation start or final target ownership.

## OPF007 · Six selector calls reach two different candidate consumers

Inside J12-15949 at 0x00909320. The selector reaches 0x0092A6BC at 0x00909320, 0x00909510 and 0x00909588. It reaches 0x0092A548 at 0x0090949C, 0x0090955C and 0x009095A4.

The local request sequence does not establish a scoring formula for the earlier candidate quantities.
