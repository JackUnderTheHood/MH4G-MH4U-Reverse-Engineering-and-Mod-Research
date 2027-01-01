# Native equipment and layered appearance research

Read [the shared grid, relic glow and linked set study](linked-sets.md) alongside [the equipment set routes](../qol/10-equipment-sets.md).

This collection follows the MH4G JPN v1.2 and MH4U USA/EUR update targets used by the Layered Equipment project through the R2 v1.2.8 release and the later v1.3.0 component review. It covers the game's equipment structures and the independent appearance implementation that uses them. The findings index identifies the region and evidence boundary of each observation. Historical prototypes and the earlier Modernized line have different behavior from v1.2.8.

| Study | Subject |
| --- | --- |
| [equipment.md](equipment.md) | Native item structures, catalogs, weapon and armor definitions, and model request ABI |
| [identity.md](identity.md) | Physical inventory identity, equipment moves, smithy upgrades, honing and Kinsects |
| [models.md](models.md) | Models, colors, sex compatibility, preview projection, field and sound readers |
| [menus.md](menus.md) | Native Item Box, layouts, display markers, camera and hunter editor |
| [outfits.md](outfits.md) | Forty independent outfits, forty native equipment sets, preview editor, persistence and migration |
| [text.md](text.md) | Native text entry, initials and full Pinyin, controller focus, fonts and regional language selection |
| [validation.md](validation.md) | Evidence history, corrections, test methods and outstanding runtime questions |

[findings.tsv](findings.tsv) is the machine-readable index. [sources.tsv](sources.tsv) identifies local evidence by safe description and SHA-256. Source IDs in the studies refer to that ledger. No source data, executable instructions or game assets are included here.

Grades have the following scope: A is directly checked against identified native code or a linked offline replay, B is supported by source analysis or a saved structured observation, C is a working interpretation or design choice, U is unresolved, and X is a corrected or rejected assertion. An A-grade CPU result does not establish displayed pixels, audible output or physical hardware behavior. Region columns are independent addresses when the corresponding region was studied. Blank columns mean that an address is omitted or unestablished there.
