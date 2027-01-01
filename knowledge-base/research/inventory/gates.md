# Which item can the player use?

Start at [Q11 and Q15](../qol/03-item-flow.md). J12-19661 answers a question about **one proposed ID**. It can reject before looking at the inventory. It does not debit a row.

- J12-19746 checks the action class and action number. Class two, action 0x15 depends on the second argument. The item caller supplies zero.
- The +0x224, +0x238 and +0x240 work counters use signed comparisons. A halfword of 0xFFFF does not pass a positive test. A matching action can still activate the restriction. The caller gives 0x18 special treatment.
- J12-24323 supplies a subset used by the alternate action path and the ordinary restriction at work +0x1F4 bit 11. Nine IDs need selector 0x108 or 0x10F for membership. A separate conditional branch can reject them for lack of the selector. The concrete sets are in [gates](../../tools/inventory_probes.py).
- J12-19665 has a narrower check. In area low byte 0x13, body +9 equal to 3 and +0x473 equal to 1 can require a nonzero token. J12-14028 asks J12-14151 for actor class 0x15 and considers bytes +0xB1 and +0xB2. A roster hole is skipped. Item 0x6BF has an additional work-byte test. Those byte comparisons do not name a species.

## Wystone examples

J12-19362 searches **46** four-byte rows beginning at body +0x236. It returns the first key match even if its quantity is zero. J12-19661 then tests the signed quantity. A later positive row does not rescue an earlier zero. A sentinel index of 0xFFFF fails separately.

For 0x4D5–0x4D8 and 0x715–0x718, the type is 1–4 in order. ID 0x6BD gives type 5. A match in the first slot wins over a duplicate type in the second. With nonnegative finite timers, either a positive active time or a positive cooldown on that slot blocks use. Without a matching type the tested branch admits the positive row. That forced mismatch does not establish a legal loadout. See QF121–QF128 for offsets and [the linked duration checks](../controls/status.md) for adjacent state.

Replay **IVF001–011** with the three stock images. The predicate checks do not prove action initiation or a visible item-bar change.
