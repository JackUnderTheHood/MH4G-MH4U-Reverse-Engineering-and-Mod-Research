# Development history

For a specific version or game region, see the [release list](../catalog/releases.json) and [test records](../catalog/evidence.json). Each result below belongs to the version that produced it.

## Guard Points and Life

The [original repository](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering) documents the research and downloads. The August 13 [v3.0.0 commit](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/tree/fcd3fec913516b0226f9b0bb966c78e909d6615a) records the earlier Fast Morph line. The August 17 [v4.0.0 main snapshot](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/tree/535b1746eabc5b95dbcb76490a8fb0268352c9b9) and its [artifact list](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/blob/535b1746eabc5b95dbcb76490a8fb0268352c9b9/ARTIFACTS.md) identify six historical downloads. Local build scripts and ARM source files let us rebuild those packages. See [the experiments](../weapons/charge-blade/research/history-and-failures.md) for discarded action-identity, release-phase and contact approaches.

[Life v6](../equipment/honing-life/research/validation.md) combined both GPs and healing. An early version tried to update a timer in memory reserved for executable code. It failed on a 3DS. The user later reported that the corrected v6 builds worked on hardware. The JPN v6.1 experiment addresses a separate case where the selector has nonzero low bits.

## Shared 3GX and native research

Early CRO experiments looked at movement, gathering, which attack changed HP and how the game draws its HUD. The [native damage project](../combat/damage-display/native-cro/README.md) reached the Common entry point under specific conditions. Later tests of visible damage numbers used a separate plugin, P7.

The [Shared Adapter](../shared/adapters/README.md) lets several 3GX features use a common hook without each replacing the same instruction. The R4 A05 appearance trial used 35 of the 165 original hook sites per game. Changes to MTG1 stayed in memory. That trial left 130 sites for later and did not test settings, Life, Guard Points or damage.

In November, the [GP effects study](../weapons/charge-blade/research/charge-combos-and-presentation.md) compared starting a charge from rest with starting one after another move. Version 0.0.14 revealed an interruption problem. Later builds changed when the guard opens and how it looks. We kept the original IPS and the integrated versions separate. The 0.0.46 performance experiment has its own record alongside 0.0.45.

## QoL, appearance and P7

The [QoL history](../qol/research/releases.md) separates the first regional ports and their gathering corrections from JPN Q14–Q19. Relevant regressions include repeated gathering while crouching, interrupted recovery, different control schemes for charging, overlapping HUD elements and exceptions for small monsters. [Cross-project changes](../qol/ownership.md) preserve which host shipped each revision.

In December, the original [P7 releases](../combat/damage-display/plugin-3gx/README.md) paired damage display with QoL 1.1.9. [Modernized](../integrations/modernized/README.md) included the Japanese Auto menu and the regional Western menus. Its 1.3 pack kept the game code from 1.2.1 and changed the packaging and documentation. Q20 and Q21 belong to the Valor integrations.

## Valor and terrain

The [Valor history](../weapons/charge-blade/valor/research/history.md) covers Japanese prototypes, regional R2 builds and earlier stand-alone versions. Two old build records pointed to folders that no longer held the files. We identified the corresponding files inside archived ZIPs by SHA-256.

The [terrain recipes](../terrain/flattened-terrain/recipes/release-chain.json) trace the change from 47 files per region to 45. The 1.2.7 pack uses the 0.12.8 Meadow export. [Feedback test.7](../integrations/valor-flattened-terrain/README.md) adds later changes and remains a separate test build.

## December 28 research update

The [expanded studies](../knowledge-base/research/README.md) trace how earlier CRO experiments, the Shared Adapter and R2 evolved. The [v1.2.8 release comparison](../knowledge-base/research/valor/regional.md) covers six later packages. The [Guild Quest study](../knowledge-base/research/qol/07-guild-quests.md) follows the move from extra pages to a flat 100/30 list. The earlier Q1–Q21 file still describes the switches and milestones of its own builds.

A previous queue used different numbers for the review packet and the function card. [Rechecking the two number systems](../knowledge-base/research/methods/identity-recheck.md) also exposed a stale digest in a stored result. Both the historical observation and the correction remain available.

## Research continuity

The [knowledge base](../knowledge-base/README.md) keeps earlier ideas alongside later evidence, including results that ruled them out. For example, the [Monster AI review](../knowledge-base/topics/monster-ai.md) traced one byte through a local variable and another value through a register and the stack. The traces are separate. What each value means to the monster's behavior is still unknown.
