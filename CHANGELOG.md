# Change history

## Unreleased · Source and research license

- Added the [MH4G / MH4U Mod Research License 1.0](LICENSE.txt) for covered original code, tools and research. It permits free distribution with attribution and prohibits paid mods, including paid early access. Third-party terms and existing release files are unchanged.

## Unreleased · Hunter storage and linked looks

- Added [Q23 to Q25](qol/storage/README.md) and [the appearance update](equipment/layered-equipment/linked-sets/README.md) from the separately maintained v1.3.0 components. Added four studies, 131 scoped findings and four development cases. Historical release recipes are unchanged.

## Unreleased · Phase 3

- Expanded the [knowledge base](knowledge-base/README.md) to 505 studies and 11,312 findings. Added evidence for the guild and outfit hooks, stock transfers, monster decisions, combat, rendering and field ownership.
- Reviewed 3,399 Japanese roles and 3,398 regional entry matches. The [comparison](docs/phase3-migration.md) explains why the two lists differ.
- Added [development cases](knowledge-base/development/README.md), type and slot lookups, structured queries, format checks and a guide for [AI-assisted work](AI_DEVELOPMENT_GUIDE.md).
- Documented the [v1.2.8 build](docs/reproduce-128.md), including private input reconstruction, packaging, historical differences and [open checks](docs/phase3-gaps.md).

## Unreleased · 2026-12-29

- Added a [function cross-reference](knowledge-base/regional/cross-reference/README.md) for all 26,246 Japanese entries. It separates 86 previously reviewed mappings from 24,946 static leads and 1,214 open rows.
- Added [lookup by Japanese role](knowledge-base/regional/cross-reference/named.md), reverse address search, an offline viewer and single-file TSV export. The optional SQLite cache now uses schema 10.
- Recorded the [MH4UltimateDC profiles and reference revision](knowledge-base/regional/cross-reference/sources.json) and added repeatable checks for all three builds.

## Unreleased · 2026-12-28

- Added the [Japanese v1.2 inventory](knowledge-base/functions/README.md) and separate checks for call targets, interior locations and historical discrepancies.
- Compared every indexed address and owner with the original listing. [The extra counts](knowledge-base/functions/README.md#what-does-the-instruction-count-measure) show where a row describes data, where an address occurs only in the listing and where a start needs closer review.
- Connected [98 English studies](knowledge-base/research/README.md) to source digests, graded findings, earlier interpretations, data tables, layout bounds and regional tests.
- Added [queries](knowledge-base/tools/README.md) for functions, fields, systems, QoL stages, supported build pairs and the two damage-display routes. A local SQLite copy is optional. Filters apply to exact matches and to the other locations in the same function.
- Rechecked all ten components. The [migration report](docs/research-migration.md) distinguishes the six later v1.2.8 package inspections from the 36 earlier package reconstructions. The mod binaries and release inventories are unchanged.
- Simplified the [single-room preview](terrain/flattened-terrain/authoring/reports/room-geometry/lab/). Exact Terrace and Meadow exports use the [original release notes](terrain/flattened-terrain/README.md#historical-package-templates) as private inputs.

## Unreleased · 2026-12-25

- Brought ten components into one repository. Start with the [Charge Blade guide](weapons/charge-blade/README.md), [component list](catalog/modules.json) or [game versions](catalog/targets.json).
- Restored the tools that build Fast Morph v4, Combined v1 and Life v6. Kept the later Life v6.1 experiment separate.
- Rebuilt the regional 3GX plugins and checked the contents of the historical ZIPs.
- Moved QoL fixes from other packs back to the components that implement them. Each pack still selects the versions it originally used.
- Restored the tools for layered equipment, the Windows editor and the sequence of terrain edits through Meadow.
- Put the shared damage research beside the native CRO and 3GX implementations. Linked all nine modding components to the knowledge base.
- Added checks for the public files, a read-only update preview, rollback examples and a CI workflow that needs no game files.

See [what we recovered](docs/migration-status.md), [how the mods evolved](docs/development-history.md), [test results](docs/verification.md) and [original filenames and hashes](catalog/releases.json). Existing releases are unchanged.
