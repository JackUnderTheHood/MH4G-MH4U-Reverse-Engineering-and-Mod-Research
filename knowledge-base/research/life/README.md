# Weapon Honing: Life reverse-engineering studies

Weapon Honing: Life in MH4G and MH4U connects the equipped weapon's honing selector to a conditional recovery branch in the generic hit resolver. The standalone v6 modification changes the admission and recovery policy while retaining the native HP application and damage accumulation machinery. Later plugin implementations revisit source identification, resource lifetime, and ownership.

| Study | Main subject |
| --- | --- |
| [Native recovery](native.md) | Selector localization, admission gates, seed generation, probability, cooldown, healing arithmetic |
| [Damage resolution and HP](damage.md) | Event records, factory provenance, physical and elemental damage channels, accumulator and later HP writer |
| [Charge Blade phials](phials.md) | Impact and Element phial creation, emission and contact identities, defensive exclusions |
| [Weapon coverage](weapons.md) | Gunlance final-source correction, bowgun penetration and rapid fire, direct-hit coverage and limitations |
| [Presentation and ABI](presentation.md) | Effect isolation, body binding, timer lifecycle, calling conventions and hardware correction |
| [Versions and regional integration](versions.md) | Policy revisions, independent port signatures, v6.1, 3GX ownership and validation |

The [finding register](findings.tsv) records individual sites, fields, experiments and unresolved questions. The [source register](sources.tsv) identifies the reviewed historical reports and source files by ID and SHA-256. References in the studies correspond to those IDs. The [gameplay guide](../../../equipment/honing-life/README.md) describes the available implementations and user-facing controls.

## Reading the evidence

The grades apply to individual claims. A denotes a direct structural determination or a controlled result with consistent measured evidence. B denotes a bounded static inference or fixture result. C covers reported gameplay observations. U marks an unresolved question. X preserves a contradicted interpretation. The region columns contain verified native addresses or explicitly labelled hook/data sites, as appropriate. A private wrapper is an implementation entry, with its own contract.

Damage contributions, final submissions, subsequent monster HP changes, healing arguments and displayed effects are distinct stages with different sampling requirements. Per-packet records and unclamped HP deltas can corroborate each other under clean controls. Timing is expressed in game update units unless an independent elapsed-time measurement exists. Offline ARM replay, emulator experiments and actual Luma hardware observations establish different parts of the implementation's behavior. Unobserved weapons, attack families and execution states remain open.
