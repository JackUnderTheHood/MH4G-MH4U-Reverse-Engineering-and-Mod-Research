# Short leaves and adjacent entries

## The comparison

Phase 5A investigated four high-fan-in candidates after resolving the identity conflict described in [the inventory study](inventory.md). They were chosen to discriminate whether small or repetitive-looking entries shared a return shape, common tail, wrapper role or calling convention. All four retained unknown game semantics. Their differences made them a useful test for method quality. (XS008)

| Native candidate | Source ID | Indexed rows | Actual bounded shape |
| --- | ---: | ---: | --- |
| 0x001076CC | 173 | 7 | Leaf extracts a bit field from a word at its argument's +0x18, indexes a table and returns through LR. The range includes a literal following the return. |
| 0x00AEEBC0 | 19220 | 1 | Register self-copy, no encoded branch or return in its indexed range. |
| 0x00900014 | 15862 | 133 | Saves core and VFP registers, uses an internal selection table and calls one target at five distinct sites before restoring its frame. |
| 0x005A3A38 | 11470 | 71 | Frame-bearing body with two different direct-call targets, internal loops, a PC-restoring epilogue, and a further return-shaped word after its literal pool. |

The first leaf accesses a single word in its argument; its two shifts select six bits from that word, followed by a table read. The fields and table meaning remained unclassified. The third candidate uses the incoming second argument to select paths and copies data from a repeatedly called helper. The fourth uses bit fields and linked traversals, calling 0x005A382C or 0x00303D40 on their respective paths. Samples of its callers prepare several stack argument words. No single ABI followed from the four shapes. The source's branch-like count in the fourth case includes bit-clear operations because the historical comparison used a mnemonic-prefix heuristic. The saved comparison also uses a BL/BLX prefix for its sampled caller validation, a test that can misclassify a conditional `bls` branch. The displayed examples themselves have direct BL forms; an aggregate validation of their linking bits and encoded targets calls for the more exact method used in the subsequent one-word candidate audit. (XS008, XS009)

## Why the one-word record needed a new audit

An instruction that copies a register to itself leaves the register value unchanged. The bounded source ID 19220 has exactly this one instruction at 0x00AEEBC0. Its incoming calls are substantial. This is sufficient reason to inspect both sides of the boundary and recover the actual destinations from the call encodings. The preceding indexed body ended with stack restoration and literal data; the following source ID 19221 begins at 0x00AEEBC4 and ends at 0x00AEEBC8. Source ID 19222 starts with a new register-save prologue at 0x00AEEBCC. The four records therefore describe a local segmentation map, with the one-word entry situated between data and a two-instruction entry. (XS010)

The first boundary audit joined all incoming indexed calls to their instruction records and decoded each ARM direct-link target, rather than relying on references or mnemonic text alone. This yielded the following census. (XS010, XS011)

| Target | Direct link callsites | Distinct caller owners | Other indexed incoming jump references |
| --- | ---: | ---: | ---: |
| 0x00AEEBC0 | 3530 | 483 | 0 |
| 0x00AEEBC4 | 215 | 43 | 2 |
| 0x00AEEBC8 | 0 | 0 | 0 |
| 0x00CE541C | 81 | Unreported | 1 |

For the first entry, 3529 unconditional calls and one conditional equal call each recovered the same exact target from a four-byte A32 encoding. The adjacent 0x00AEEBC4 entry has its own genuine callsites and two decoded direct jump landings. Neither those entries nor the incoming xrefs were added to the first entry's caller count. The initial staging record for the boundary had grade U following an interrupted generation attempt. The subsequent boundary audit replaced that staging interpretation with A-grade indexed ownership and exact call evidence, while leaving the intended source role unresolved. (XS010)

## Completing the machine path

The return question required following the actual adjacent instructions instead of stopping at the one-word index boundary. Successful execution of the first A32 word advances naturally to 0x00AEEBC4. That entry adds 0x240 to the first argument and the branch at 0x00AEEBC8 transfers to 0x00CE541C without writing LR. The target reads an unsigned halfword at its adjusted argument plus 6, tests bit 2, and normalizes a set result to one. The return at 0x00CE5428 goes through LR. When the pointer is valid this gives a bounded predicate-shaped path testing the original argument at +0x246. The target's enclosing indexed range also includes an adjacent floating-point load and return at 0x00CE542C and 0x00CE5430. This second run requires its own entry evidence. (XS011, XS012, XS013)

The machine path preserves the caller's LR because the transfer at 0x00AEEBC8 is non-linking. The path from the disputed entry to a normal caller continuation is therefore a strong structural inference. All 3530 exact callsites had an indexed instruction at callsite plus four in the same caller owner. Of these, 3517 had a compare as their first following mnemonic. A separate six-row post-call classification found 283 mnemonic sequences. It counted 614 sites with an explicit r0 read and no write, 2912 with explicit read then write or transform, one with a write before an explicit read, and three without an explicit r0 use in the window. (XS011, XS012)

This classification is a bounded lexical analysis of the next indexed rows. It does not reconstruct path feasibility, register liveness across another call, or every return-value consumer. One sampled six-row region even ran through literal rows after a branch. Treating the dominant compare pattern as a full source prototype would erase these exceptions. The conditional call also has an alternative path in which the call is skipped according to flags.

## Independent raw cross-disassembly

The final September 4 audit added a raw update-image comparison. The historical image identity was pinned to its file length of 16,134,144 bytes and exact SHA-256 by the audit. Its address mapping used a fixed image base of 0x00100000 and a little-endian A32 decoder. The listing export and image metadata recorded 22 discrepancies globally, so agreement was checked and claimed only within the two selected windows. (XS013)

| Raw comparison window | Indexed rows | Byte matches against index | Mnemonic/data classification matches | Listing rows present |
| --- | ---: | ---: | ---: | ---: |
| 0x00AEEB80 through 0x00AEEC18 | 39 | 39 | 39 | 39 |
| 0x00CE53FC through 0x00CE5440 | 18 | 18 | 18 | 18 |

The decoder interpreted direct branches from their signed immediate displacement relative to instruction address plus eight. It independently classified register branches, direct branches, save/restore blocks, selected loads and simple arithmetic forms used in the windows. Six raw caller examples were decoded in addition to the previous all-indexed-caller audit. This distinction matters because six raw samples do not transform the indexed census into an independently raw-verified census of 3530 callsites. (XS013)

Reading the saved comparison implementation shows that its coverage counter certifies raw bytes against indexed bytes, independent mnemonic agreement for selected forms, and listing-row presence. Data classifications are inherited from the index. Operand and branch-destination agreement for relevant control edges are visible in the individual saved rows but are not included as universal equality checks in the aggregate counter. Its decoder covers the selected case forms and does not decide source function grouping, Thumb bodies or arbitrary instruction encodings. (XS023, XS024)

## The resolved and unresolved halves of the dispute

The raw agreement supports the instruction stream and the normal fall-through through the adjacent entry. It specifically refutes an independent one-instruction returning API at 0x00AEEBC0 and the claim that the transfer to 0x00CE541C is linking. It also removes the possibility of an omitted instruction between the adjacent A32 words within the examined window. The next-level questions are whether the split expresses a deliberate landing entry, a formal alias, source-level fall-through, or analysis segmentation, and what a full prototype and preservation contract would be. The historical inquiry found no original function-body, creation, namespace or alias metadata in its available matching exports. Those source-level interpretations stay unresolved. (XS013)

The final work item was archived as a completed bounded structural investigation with unresolved source intent. The stable queue identity stays attached to source ID 19220. The distinction between entry, machine path and source intent made it possible to publish the useful predicate and return-path evidence without merging the indexed records or asserting a game-system name.
