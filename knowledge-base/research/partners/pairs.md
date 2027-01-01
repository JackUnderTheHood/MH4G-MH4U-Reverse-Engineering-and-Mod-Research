# Seltas and Seltas Queen do not search in the same order

A typed partner is different from a damage source or a target score. Keep three addresses separate. O is the roster actor. S is the pointer at O+0xE28. P is the family-specific pointer at O+0x8D88. The probes give S and P different storage, put misleading values in the wrong location and check every write.

| Side | Candidate raw byte at S+0x1C0 | Partner field | If the first matching candidate fails the action check |
| --- | --- | --- | --- |
| Seltas family (0x19 / 0x5E) | 0x1A or 0x5F | P+0x50 | Stops with a null partner |
| Queen family (0x1A / 0x5F) | 0x19 or 0x5E | P+0 | Continues to later slots on a fresh search |

The checks in [partners_probes.py](../../tools/partners_probes.py) vary the raw bytes. Applying the same gameplay name to every variant would require separate identity evidence. See [the historical partner tests](../monsters/aggro-experiments.md) for the scope of the observations.

## Forward link

J12-14642 resets the family state, clears P+0x50, writes 1,170 to the resolved parameter record +0x64, then scans up to 32 slots. It **stops at the first raw match**, before testing J12-16499. Group 11 or 14, or group 12 with ID 255, prevents installation. Placing a second acceptable Queen at slot 31 does not change this outcome.

J12-14653 checks the proposed Queen and writes the same member. Null, a different raw byte or an excluded action clears the pointer. A valid write returns one. This setter can run without a complete roster scan.

## Reverse link

When the Queen has no partner, J12-14683 starts a new search. It validates each raw match before leaving the loop. A later valid actor can therefore win. The Queen stores the actor at P+0 and calls J12-14653 for the other side. The two stores have different owners and can be checked separately. A non-null prior pointer bypasses the fresh search. A bad low tag can clear it. A later action exclusion can suppress the associated state while leaving that pointer present.

## Two address traps

- On JPN the Queen routine begins at **0x00775784**. The historical 0x007757C0 is a loop at +0x3C. A pre-bound trial bypasses that loop. Use the entry for identity and the loop for an observation.
- J12-14642 begins at **0x007662BC**. The old ten-instruction span ends before the loop. In the three tested programs the ARM path executes offsets +0x24, +0x28 and +0x2C in sequence. The historical JPN label J12-14643 at 0x007662E6 is inside the instruction at +0x28. Keep its archival ID for old citations. This path supplies no separate start or Thumb target there. Read the [transfer review](../../functions/flow-review.tsv) for the apparent incoming edge.

IF026 and IF027, the field cards and the two field contracts now use the family work base. Their old evidence and confidence still identify the original scope. PTF021 and PTF022 supply the newer three-build checks.
