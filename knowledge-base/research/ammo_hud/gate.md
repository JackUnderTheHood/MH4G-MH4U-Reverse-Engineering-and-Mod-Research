# Which indicator does the row enable

The updater uses more than the presence of a valid inventory row. For the first indicator, NHF014 dispatches on the body kind.

| Kind | Tested rule |
| --- | --- |
| 4 or 15 | Check the selected bit against the mode-one [mask](mask.md). A marked equipment record can instead accept precisely 35, 36 and 37. |
| 5 or 6 | Look for the first matching category among five selectors of a tag-11 item. The equipment bit can block the search. |
| 10 | Test keys 2, 3, 4, 5, 7 and 8 against bits 9, 10, 11, 15, 12 and 14. Key 6 fails. |
| 3 | The control rejects the candidate. |

For the supplemental indicator, compare work `+0x51A` against the mapped category, and `+0x51C` against the requested slot. Kind 10 compares `+0x57D` instead. The tested class-four action gate can force emphasis unless the priority flag is set. When the stack option is on, the route can also require `+0x526`. For kind 5 and mapped category 1 the corresponding halfword is `+0x530`. The kind 15 special case responds to the second filled count.

The test varies the action, slot, category, supplemental status and stack option separately. In the kind 15 control the first indicator remains set even as the second changes. Probe both flags before blaming a quantity read or a missing text widget.
