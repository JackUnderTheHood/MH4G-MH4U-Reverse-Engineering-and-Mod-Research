# Separate accumulation from HP

At J12-16096, hold R0 (owner), R1 (part), R2 (category), R3 (base), stack word zero (delta) and stack word one (auxiliary) apart. The probe checks the 19 jump destinations in each image before running any cases. Out-of-range unsigned categories return without a channel write.

| Category | Path |
|---|---|
| 0 through 10 | Partition minus one rejects the write. Otherwise pass the sign-extended low half of base plus delta, the auxiliary and a selector of four or eight to scaling. Add the result to the halfword at state `+0x4C4 + 16 * bank + 2 * part`. |
| 11 through 15 | Add delta directly to five successive halfwords beginning at `+0x4E4`. Category 15 also stores the part byte at `+0x7AB8`. |
| 16 | The call at `DMF021` executes, but its result is discarded. Bit 5 at `+0x7E80` or a nonzero condition at `+0x53A` enables the addition at `+0x4EE`. |
| 17 and 18 | Follow [the timed responses](responses.md). |

The first route controls partition and scaling independently. It tests eight-slot bank arithmetic at the first, fourth and last slots. Recheck the selected partition and the caller's part bound before indexing. See [the hit consumers](../impacts/README.md) for related scaling and transfer paths.

## The store that preserves the byte

`DMF022` revisits `GF099` at J12-16273. State `+0x78BD` selects `0x200`, `0x400` or both. The selected bits must be present in the halfword at R1 plus ten. The two exclusion predicates check group ten actions and a resolved program. Both lists were tested over all 256 byte values in groups nine and ten. See `DMF023` and `DMF024` for the holes.

On success R2 is added to a wrapping halfword at `+0x4FA`. Exactly 255 in R3 preserves the tag at `+0x506`. For example, 511 writes a byte of 255. A write observer also sees one byte stored at `+0x504`. The mask contains only bits nine and ten. OR followed by byte truncation preserves the old byte for every possible old value. A store trace alone would have suggested a flag change. This is a useful control when comparing a mod counter with native settlement.
