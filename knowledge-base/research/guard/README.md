# Charge Blade Guard Point studies

This collection documents reverse engineering of the two Guard Point additions released for MH4G JPN v1.2 and MH4U USA/EUR v1.1 on August 16, 2026, and the related AED recovery experiment. The original standalone Fast Morph GP v4 and Charged Double Slash GP Combined v1 IPS packages have different coverage from the later shared plugin.

| Study | Principal evidence and subject |
| --- | --- |
| [Fast morph](fast-morph.md) | Input directions, Action and motion identity, timing measurement, historical overlay and causal experiments |
| [Guard contact and recoil](guard-contact.md) | Player/state layouts, native window producer, contact acceptance, guard performance and result transitions |
| [Phial burst collision and damage](phial-burst.md) | Red-shield gate, object lifecycle, hitboxes, geometric pairing, per-part result handling and HP adjustment |
| [Charged double slash](charged-double-slash.md) | Charge-hold entries, release timing, continuation on small and medium recoil, combined release and later entry audit |
| [Regional builds and ABI](regional-and-abi.md) | Independently relocated native sites, package ownership, recovery, emulator and hardware evidence |
| [AED recovery](aed-recovery.md) | Motion and attachment ownership, resource formats, animation candidates, cursor and contact tests, unresolved integration |

The [finding register](findings.tsv) indexes the individual mechanisms, addresses, fields, experiments and corrections. [Source IDs](sources.tsv) identify the reviewed records by SHA-256. Parenthetical source references throughout the studies correspond to those IDs. Original game data, historical runtime dumps and diagnostic inputs are retained separately. Address values and field offsets refer to the exact update and object type stated alongside the finding.

### Reading the evidence

Grade A records a verified structural determination or a controlled finding supported by the relevant native or compiled path. Grade B records a limited fixture, structural inference or offline candidate. Grade C records a bounded observation reported during play. Grade U records an unresolved result. Grade X records a contradicted or withdrawn interpretation. The grade applies to the claim and its scope.

The gameplay and visual observations came from manually supervised emulator sessions. Static branch and structure analysis, deterministic packaging, actual contact classification, visible burst, entity HP path and physical hardware qualification are distinct measurements. The source dates record research checkpoints. Dynamic object addresses are intentionally omitted because ownership and allocations must be rediscovered after a cold start.

The established fast and charge mechanics use the game's own guard state, recoil classification and phial burst submitter. Earlier successful implementations and diagnostic probes are recorded to explain how the final mechanism was isolated. Their construction and execution conditions belong to their historical experiments.
