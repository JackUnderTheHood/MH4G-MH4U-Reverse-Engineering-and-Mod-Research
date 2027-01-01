# What can go in a source release?

The [MH4G / MH4U Mod Research License 1.0](../LICENSE.txt) applies to the original material covered by its terms. Permission to share those files does not extend to game assets or third-party dependencies. Review the contents of each source or binary release separately.

A clean export contains the [reviewed files](../catalog/allowlist.json) and the list itself. The original file paths and the reasons for leaving material out are in a separate private record. Passing a file check does not give permission to distribute that file.

| Component | In the source tree | Kept private or left out | Check before publishing |
| --- | --- | --- | --- |
| Fast Morph GP | Project builders, relocation code, expected original instructions, verification hashes and original guide templates | Archived IPS and ZIPs, game images, traces, raw listings | Preserve [attribution](../CREDITS.md), authored guide languages, original release IDs and regional compatibility. |
| Charged Double Slash GP | Combined builder, predicates, failure analysis and tests | Native images, emulator material and early unsafe test patches | Check where the patches overlap and which actions open a Guard Point. Preserve the Hazerou credit. |
| Valor | Project-specific source, regional differences, prototypes, header generators, combat study | MHXX and MH4 game inputs, W14 data, compiled headers, complete command rows, capture and sound resources | Check permission to share derived files, animations and audio. Keep prototype and feedback identities separate. |
| Life | Recovery and selector algorithms, portable builders, cooldown model and evidence | Original game code, memory captures and the unsafe build that wrote its timer to executable memory | Preserve the hardware correction. Exclude the unsafe build from any recommendation. |
| QoL | Feature implementations, registered settings, project captions, revision overrides, tests and generators | Quest lists, atlases, extracted layout data, recorded frames and localized map archives | Review authored translations and reference terms. Generate native tables privately. |
| Layered equipment | Native hooks, appearance logic, MTG1 reader, layout and catalog generators, Chinese search initials | Actual name lists, generated catalogs, font measurements, game controls, model data and localization assets | Check project labels, Windows ICU output and design credits. No reference plugin, binary or source tree is included. |
| Terrain Editor | C# and XAML, project formats, guides, build and test hosts | Executables, original resource archives, user directories, settings, screenshots and game previews | Confirm release terms for the desktop source and generated editor package independently. |
| Flattened Terrain | Authored project plans, geometry rules, coordinate transforms, constraints, recipes, hash manifests and readback tools | Edited ARC, VFT and quest files, ZIPs, captured terrain data, textures, raw external fixtures and the original Terrace and Meadow notes | Review the small plan files as authored edits. Reassess rights to every game-derived output before distribution. |
| Damage display | Shared event analysis, native author assembly, plugin sources, interface metadata, private-input checks | R3 binaries, font material, atlas, mesh, glyph bounds, captures, memory snapshots, diagnostics and executables | P7 conversion source remains incomplete. Check the font and linked runtime notices. Keep native CRO research separate from installable artifacts. |
| Knowledge base | Curated IDs, topic summaries, evidence grades, scoped address mappings, query tool | Original databases, backups, disassemblies, raw evidence, memory and user records | Review new evidence links and descriptions individually. Preserve uncertainty and source scope. |
| Shared systems and integrations | Shared Adapter, header and library versions, link instructions, dispatcher, checksums and original notices | SDK trees, third-party libraries and tools, installers, private archives and live-process scripts | Check the [actual linked dependencies](../THIRD_PARTY_NOTICES.md) and restore missing notices in any new package. |

## Research files

The [Phase 3 scope review](phase3-exclusions.md) covers direct and indirect material. The [reproduction guide](reproduce-128.md) identifies private inputs. Keep the local database, combined exports, game data, compiler products and logs outside the source candidate. A digest records which input was used. It grants no permission to distribute that input.

- The [function inventory](../knowledge-base/functions/README.md) contains addresses, structural counts and typed references. Check that a proposed addition contains no instruction bodies, executable bytes, instruction databases or dumps.
- [Study reports](../knowledge-base/research/README.md) give original descriptions and cite evidence by ID and SHA-256. The [source receipts](../knowledge-base/research/records/) expose only a broad subject, a project key, a marker when available and identity metadata. Full reports, original names, local paths and raw observations stay private.
- The [table register](../knowledge-base/data-tables/README.md) identifies records that could be described safely, summarized by counts or represented by a digest alone. Preserve those distinctions when extending it.
- A source citation can refer to an upstream dependency or an outside comparison. Follow the [third-party notices](../THIRD_PARTY_NOTICES.md) for the version actually distributed. Attribution, artifact identity and permission to redistribute are separate checks.
- Keep local database builds and temporary exports outside the repository. Check changes against [the source map](../catalog/imports.json) and [reviewed digests](../catalog/allowlist.json). A file that passes automated checks still needs maintainer review before publication.

## What the file records contain

The [release list](../catalog/releases.json) identifies the original GP commit. Public records use relative paths and SHA-256 checksums. Where a name is private, a short identifier stands in for it. ZIP recipes list names and checksums for the files inside each archive. They contain no file contents.

Review any compiled mod, Git LFS object, attached archive, screenshot or Git history separately. A file deleted from the working tree can still be present in an older commit.

If the origin or terms of a file are unclear, keep it private until you have checked its version, use, notices and any required permission. See the [release checklist](release-process.md).
