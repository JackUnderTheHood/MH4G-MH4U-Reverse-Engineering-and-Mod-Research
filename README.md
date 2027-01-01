# MH4G / MH4U Reverse Engineering & Modding Research Repository

Explore how **Monster Hunter 4G** and **Monster Hunter 4 Ultimate** handle combat, equipment, quests and maps. This repository brings together **JackUnderTheHood**’s mod source, build tools and reverse-engineering notes for **MH4G JPN v1.2** and **MH4U USA / EUR v1.1**. The supported Chinese translation for the Japanese game is supplied separately.

[Function cross-reference](knowledge-base/regional/cross-reference/README.md) · [Knowledge base](knowledge-base/README.md) · [Mod sources](#for-developers-and-researchers) · [Player guides](#for-players) · [Build and test](docs/rebuilding.md) · [License](#license)

| Start here | What you can do |
| --- | --- |
| [Compare game versions](knowledge-base/regional/cross-reference/README.md) | Look up a Japanese, US or European address. The index starts from **26,246 Japanese entries**. **3,398** rows have reviewed matches in all three regions. |
| [Understand a mechanic](knowledge-base/research/systems.md) | Browse **505 studies** across 25 subjects, check the [evidence grades](knowledge-base/validation/README.md) and follow [open questions](docs/phase3-gaps.md). |
| [Trace a mod](knowledge-base/development/README.md) | Follow 40 development cases from a gameplay question to source, tests and remaining uncertainties. See the [development environment](docs/development-environment.md) and [AI guide](AI_DEVELOPMENT_GUIDE.md). |
| [Find a playable release](docs/getting-started.md) | Choose a package for your region and [check for overlapping mods](docs/compatibility.md). This source archive contains no game assets or installable mods. |

**Latest source update** · [Hunter storage and linked appearances](docs/storage-update.md) covers [Q23–Q25](qol/storage/README.md) and [Layered Equipment](equipment/layered-equipment/linked-sets/README.md) from v1.3.0. The latest complete package reproduced here is [v1.2.8](docs/reproduce-128.md).

## Try a lookup

From the repository root, use CPython 3.12 to look up the US damage accumulator. The result links the address to Japanese entry `J12-16091` and the corresponding European address. You can run the query without a game installation.

```sh
python -B knowledge-base/query.py --cross-reference --region usa --address 0x0092FD6C --details
```

The [function guide](knowledge-base/functions/README.md) explains how we assigned **3,399 Japanese roles**. A reviewed match across regions and a confirmed purpose answer different questions. The [research report](docs/phase3-migration.md) shows how the counts overlap.

## For players

| I want to… | Where to look | What to check |
| --- | --- | --- |
| Block during Charge Blade attacks | [Original GitHub downloads](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/releases/tag/v4.0.0) · [Guard Point guide](weapons/charge-blade/README.md) | Choose Fast Morph v4 for one move or Combined v1 for both. These patches are for Azahar. [v3.0.0](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/releases/tag/v3.0.0) is an older release. |
| Recover health when I deal damage | [Life on Nexus Mods](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/11) · [Life v6](equipment/honing-life/README.md) | The corrected v6 patch already includes both Guard Points (GPs). |
| Change gathering, map or other quality of life settings | [QoL on Nexus Mods](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/16) · [Controls and saved settings](qol/settings/README.md) | The stand-alone Japanese and Western builds have different options. |
| See damage numbers or change how my gear looks | [Mod pack on Nexus Mods](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/17) · [Modernized](integrations/modernized/README.md) | Use the Item Box for [layered equipment](equipment/layered-equipment/README.md). [P7](combat/damage-display/plugin-3gx/README.md) is the earlier damage plugin with QoL. |
| Try Valor or Hybrid style and flatter maps | [Valor and Flattened Terrain on Nexus Mods](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/19) · [Meadow](integrations/valor-flattened-terrain/README.md) | Use the resources for your game region. Feedback test.7 is a separate test build. |
| Edit a map | [Windows editor 0.12.4](terrain/editor/README.md) · [Terrain exports](terrain/flattened-terrain/README.md) | The editor and the exported maps have separate version numbers. |

The links above lead to earlier publications and project guides. A mod page can list several versions. Use the [release list](catalog/releases.json) and [ZIP names and checksums](catalog/kits.json) to identify the exact build discussed here.

## For developers and researchers

| Component | Source and technical evidence |
| --- | --- |
| 01 · [Fast Morph Slash GP](weapons/charge-blade/fast-morph-gp/README.md) | [Historical builder](weapons/charge-blade/fast-morph-gp/src/ips/) · [native guard and contact](weapons/charge-blade/research/native-mechanics.md) |
| 02 · [Charged Double Slash GP](weapons/charge-blade/charged-double-slash-gp/README.md) | [Combined sources](weapons/charge-blade/charged-double-slash-gp/src/ips/) · [idle and chained charge](weapons/charge-blade/research/charge-combos-and-presentation.md) |
| 03 · [Valor Charge Blade](weapons/charge-blade/valor/README.md) | [Style, guard, shield and phial behavior](weapons/charge-blade/valor/research/combat.md) · [command generators](weapons/charge-blade/valor/tools/README.md) |
| 04 · [Weapon Honing — Life](equipment/honing-life/README.md) | [Eligibility and cooldown](equipment/honing-life/research/validation.md) · [standalone](equipment/honing-life/standalone/README.md) · [integrated](equipment/honing-life/src/) |
| 05 · [Quality of life](qol/README.md) | [Original Q1–Q21 stages](qol/features/README.md) · [Q1 through Q25 research](knowledge-base/research/qol/README.md) · [who owns each later fix](qol/ownership.md) · [original labels](qol/settings/labels.json) |
| 06 · [Layered equipment](equipment/layered-equipment/README.md) | [Native UI and models](equipment/layered-equipment/research/native-interfaces.md) · [data tools](equipment/layered-equipment/tools/README.md) |
| 07 · [Terrain Editor](terrain/editor/README.md) | [WPF source](terrain/editor/src/) · [user guide](terrain/editor/docs/Guide.md) · [tests](terrain/editor/tests/) |
| 08 · [Flattened Terrain](terrain/flattened-terrain/README.md) | [Plans](terrain/flattened-terrain/plans/) · [release chain](terrain/flattened-terrain/recipes/release-chain.json) · [regional transfer](terrain/shared/README.md) |
| 09 · [Damage display](combat/damage-display/README.md) | [Shared methods](combat/damage-display/shared/README.md) · [native CRO](combat/damage-display/native-cro/README.md) · [CTRPF/3GX](combat/damage-display/plugin-3gx/README.md) |
| 10 · [Reverse-engineering knowledge base](knowledge-base/README.md) | [Topics and evidence](knowledge-base/indexes/) · [component links](knowledge-base/topics/component-bridges.md) · [offline query](knowledge-base/query.py) |

Start with [the Charge Blade hub](weapons/charge-blade/README.md) for combat, [the terrain hub](terrain/README.md) for editing or [the research index](docs/research-index.md) for cross-system questions. The [Shared Adapter](shared/adapters/README.md), [region tables](shared/regions/README.md) and [build driver](shared/build/README.md) serve multiple components.

### Find the evidence behind a change

The [knowledge base](knowledge-base/README.md) covers all 26,246 entries in the Japanese v1.2 function inventory. It names a function only when evidence supports a specific role at that entry. Western addresses come from separate comparisons.

Run these examples from the repository root. The first follows a Guard Point across code, effects and tests. The second opens an interior address. The third shows the Guild Quest expansion in the integrated v1.2.8 build.

```sh
python -B knowledge-base/query.py --mechanic "Charge Blade Guard Point" --type study
python -B knowledge-base/query.py --address 0x00BD1BA8 --details
python -B knowledge-base/query.py --stage Q22 --type study
```

See the [query guide](knowledge-base/tools/README.md) for object layouts, evidence grades and a reusable local SQLite database.

## First checks

Open a terminal in the repository root and run these commands with CPython 3.12. Leave assertions enabled. You can run all five checks without game files.

```sh
python -B tools/check.py
python -B -m unittest discover -s tests
python -B tools/gp.py
python -B tools/demo.py
python -B knowledge-base/query.py --check
```

The [build guide](docs/rebuilding.md) explains which checks you can run with this checkout alone and which builds need your own game files or tools. The [verification report](docs/verification.md) separates file comparisons from observations in Azahar and on a 3DS.

[What we recovered](docs/migration-status.md) · [Development history](docs/development-history.md) · [Contribution guide](CONTRIBUTING.md) · [Update walkthroughs](docs/updates.md) · [Release checklist](docs/release-process.md)

## License

The [MH4G / MH4U Mod Research License 1.0](LICENSE.txt) lets you study, modify, port and share the covered code, tools and research for free. You can release a free mod without publishing your own source code.

**No paid mods or paid distribution.** Do not charge for downloads, early access, updates, unlocks or mod packs. This includes builds reserved for paying subscribers, even if you also offer a free copy or release the build for free later. Voluntary tips and sponsorships are welcome when supporters get no special access. You can monetize videos, streams and tutorials as long as the materials and mods stay outside any paywall.

When sharing covered material, including in a compiled mod, include the license, keep the copyright and attribution notices, credit JackUnderTheHood and other credited authors, link to this repository and describe your changes. For binaries, you can put these notices in an accompanying file or credits screen.

The license grants no rights to Capcom content or third-party materials. It leaves unprotected facts, ideas, individual addresses and independent work that needs no permission unaffected.

[Credits](CREDITS.md) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [What to check before publishing](docs/clearance.md)
