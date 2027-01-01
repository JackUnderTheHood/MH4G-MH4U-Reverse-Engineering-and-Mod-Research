# Entry and object-root provenance

An address can have easily decoded instructions yet remain disconnected from the provenance needed for its caller or object type. A September 7–8, 2026 sequence in the JPN v1.2 presentation investigation exposed several such boundaries. The [renderer studies](../renderer/) provide the wider CPU and graphics context. Here the case is used to isolate the methods for identifying entries, callsets and object roots.

## Reconstructing control edges within a substantial indexed body

The bounded BDD248 machine audit examined source ID 21255 with indexed range 0x00BDD248 through 0x00BDE344 and 1088 indexed rows. This range ends with a literal pool after the branch at 0x00BDE2D8. It has a 192-byte frame at its observed entry, retains its second argument in r9 and its third in r11, and uses a common stack-based return at 0x00BDDF20. The census's zero return-like count arose because it looked for a branch through LR, whereas the actual epilogue restores PC from the stack. (XS014)

The historical calls relation reported ten direct linking branch instructions and ten `bls` rows. The latter belong to conditional non-linking local paths. Their condition suffix and linking bit distinguish them from true calls. At entry 0x00BDD248 the three verified incoming BL callsites all belong to source 21281, whose entry is 0x00BE0784. The three callers prepare similar argument registers and all resume with further argument preparation. They supply a concrete call contract alongside the callee's local register copies. The repeated shape is a strong inference for this set of callers. (XS014)

The BDF550 helper case demonstrated the importance of distinguishing a tail transfer from a nested call. After restoring LR at 0x00BDF724, the helper branches without linking at 0x00BDF730 to 0x0010EDE4. The latter body includes a return through LR at 0x0010EE54. The saved machine path supports the return to the caller's continuation at 0x00BDDD10. It does not establish a complete nested-helper ABI. (XS014)

Other relationships in this body are not yet known even with its extensive indexed coverage. The indexed body contains record groups and selector-derived fields. Its direct called helpers and loops can be mapped, yet indirect targets and source-level types remain unresolved. The separation of direct call evidence, local jumps, frame-bounded return and indirect call possibilities allows an honest bounded contract.

## An address formula needs a root

The next series of studies traced the output destination of BDCFB4. The accepted CPU destination expression is a loaded base plus four times a prior cursor, both fields relative to the same context. The audit recovered the sequence of register copies linking the caller's selected context to the callee, instead of identifying all operands merely by the offsets used. A subsequent destination-reader question distinguished load/store direction and the effective addresses of the operands. (XS015, XS016, XS017)

| Bounded observation | What the evidence can determine |
| --- | --- |
| BDD248 returns and BE0784 next calls BDC050 | The latter uses the shared output base and cursor to append additional records. |
| BDCFB4 reads context fields and computes a destination | The derived address is used for stores. |
| BDCFB4 later performs indexed loads | These use an input derived from another register plus 0x21C, whose provenance is distinct from the output destination. |
| A one-layer search finds an apparent +0xC04 receiver, CBC69C | Its caller arguments and additional pointer dereference require separate identity proof. |

The common evidence issue is that reading a base or cursor member need not access the contents of the region that the member describes. Likewise, a plan to identify a later consumer should compare the actual effective address and access width with the producer's write interval; temporal adjacency to a producer is insufficient. Here BDCFB4's exact destination formula and local store instructions were established, while the function that first reads those written contents remained unknown. (XS015, XS016)

### Five callers, five distinct proofs needed

CBC69C had five encoded direct callers in the bounded search. The first reader report generalized all five as +0xC04-shaped; a focused follow-up recovered the actual last definitions of the call arguments and corrected that generalization. Two derive the first argument from a +0x27C member, and three use +0xC04 with different base expressions. The latter group can include member-selection arithmetic on an entry argument. Across all five, the result is a value derived from either an unlinked incoming root or an opaque pointer. (XS016, XS017)

The comparison root is R, formed along the evidenced BE0784–BDD248–BDCFB4 path. Its producer destination is `u32(R+0xC04) + 4*prior_u32(R+0xC08)`. The five other calls were checked one by one against that specific base and cursor expression.

| Callsite | Last argument definition and point where proof stops |
| --- | --- |
| 0x00348C6C | Load from the caller's entry base at +0x27C; the pointee is opaque. |
| 0x0034B6BC | Load from another caller's entry base at +0x27C; pointee again opaque. |
| 0x009413E8 | Selected base plus +0xC04, beginning with the r0 copied at disputed entry 0x00941334. |
| 0x00941AF8 | Selected member at +0xC04 from an incoming base and locally derived selector. |
| 0x00AEF1FC | Selected member at +0xC04 from an incoming base and an argument-derived selector. |

CBC69C itself first loads a pointer from incoming A+0x64, and conditionally loads a halfword count from that pointee at +6. If the count exceeds the incoming index, its later access retrieves the word at pointee+8+4*index, otherwise returning zero. The earlier description of that later indexed load as the first memory read was corrected. Even a hypothetical proof of A equalling the producer's loaded base would still leave the subsequent pointee and accessed interval to identify. (XS017)

The follow-up concluded that zero of five callers proved shared identity and zero proved different objects. The five cases remained U. This is the correct distinction between a missing relation and a contradicted relation. Under the bounded scope the first two branches ended at opaque members, two ended at unlinked entry parameters or members, and one ended at disputed entry metadata. There was no reason to reopen the entire engine or assume a value across any of these breaks. (XS017, XS018)

## A prologue after a return

The unresolved argument at 0x009413E8 focused attention on 0x00941334. The index includes that address in source ID 16550, whose stated start is 0x00941234 and end is 0x00941540. The primary local window spans 64 bytes around the disputed point. At 0x0094132C, before the new save sequence, an unconditional stack load transfers PC and advances SP by 0x20. The next word at 0x00941330 is an indexed literal with three separately checked PC-relative load references. At 0x00941334 the code saves ten core registers including LR, and later saves two double registers. Its local stack decrement is 0x38 bytes. It copies incoming r0 to r5 before overwriting r0. (XS019)

A valid PC load interrupts natural sequential execution. Thus the preceding return and literal cannot supply entry r0 for the later save sequence by simple fall-through. The stack return may still have been given an explicit address that points there; the actual saved PC provenance is unknown. The three additional literal-user windows are four bytes each. Their ARM PC-relative calculations reach the literal, rather than the adjacent save sequence. No original-body metadata establishes a new entry. The shape of a prologue by itself supplies only a candidate.

There is a useful conditional local expression even with the boundary open. If entry is at 0x00941334, the observed register copies and scaled selector arithmetic yield r4 equal to incoming r0 plus 0x130 times incoming r1 plus 0x240, modulo 32 bits. The later call's first argument can be described relative to the r5 established from that hypothetical entry. The provenance of its incoming r0 remains independent of that calculation. (XS019)

## The negative exact-target search

To get beyond the covering function label, the historical audit checked names, starts, callers, xrefs, constants and exact pointer-word encodings for the disputed address. None had an indexed exact-target hit. It then streamed 508,261 four-byte records with an ARM immediate branch-pattern encoding rather than trusting the index's call and xref classification. Each target calculation decoded the signed displacement and PC bias, with the H bit handled for the BLX immediate form. No match to 0x00941334 was found. This bounded scan deliberately included data-looking rows with equivalent opcode bits because the aim was to avoid relying on the existing mnemonic classification. (XS019, XS020)

The negative result concerns the available index's aligned A32 immediate-branch words and literal-sized pointer candidates. Indirect register transfers, synthesized/split addresses, halfword Thumb bodies, omitted instruction records and unparsed data remain outside its completeness claim. For mixed ARM/Thumb code an instruction-mode-aware examination and the corresponding branch encodings and pointer state bits are necessary for the same kind of search coverage. The saved audit did not perform that broader examination. Even a general read-only image scan would require distinguishing possible data-pattern hits from executable references.

The source schema lacked original function-body, creation or thunk metadata. At the end of this unit there was no verified real incoming edge, no function-table location to examine, and no last definition of external r0. The study therefore retained the existing source owner and gave the save sequence a C-grade entry-shaped description with U-grade form and callers. Its later r5 propagation can remain valid under the hypothetical entry without assigning it an independent callable function. The next work order checked only availability of matching source metadata; if unavailable, the branch was to be parked instead of repeating the same index search. (XS019, XS021)

Historical verification regenerated four windows, checked unchanged source identity and the exact-target result, and retained the U entry status. The corresponding five-caller verification had passed with thirteen windows and five unresolved roots. These are extraction and documentation outcomes. They are insufficient to determine whether output data reached any external device or whether resource use ended.
