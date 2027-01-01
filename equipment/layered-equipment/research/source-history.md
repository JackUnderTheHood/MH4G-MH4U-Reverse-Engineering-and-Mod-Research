# Layered equipment by version

## Which version went into Modernized?

The Japanese Auto 1.2.0 release kept the program from integration.32. Modernized brought together the Japanese Auto Palette test.2 changes and the Western UI test.8 update to the gathering label. P7 supplied the damage display and compact GP resources.

Modernized 1.3 reused the verified 1.2.1 ELF for each game. It changed the plugin version to 1.3.0. The final 1.3 repack adjusted regional folder names and installation instructions. Its 80 runtime files matched the first 1.3 package. Within each region, Azahar and Luma3DS used the same plugin file.

| Historical artifact | SHA-256 |
| --- | --- |
| Modernized V1.2.1 ZIP | `c4d175600c5cbd20dab638baa2a6f99f2ddabc4fc62ae4ab661e5cc9fd5bef75` |
| Modernized v1.3 ZIP | `81e4f599e5e048e98e139af861f96c9b18e68382431fd6b7682d41028f51312a` |
| JPN v1.3 plugin | `3ee4d948cd6dd46249b83c1fec6eef78f1765bcf5adf00f7636982c7acb9ff77` |
| USA v1.3 plugin | `c113df6d838685f97954c31c53f7185fa63af376d74434a61bdbe1fea9efaf12` |
| EUR v1.3 plugin | `8cce78a284e1a6ad13699223a3a783b83d30a156962e27b9a321f8faa142b320` |
| JPN V1.2.1 ELF | `4be6f84c2562b03c897b7e87226aa31af576c27b41783fcbde6e4af82521fb72` |
| USA V1.2.1 ELF | `2e8b5714122e676d7ef05a854ae1b053f5be1aaa7a882bcdf61a4b9875843151` |
| EUR V1.2.1 ELF | `ce8c64a7ec9ccf88ab91bc01020800d9f90aa41886e684c698b7553e1cb1c7dc` |

Use the files under `outputs/modernized_v1_2_1/<region>/stage/source` in the original Layered Equipment project to identify the release source. The companion `stage/outputs/preview/build.json` lists the source and output hashes. The selected appearance files matched that list. The older top-level `source/menu.cpp` would give a different result.

## What changed in the Feedback builds?

The changes below build on one another. The team checked them against the original Modernized and Valor releases for Japan, North America and Europe. The historical ZIPs keep their earlier behavior.

| Feedback | Recorded change |
| --- | --- |
| test.1 | Appearance matching after item moves, direct equipment, corroborated rename and local weapon sound-bank selection |
| test.2 | Multi-stage forge chains, Insect Glaive progression, duplicate equipment one-to-one matching |
| test.6 | Shared matching plan for box markers and title preview, native hunter name keyboard |
| test.7 | Honing, feeding without leveling, Kinsect branching evolution, bowgun attachment bits and relic progression |

The test.7 change set is cumulative and accepts the original, test.1, test.2, test.6 and final input hashes. JPN has six changed host files and each western region has five. The audited release stages matched the declared original inputs of every affected file. Relative to test.6, the test.7 update changes only `wardrobe.hpp`. No additional bank version, resource or new hook is required beyond the test.6 inventory.

| Source artifact | SHA-256 |
| --- | --- |
| JPN released `wardrobe.hpp` | `dad90a8083de1649a78c73044c311b3d5d8c41cee7d3ed4901dc6e3aa82a1d78` |
| JPN test.7 expected `wardrobe.hpp` | `cf5f3b350e202d7d1b735ed5ea1c7975fcb6c35380961638789cb3c7a8a027af` |
| USA/EUR released `wardrobe.hpp` | `d4cb5b4f44a2f8d561b390f3dda4319e1c05b402fb81f027c463f11485f4a90b` |
| USA/EUR test.7 expected `wardrobe.hpp` | `e72104de0e82d7bbad381442e94396a1264cf0eb254730107fd0e559ea23d582` |
| Author's test.7 `changes.json` | `1c217d6f5de5e0cae91774221323ae456df6d19684e1bb0c6879b566ef6c5603` |
| Author's test.7 `apply.py` | `2dabd219dd9a0b4b15cb08f2a5c019dd58223c056aedad8840c19666c209f0a0` |

Test.7 includes three isolated Modernized preview builds and six Valor region/platform model tests. The source check records 24 pinned input sets and 128 file comparisons. Its linked and native growth evidence uses synthetic equipment records, modeled services and the original game's executable instructions. No game launch, real save write, physical console or audible gameplay check was part of that validation.

## What people saw in the game

Each observation below belongs to the version in the second column.

| Observation | Version |
| --- | --- |
| Both hunter preview fixes confirmed by the operator | JPN integration.31 |
| Relic armor and weapon appearance display confirmed | JPN integration.14 |
| Existing hunter editing successful | Earlier JPN integration series |
| Armor pigment confirmed | JPN Auto Palette test.2 and USA/EUR UI test.7 |
| Equipment box heading displayed normally | USA/EUR UI test.8 |
| House entry on a New 3DS confirmed | JPN Modernized V1.1.1-test.2 |
| Damage numbers on a quest hit confirmed | JPN New 3DS V1.1.1-test.4, progress code 39-77 |

The player later reported that previous fixes worked. The report did not specify the platform, region, gear or exact tests. We cannot tie that general report to a full playtest of 1.3 or Feedback test.7.

### What did the smithy review cover?

The [upgrade comparison](persistence.md) covers the JPN, USA and EUR builds for Azahar and Luma3DS. We checked that the six recorded ZIP hashes matched the six [Feedback test.7 packages](../../../catalog/kits.json). In the original project, `outputs/feedback127_test7_forge_audit/README.md` describes that offline review.

Each build was checked against 2,600 weapon IDs and 4,830 armor IDs. The armor total includes 3,160 ordinary items, 1,250 relics and 420 entries with simulated upgrade schedules. The first pass used the Japanese location for the simulated schedules in every game. That added 420 false zero limits in each Western build. The corrected pass used each region's own layout.

The review found no missing branch in the tested paths. The remaining regional differences come from the original games. It left test.7 unchanged. It did not test the smithy screen, purchase rules, messages or material costs.

Checks for each language, SD storage, sound, normal saving, model display, Luma3DS behavior across regions and online play still need separate observations.

For an in-game test, cold boot each title with a backed-up profile. Verify normal Item Box opening, home and both halls, search, preview and cancellation, donor model and pigment, cell markers, equipment details, status and presets, local quest transitions, own Guild Card, returning to title, and normal save/reload. Exercise ordinary gear growth, a repeated donor across separate identical items, honing, Kinsect feeding/evolution and relic or bowgun changes. Qualify hunter editing on a disposable profile separately. Confirm no unsupported remote appearance is substituted. Record emulator and console observations independently.

## Attribution and source dependencies

We studied JJPO / KataroXPR's MH4U Layered Equipment v0.48 for its Item Box design. Heavenfall was an early comparison. Our 3GX hooks, menu controls, equipment catalog and appearance file format are our own work. Neither reference mod is required to run this project. See [the comparison and its limits](../../../THIRD_PARTY_NOTICES.md) and [credits](../../../CREDITS.md). MHXX and MHGU helped us study presentation and armor sounds. We added the weapon sound rule for MH4G separately.

The original build consulted function-boundary metadata in [MH4UltimateDC](https://github.com/CompaLarios18/MH4UltimateDC) at `68251476c441ef0c716967b8345f1b89988dc3c8` and [mh4u-decomp](https://github.com/mhvuze/mh4u-decomp) at `f90ea9a4ed0275c43145c284307f6189ecd523e3`. Native instructions and destinations were checked against each local executable. No external implementation code from those projects was staged.

The historical Modernized build uses the shared adapter and QoL source families, the original sealed P7 Damage Display source snapshot, local P7 acceptance evidence, CTRPluginFramework 0.8.0 by The Pixellizer Group, libctru, libcwav, libncsnd, 3gxtool, and the Arm GNU cross compiler. The latest feedback's archived linked validation also depends on the separate Valor integration. These dependencies are distinct from the private game data used by the generators. The V1.2.1 archive contained dependency notices. The v1.3 player repack removed those notices while retaining runtime files. Preserve the applicable notices when assembling a distributable build.

The old project's private testing notice expressly withheld redistribution clearance for game resources, derived font assets and linked dependencies. This component contains generators and authored source. Native game executables, NCCH content, actual localized equipment-name tables, derived font/glyph assets, models, layout archives, personal data and binaries are excluded from source control.
