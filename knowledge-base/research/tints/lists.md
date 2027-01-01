# Particle lifetime and list membership

A generator tracks a doubly linked live chain at `+0xA8` and `+0xAC` and a free chain at `+0xB0` and `+0xB4`. On each particle the first two words are the predecessor and successor. These links can change while other fields remain intact.

`J12-05798` calls the activity cleanup first. It reconnects the old neighbors and updates the live head or tail as needed. It then appends the particle at the free tail, even if that list already has members. The return value is the **old live successor**. Iterating through the removed node's new next pointer instead would stop early.

The [removal matrix](../../tools/tints_probes.py) tests each member of live lists with one to four nodes against free lists with zero to three. It checks both directions, both pairs of ends, the returned successor and the cleared activity bit. The cleanup has an independent handle at particle `+0x4C`. Only low three-bit codes one and two invoke the tested virtual service and clear that pointer. The service itself is substituted.

A retained color or age does not prove membership in the live chain. To date a last sample, compare the [visit order](update.md), the active bit, the head and tail and the two neighbors.
