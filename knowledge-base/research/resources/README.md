# File formats and native data tables

These studies document the boundaries between container bytes, serialized engine records, localized names, native executable tables and the mod's derived inputs. The common case is MH4G JPN v1.2 or MH4U USA/EUR v1.1. The MHXX command-bank comparison explicitly identifies the other game's structures.

| Study | Main subject |
| --- | --- |
| [ARC and localized resource selection](archives.md) | Version-specific readers, compression, ordering and repacking, bounded Western filesystem access |
| [Layout tables and atlas authoring](layouts.md) | LYT record walks, pointer relocation, shared pools, typed resource selection and transparent-cell checks |
| [Message catalogs and native file readers](localization.md) | Native LMD messages, language IDs, name-table transport, region-specific resource API |
| [Animation banks and sound schedules](animation.md) | LMT slot relocation, codec dependencies, event durations and MSS nested offsets |
| [Command and hit data](native-tables.md) | Foreign XFS command records, native MH4G halfword command rows, W14 hit-profile and parameter formats |

The [finding register](findings.tsv) indexes individual contracts. The [source register](sources.tsv) identifies the exact reviewed source files by SHA-256. Source IDs in each study refer to that register. For descriptions of runtime action selection, particular effect resources and equipment identity, follow the corresponding [Valor](../valor/README.md), [GP ring](../ring/README.md), [appearance](../appearance/README.md) and [QoL](../qol/README.md) studies.

## Evidence scope

A means confirmed within the stated method and claim. B means a strong, bounded inference. C means candidate, U unresolved, and X invalidated. A file-reader result can be A for its checked layout and remain insufficient to establish native resource admission, visible output or hardware behavior. Serialized offsets, native virtual addresses and mod-owned fields are distinct domains. The regional address columns index only qualified target-image locations. Source-title addresses and file-relative offsets appear in the prose or object fields.

The maintained repository tools operate on supplied private inputs or synthetic fixtures. Where a contract is specific to a historical tool, the study identifies it as such and gives the verified limits. No archive input, generated resource, native executable or complete original table is included here.
