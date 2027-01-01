# Charge Blade Guard Point research

A Guard Point can open even if no attack hits the shield. A blocked hit can also happen without a visible ring. The research below separates those events and explains why the original IPS and later 3GX versions behave differently.

| Page | Subject |
|---|---|
| [Native mechanisms](native-mechanics.md) | Action and motion, opening, guard acceptance, recoil, contact and native phial damage |
| [Experiments and history](history-and-failures.md) | v3 to v4, failed identity and release-phase experiments, RC1–RC6 and AED comparison |
| [Regional releases](regional-releases.md) | Exact version boundaries, mappings, formal hashes, release evidence and reproducible checks |
| [Charge combos and presentation](charge-combos-and-presentation.md) | The later missing combo routes, shared adapter, native GP opening events, ring and sound |

## Reading evidence

The reports cover August to December 2026. Look for the region and build next to each result.

| Kind of evidence | What it tells you |
| --- | --- |
| Runtime trace | Azahar recorded a value, call or change of state during a specific test. |
| Gameplay observation | A player saw a blocked hit, recoil, a visual effect or a follow-up attack, or heard a sound. A logged request alone cannot confirm what the player saw or heard. |
| Offline check | Disassembly, a comparison of source files or a replay can explain how a move works. These checks do not show how it looks in play. |
| Open question | A route is missing, the sample allows more than one explanation or the test is incomplete. |

The original public repository is [MH4G-MH4U-Charge-Blade-Reverse-Engineering](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering). The accepted v4.0.0 and v3.0.0 snapshots remain available at [535b1746](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/tree/535b1746eabc5b95dbcb76490a8fb0268352c9b9) and [fcd3fec9](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/tree/fcd3fec913516b0226f9b0bb966c78e909d6615a). Use the original [v4 archive guide](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/blob/535b1746eabc5b95dbcb76490a8fb0268352c9b9/archive/README.md) for the preserved pre-publication record. Its candidate hypotheses and temporary experiments reflect their original stage.

The pages identify later reports by project, path and date. This repository includes the code, regional changes and checks for the earlier releases. Large program images, game archives and raw recordings remain private.

For a cross-weapon or engine reference, see the [Charge Blade knowledge-base topic](../../../knowledge-base/topics/charge-blade.md). For component operation, see [Fast Morph GP](../fast-morph-gp/README.md), [Double Charge Slash GP](../charged-double-slash-gp/README.md) and [shared GP sources](../shared/README.md).
