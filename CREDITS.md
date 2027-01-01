# Credits

**JackUnderTheHood** maintains this independent modding project. For the [original Charge Blade release](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/tree/535b1746eabc5b95dbcb76490a8fb0268352c9b9), JackUnderTheHood ran the game in Azahar, used GDB to inspect it, reported problems and tested fixes. ChatGPT and Codex helped analyze the game, design tests, write scripts and ARM hooks, adapt patches for each region and document the results. The original English and Chinese guides keep their own credits.

## Ideas and research

Thanks to the people whose work helped us decide what to build and how to test it. The [original mod page](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/17) also lists the projects and demonstrations that inspired the design. You do not need to install those mods.

- **Charge Blade.** Hazerou's Gateshark research pointed out that the game can choose different actions depending on whether the player moves the Circle Pad. We checked those actions and the Guard Point hooks in each supported version.
- **Layered equipment.** Scrimas's [MHGU Save Editor](https://github.com/Scrimas/MHGU-Save-editor) helped explain how individual items store appearance and color. Rikiar73574's [MHGU Armor Fusion](https://github.com/Rikiar73574/mhgu-armor-fusion) showed how to select and preview armor. We studied the Item Box menu in [MH4U Layered Equipment v0.48](https://www.nexusmods.com/monsterhunter4ultimate3ds/mods/14) by JJPO / KataroXPR. Heavenfall also helped with early comparisons. We built our own controls, equipment catalog and save format. See [what the comparison covered](THIRD_PARTY_NOTICES.md).
- **Damage numbers.** Videos by 锁链胸甲 and I-Lawrence-I helped us study timing and placement. We also studied hit locations and colors in Lawrence-al's [MHGU Attack Damage Display](https://github.com/Lawrence-al/mhgu-attack-damage-display), drawing in Fexty12573's [Forge](https://github.com/Fexty12573/forge) and number movement in Fexty's [Multiplayer Damage Numbers](https://www.nexusmods.com/monsterhunterworld/mods/6437).
- **Sharpness and animation.** Thanks to PurplefinNeptuna for the MHGU sharpness gauge and vedangnaik for [MHRUI++](https://github.com/vedangnaik/MHRUIplusplus). Scrimas's [MHGU Definitive Edition](https://github.com/Scrimas/MHGU-Definitive-Edition), alphazolam's [Noesis plugin](https://github.com/alphazolam/fmt_RE_MESH-Noesis-Plugin) and NSACloud's [effect template](https://github.com/NSACloud/MHR-EFX-Template) helped us understand animation and effect formats.
- **MH4U research.** We used [mhvuze/mh4u-decomp](https://github.com/mhvuze/mh4u-decomp), [CompaLarios18/MH4UltimateDC](https://github.com/CompaLarios18/MH4UltimateDC) and [khorne-hub/4u-native](https://github.com/khorne-hub/4u-native) as references for game functions and data structures. We checked regional addresses against each game's own program. The [function comparison](knowledge-base/regional/cross-reference/README.md) uses MH4UltimateDC to cross-check the US starts, instruction modes, European shifts and build identities. [Research revisions](THIRD_PARTY_NOTICES.md) identify the snapshots we could verify.

Monster Hunter is a Capcom series. MHXX and MHGU inspired parts of the Valor and layered equipment designs. We tested MH4G and MH4U behavior separately.

## Libraries and tools

Our 3GX plugins use [CTRPluginFramework](https://gitlab.com/thepixellizeross/ctrpluginframework) by The Pixellizer Group and [libctru](https://github.com/devkitPro/libctru) by devkitPro and its contributors.

Thanks to PabloMK7 (mariohackandglitch) and the contributors to [libcwav](https://github.com/PabloMK7/libcwav) and [libncsnd](https://github.com/PabloMK7/libncsnd). We also thank the Azahar and Luma3DS teams and the 3DS homebrew community.

[Library versions and notices](THIRD_PARTY_NOTICES.md)
