# Reservation and membership in a gathering pool

An active slot and a linked node answer different questions. The first prevents reuse during allocation. The second makes a record discoverable by a list traversal. Do not treat a count as a list of the first N slots.

| Pool position | Size | Operation |
| --- | ---: | --- |
| +0x1C | 128 × 148 | Fixed pool of possible nodes |
| +0x4A1C | 4 | Head pointer, also used by the spatial searches |
| +0x4A20 | 4 | Linked count |
| +0x4A24 | 4 | Key counter before the next reservation |

The equality `0x1C + 128 × 148 = 0x4A1C` follows from two independent paths. J12-11425 steps through occupancy bytes beginning at +0x20. J12-11438 publishes the list head immediately after the last slot.

## Lifecycle

1. J12-11220 resets selected fields, including both links and a signed key sentinel of −1. It can request release at member method +0x40 for a first pointer and for a second pointer with low tag 1 or 2. The probe intercepts these requests. It does not clear every byte.
2. J12-11425 finds the first slot whose byte +4 is zero. It resets that slot, marks it active and stores the old key counter masked to 15 bits. The full word advances even on wrap. A pool with all 128 slots occupied returns zero without changing the counter.
3. J12-11435 requests such a slot and selects kind four. J12-11438 separately links a detached node at the head. It sets the old head as next at +8, clears previous at +12 and repairs the backlink on the old head.
4. Check the independently recovered signed-key search J12-11429 and unlinker J12-11442 in the [lifecycle study](../lifecycle/retirement.md). A masked key can be reused. Validate the pool, slot, current list and lifetime together.

## Any bit and every bit

The type-one updates check the room byte and node mask +0x56. J12-11436 admits a nonzero intersection. J12-11443 requires all requested bits. With a zero request mask the first skips every node and the second admits every type-one node in the selected room. A high requested bit beyond the stored byte prevents a full match.

Both store the control byte at +0x78. A nonzero control in the tested cases also sets state six and clears the scalar at +0x58. The [six-byte options](choices.md) explain where several other fields originate. A 10800 initializer at +0x1C remains a scalar until an update path establishes units.

The test bounds writes by object, verifies all four synthetic nodes and retains rejection cases. Never traverse an untrusted list without checking alignment, membership, cycles and a maximum of 128 unique slots.
