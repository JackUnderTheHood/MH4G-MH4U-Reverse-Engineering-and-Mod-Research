# Phase 3 source and exclusion review

This review concerns the local source candidate. The [release boundary](clearance.md) still applies. A reproducible build confirms the selected inputs and outputs. It does not give permission to redistribute those inputs.

## Decisions at intake

The private request defines three excluded work streams. Their identifying terms and paths stay in the private audit. The same rule applies to direct material, extracts, merged reports, design notes, derived tables, mappings, package inputs, generated data and indirect citations.

| Boundary | Retained evidence | Withheld material |
| --- | --- | --- |
| 1 | Independently sourced combat, timing, weapon HUD and effect studies | The separate move-set project and its descendants |
| 2 | Normal Terrain Editor, stock area transitions and the released Flattened Terrain workflow | An experimental map branch, dedicated loader and dependent material |
| 3 | Independently evidenced Charge Blade operations, ordinary combat data and field observations | A separate authoring platform and its specialized analysis |

A newer combined release failed the intake boundary. Full package reconstruction stops at the independently reviewed v1.2.8 line. The later [component review](storage-update.md) uses separately maintained storage and appearance sources, stock site checks and the earlier clean profile. It does not import the intervening mixed build or its runtime observations. A shared native address is eligible only through a separate permitted source. The Japanese inventory predates these joins. Keeping an inventory row does not import a later interpretation.

## What the audit checks

1. Start from the frozen earlier source map and original file identities. Follow each public locator through the [import book](../catalog/imports.json), including its digest-checked parts. Resolve a historical note to its preserved revision when a later revision crosses the boundary.
2. Check each new study source, upstream path, archive member and generated dependency against the private source records. Review normalized source text and indirect references. For non-text inputs use identified digests and the allowed transformation. An opaque input cannot be cleared by a keyword search.
3. Inspect the selected output separately. Check names, links and anchors, code and data syntax, private paths, credentials, unexpected binary content, language exceptions and references to the three excluded streams. Examine matches in context. Existing game terminology, vector drawing syntax and numeric addresses can match short patterns without importing project material.
4. Lock reviewed file contents in the [allowlist](../catalog/allowlist.json). Recheck the clean text export and compare each path and digest. The list excludes its own digest. The corresponding private manifest records it.
5. Retain the private source map, original projects, research archive, test inputs, SDK, game material, saves, compiled outputs, full logs and generated databases outside this candidate. A source ID or a checksum is a locator. It does not supply a private file.

## How to review a later change

Use [the trace instructions](../CONTRIBUTING.md) and [the scope rules](clearance.md) before refreshing any allowlist. A renamed upstream file, new dependency or changed digest reopens that dependency for review. Stop at an unverified parent and retain the last verified version. Preserve a separate omission record when the evidence cannot be used.

No installation, release, repository publication or public clearance follows from this local review. See [the migration](phase3-migration.md) and [remaining limits](phase3-gaps.md).
