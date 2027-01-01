# From inventory to candidate

## Identity before interpretation

The September 4, 2026 structural census aggregated the complete saved JPN v1.2 index. The historical inputs were an 828,284,928-byte SQLite database and a 362,548,233-byte Ghidra listing. The database declared 4,051,400 indexed listing lines and passed its integrity check. The analysis used a read-only connection and bounded listing windows. It generated a compact function-level view with source identities, aggregate counts, structural tags and explicit relations to the prior curated research. (XS001, XS002)

| Indexed relation | Rows |
| --- | ---: |
| Functions | 26,246 |
| Instructions | 3,379,263 |
| Calls | 215,176 |
| Cross-references | 726,237 |
| Symbols | 331,201 |
| Constants | 2,013,741 |
| Memory accesses | 943,172 |

This arrangement keeps machine aggregation and semantic research separate. The generated view contained 26,246 metrics records and 42,190 tag relations. Every machine-generated semantic status was U. Of the 37 curated cards, 4 had a confirmed full-function relationship to a source record. Nineteen distinct source functions were associated with any curated entry, and 14 curated cards had no unique source function at all. Those cards included data, private overlays, incomplete producer identities and historical observations.

The inventory recorded a link classification alongside the ID. An independently identified native function, a block within a resolver, a hook site and an overlay occupying part of an indexed range have different relations. This retained a source index anomaly at record 26246, where the recorded end preceded its start. It also kept the over-grouped region at 0x00DCDC28 distinct from the private contents subsequently studied there. Source ranges represent analysis ownership and can contain data or several executable runs. (XS001)

## Metrics as routing aids

The census selected likely research targets through deterministic predicates. A function with at least 32 distinct indexed caller owners received the high fan-in tag. The high fan-out threshold was 16 distinct callee owners. The memory-density threshold was 32 indexed access rows and constant density began at 64 references. Other tags detected large ranges, few reported calls, and small wrapper-like shapes. Missing aggregates became zero. The absence of a string relation in the source schema accounts for the uniformly zero known-string metric. (XS001, XS002)

The saved implementation exposes some important limits on these metrics. Its direct-call counter increments once for each indexed call row with a recognized owner. Its indirect-call counter increments for any call kind other than plain `bl`. Consequently a conditional direct call can be classified as indirect. The written census specification describes a narrower BLX-oriented rule. For repeatable use of historical counts, the implementation's actual predicate is the relevant one. Likewise, the distinct callers/callees in the generated view map targets into indexed owner ranges. They do not distinguish every possible entry inside those ranges. (XS003)

Phase 6 later supplied a concrete control example. BDD248 had ten direct BL instructions and ten `bls` rows in the call table. The latter were unsigned conditional non-linking branches going to internal labels. Its zero return-like metric also coexisted with a verified return loading PC from the saved stack frame. The reconstruction needed the encoded control-flow forms even where the metrics looked definitive. (XS014)

## Bounded triage

Phase 4 created ten individually reviewable candidate packets. Each combined address range, ordered instruction records, register and stack observations, calls and xrefs, memory-access and constant rows, and representative caller contexts. The caller analysis compared both the common pre-call shapes and their exceptions. A packet could thus suggest a question about a wrapper or dense memory family without assigning a game role. (XS004)

| Packet | Source ID | JPN address | Indexed rows | Indexed caller owners |
| --- | ---: | --- | ---: | ---: |
| 001 | 173 | 0x001076CC | 7 | 2575 |
| 002 | 316 | 0x0010C064 | 14 | 616 |
| 003 | 4497 | 0x003003B4 | 1 | 561 |
| 004 | 21153 | 0x00BC8848 | 13 | 507 |
| 005 | 19220 | 0x00AEEBC0 | 1 | 483 |
| 006 | 318 | 0x0010C0C8 | 8 | 450 |
| 007 | 18947 | 0x00ACFA2C | 47 | 766 |
| 008 | 18921 | 0x00ACE240 | 77 | 727 |
| 009 | 15862 | 0x00900014 | 133 | 558 |
| 010 | 11470 | 0x005A3A38 | 71 | 525 |

The same phase indexed the neighborhoods of all 37 curated cards. Its first hop used incoming and outgoing calls mapped to source-function ranges. The second expanded each first-hop owner once. Twenty-three cards contributed at least one source-function ID and fourteen stayed unresolved. Seven bounded questions followed from the triage. They concerned short leaf shapes, a wrapper, an indirect-call family, a memory-dense family, a two-callee case, and two investigation neighborhoods. Even when a structural neighbor was very close to a known damage or presentation anchor, its parameters, type and lifetime still required local proof. (XS004)

## When two ID systems collide

The investigation then caught a bookkeeping mistake. Phase 4 packet ordinals followed a grouping order that differed from the Phase 3 unknown-queue suffix order. Reading the suffix as though it were the packet number assigned the wrong machine body to a stable record. The identity reconciliation joined the records using source ID, exact range, instruction-byte digest and ordered mnemonic/operand digest, with structural summaries as additional checks. The particular candidates compared for the next ABI study consequently had these identities. (XS005, XS006)

| Packet ordinal | Correct queue suffix | Source ID | JPN address |
| --- | --- | ---: | --- |
| 001 | 001 | 173 | 0x001076CC |
| 005 | 009 | 19220 | 0x00AEEBC0 |
| 009 | 006 | 15862 | 0x00900014 |
| 010 | 007 | 11470 | 0x005A3A38 |

The complete mapping resolved all ten packets. The authoritative JSON records distinguish packet ordinal and canonical queue stable ID. A separately retained four-row TSV still labels one column `canonical_stable_id` using the packet-derived suffix even where its by-address queue column identifies the correct different suffix. The two columns therefore need an address/source-ID join when using that historical table. This local publication follows the explicit JSON mapping and reconciliation report. It preserves the original source records and does not reuse their mistaken suffix. (XS005, XS006, XS007)

For a future review, identity fingerprints should precede a body comparison, then be accompanied by explicit endpoint and row-count checks. An ordered instruction-byte hash can include `undefined4` words; in this corpus its value fingerprints the indexed window, which can cover code and literals. A separate textual hash records the analysis rendering of the same source records. Neither one alone decides an ABI or source-level function boundary.

## Validation limits

The historical census and Phase 4 checks reported row coverage, referential integrity, retained source anomalies, sampled aggregate counts, and repeated byte-identical generated outputs. The census was regenerated twice with matching outputs. Phase 4 likewise reported two identical bounded-package builds. The saved census validator samples instruction, constant, memory, cross-reference and call relation aggregates and also verifies the source digest. These checks show that the extraction was repeatable and that its semantic layer stayed evidence-linked. They leave the semantics of structurally similar entries open. The [short-leaf comparison](short-leaf.md) illustrates the additional decoding and return analysis required to move beyond this stage. (XS001, XS004, XS022)
