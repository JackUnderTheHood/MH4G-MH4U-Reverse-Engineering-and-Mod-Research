# Native identity and validation methods

These studies document structural reverse engineering of MH4G JPN v1.2, concentrating on how a native entry, block, function, or field relation becomes a defensible identification. Two regional Life case studies retain the independently examined MH4U USA and EUR v1.1 evidence. The examples range from a complete indexed-function census to a single disputed entry address.

| Study | Subject |
| --- | --- |
| [From inventory to candidate](inventory.md) | Source identity, coarse metrics, graph routing, deterministic generation, candidate-label conflicts |
| [Ten packet identities](identity-recheck.md) | Complete-file and window digests, one contradictory JSON value, and independent readback |
| [Short leaves and adjacent entries](short-leaf.md) | Four dissimilar call shapes, exact-call audits, byte decoding, fall-through, and the effective return path |
| [Entry and object-root provenance](entry-provenance.md) | Caller recovery, frame boundaries, negative branch searches, read/write discrimination, field identity |
| [ABI and arithmetic boundaries](contracts.md) | Register and stack accounting, regional mapping, a mistaken function identity, finite-width arithmetic |

[Findings](findings.tsv) gives address-scoped and method-level evidence. [Sources](sources.tsv) identifies the historical records and implementations by exact SHA-256. Source IDs in the prose refer to that register. The original source corpus and its validation reports remain independently retained. The studies report historical checks and derive additional limitations by reading the saved implementations. No original builders or validators were run for this publication.

## Reading the grades

- A denotes an exact bounded fact or directly checked structural result.
- B denotes a strong inference with stated premises.
- C denotes a candidate whose identifying evidence remains incomplete.
- U denotes an unresolved proposition or a missing discriminating input.
- X denotes a specific withdrawn or contradicted proposition.

Grades attach to individual propositions. A single location can have an A-grade machine entry, B-grade interpretation, and U-grade high-level purpose. The `jpn`, `usa` and `eur` columns identify fixed addresses in the stated native update images. Interior continuations have their own block classification. A source-analysis ownership range may include multiple executable entries, literal pools and inactive padding. An object field is meaningful relative to its proven base expression. The [renderer studies](../renderer/) extend the CPU/graphics evidence and the [Life Honing studies](../life/) extend the combat-specific evidence discussed here.
