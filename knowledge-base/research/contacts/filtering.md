# Explain why a contact is skipped

Use the [256-category table](../../formats/contact-routing.tsv) to choose a control. The first three result columns indicate arrival at the **target's geometry test** with all three targets ready, event mask seven, room keys equal, no owner exclusions, an ID of 65535 and neutral control fields. The last three decision columns describe a separate monster body test. A one in either group is insufficient to infer a numerical hit.

## Follow one event in order

1. Event +5 must be nonzero. A positive hold at +0x54 prevents pairing. The targets have their own readiness and lifecycle checks.
2. A matching event halfword at +0x34 in the [target history](roster.md) suppresses that target, except for 65535. The fixture checks all twenty positions plus one position immediately outside each end. Changing another target's history leaves this one alone.
3. Compare event +7 with hunter state +9, monster state +0x14C or companion state +0x27. Then check bits 0, 1 and 2 of +8 for hunter, monster and companion.
4. If event +0x30 lacks mask 0x40, either direct source pointer at +0x0C or +0x68 can exclude its own target. For monsters, either bit of 0xC0 disables the additional linked-owner test. Otherwise source tags at +0x10 and +0x67 select a monster. Check the state link kind +0x78E7 in one to five and actor pointer +0x78E8 in both directions. With bit 22 set, only the nonnull actor at event +0x84 can pass.
5. Check the event category at +0x3A and the target-specific rules below. Then look at the [ordered shapes](geometry.md).

## Which value changes the result?

* **Categories 8 and 9.** Monster state +0x5EC must be clear. At +0x420, eight requires mask 0x20 and nine requires 0x40. Eight requires mode zero at +0x1C8. Nine also permits two. Check the [action exclusions](../selection/thresholds.md) in SEF005. The outer pass additionally requires a nonzero +0x1D9. The controlled override passes only the monster. Other bits and callers of the old IF120 field remain open.
* **Species exceptions.** For category 53, key 46 passes. For 14, 64 and 66, keys 46, 77, 78, 79, 82 and 89 pass. With event +0x95 bit 3 set, keys 24, 83, 110 and 111 are excluded. These comparisons use the raw byte at state +0x1C0.
* **Body row.** Test the exclusion mask at row +0x0C against state +0x42C. Then read the flags at row +0x0A. Eight needs any bit of 0x0003, nine any of 0x0018, and 37 through 47 need 0x0004. For other codes, any overlap with 0x0152 rejects the row. On that path 0x8000 also requires a positive signed counter at state +0x7E64 and event +0x30 mask 4. The three earlier mask cases bypass that high-bit test.
* **Separate marker.** With an ordinary category, keys 107 and 108, body +0x0C bit 15 and a positive +0x7E60, event +0x95 changes from 128 to 130. The two adjacent counters serve different paths. Their in-game names and time units remain open.

CTF071–113 include the individual hunter and companion predicates, their pointer bases and the exact exceptional state lists. The 256 rows and 21 mask samples per category are synthetic controls, including values that might have no ordinary producer. See CTS008 and CTS009. Run `python -B knowledge-base/tools/contact_rules.py` to check the [model](../../tools/contact_rules.py) against the committed table. The separate [geometry](../../tools/geometry_probes.py) and [roster](../../tools/roster_probes.py) fixtures execute the native branches on all three local programs.
