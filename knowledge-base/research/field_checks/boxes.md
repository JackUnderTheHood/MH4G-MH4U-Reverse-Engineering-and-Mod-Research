# Where item storage ends and equipment begins

A reward helper takes an owner in R0 and the character block in R1. The Japanese hook passes owner +0x58 as R1. The same call site uses owner +0x1B6 for the first item row. Subtract the header once to obtain +0x15E. Starting at the character and adding 0x1B6 would skip 22 rows.

| Address or span | Japanese owner | US or European owner | Inside character |
| --- | --- | --- | --- |
| Character base | +0x58 | +0x5C | +0 |
| First item | +0x1B6 | +0x1BA | +0x15E |
| First equipment record | +0x1796 | +0x179A | +0x173E |
| Capacity word | +0xF278 | +0xF27C | +0xF220 |

The largest item box ends at `0x15E + 1400 × 4 = 0x173E`. Its first halfword is an ID and the other is the quantity. Equipment uses 28-byte records. At maximum capacity the last valid index is 1499. This bounds two arrays and leaves the full character size open.

## Get the legal count before indexing

Count the set bits under mask 0xC0. Use J12-21785 for items and J12-21807 for equipment. Both read R1 +0xF220. The comparison changed adjacent words, changed R0 and deliberately moved R1 by four bytes. Only the word selected by R1 determined these results.

| Selected bits | Item rows | Equipment rows |
| --- | ---: | ---: |
| Neither | 1200 | 1100 |
| Either | 1300 | 1300 |
| Both | 1400 | 1500 |

The middle case hides a swapped helper. See [active box insertion](../rewards/box.md) and compare RCF009, RWF017, RWF018 and WCF001–005. QF267 and QF268 now identify the outer owner. The same record IDs remain available.

## Change one byte safely

J12-17349 calls each setter twice with different requests. Start with kind 11 and byte one equal to 0x27. With R2 zero, J12-21808 writes 0x2F and J12-21809 writes 0x17. From the original 0x27, a nonzero request writes 0x27 in either routine. Kind 12 admits only the first setter. The three low bits survive. The observed masks cover only part of [equipment identity](../appearance/identity.md).

Each admitted setter passes the selected record to J12-21792. Its optional calls include flag 0x31F for kinds 11 and 12 at a service result of at least five, and flag 0x844 after a separate success. A further call uses 0x859 at 63 or above. The 22-key scan depends on a refreshed global pointer. A control inverted the return from the preceding call while changing that pointer. The final request can be suppressed independently.

Validation in [field_checks_probes.py](../../tools/field_checks_probes.py) covers the first and last slots, other kinds, bit preservation, changed arguments and the follow-up boundary. The setters perform no observed slot limit check. Do not use the native entry as an input validator.
