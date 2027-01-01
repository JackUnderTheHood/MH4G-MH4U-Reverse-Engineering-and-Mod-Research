# Damage numbers with CTRPF and 3GX

## Using the original P7 release

P7 runs in Azahar and includes QoL 1.1.9, Charge Blade Guard Points, GP effects and Life. Use one regional ZIP and keep its plugin and ARC files together. The ARC files contain the weapon and HUD resources.

| Region | Game and update | Title ID | Included resources |
| --- | --- | --- | --- |
| JPN | MH4G v1.2 | `000400000011D700` | One weapon ARC and one HUD ARC |
| USA | MH4U v1.1 | `0004000000126300` | One weapon ARC and five language versions of the HUD ARC |
| EUR | MH4U v1.1 | `0004000000126100` | One weapon ARC and five language versions of the HUD ARC |

Press **L + R + SELECT** to open the English plugin menu.

- **Damage Display** shows or hides numbers on the upper screen. It starts on for a new profile. A saved OFF choice stays off.
- **Damage Font** lets you set size from 6 to 18 and weight from 1 to 5. The defaults are size 10 and weight 3 (Normal). Font changes last until you close the game. The [on/off switch](../../../qol/settings/README.md) is saved separately for each title.
- **Colors** help identify the hit. Regular hits show in white, or gold at a hitzone value of 45 or more. Positive criticals have a red glow and negative criticals appear lavender. Shells and phial explosions are orange. Poison is pink-purple, blast is green and hits between monsters are light blue.

If the menu reports `Shared Adapter: unexpected base code`, check the game update and close the game. Back up any old ExeFS changes, IPS patches and cheats that affect the same code. Try the matching package by itself. See [compatibility](../../../docs/compatibility.md).

## Which results apply to which build?

| Build | Evidence and limits |
| --- | --- |
| Original P7 | The player saw damage numbers on all three games in Azahar. The USA and EUR retests followed the discovery of conflicting older ExeFS changes. The earlier Japanese stress test used a diagnostic build. Stand-alone P7 has no equivalent 3DS test. |
| MH4U R1 | An experiment to check the game at startup. The USA and EUR P7 releases kept the original behavior. |
| Modernized test.4 | A player on a Japanese New 3DS reported indicator `39-77` and normal damage numbers after the RGB565 correction. This report covers that test build. The Western versions and the `0x42` path still need their own checks. |
| Modernized 1.2.1 and 1.3 | The negative-affinity animation changed to violet. The code passed offline checks. Appearance and speed on hardware still need confirmation. |
| Valor Feedback test.1 | The code changed how it selects a hitzone when several shot flags are set. It keeps the game's column and threshold rules. The flat display fallback also passed model tests. The exact ammunition and part flags in the reported incident remain unknown. The fallback needs a console test. |
| Japanese HUD64/H1a | A separate native HUD experiment changed the texture order and drawing buffers. The language tests ran offline. They do not tell us whether H1a drew correctly in the game or how fast it ran. |

An earlier report that phials healed a target was withdrawn. We cannot use it as evidence of a bug or a fix.

## Build P7

Set `$work` and `$cfg` as in the [build guide](../../../docs/rebuilding.md). Supply the matching game program, private inputs, ARM compiler, CTRPF and SDK. From the repository root, run this example for Japan. Replace `jpn` with `usa` or `eur` and use a fresh output path for another region.

```powershell
python -B tools/stage.py --profile p7 --region jpn --config $cfg --out "$work\p7-jpn" --build
```

The [source files](src/) and [version differences](variants/) also feed later builds. P7, Modernized, Meadow, Feedback test.7 and [v1.2.8](../../../docs/reproduce-128.md) each select their own versions. A successful build checks file contents. Test the result in the game separately.

### Three required digit files

The [private input list](../../../catalog/local-inputs.json) identifies the texture atlas, mesh and glyph bounds by SHA-256. The atlas holds the digit images. The other two files describe their shapes and dimensions. We recovered the finished files from an earlier P7 build.

The December cleanup retired `prepare_native123.py`, `build_native123.py` and `build_tsukugo_digits.py`. The earlier font-to-atlas step remains unavailable. The [new generator](tools/glyph_inputs.py) takes one private 540,672-byte atlas and reconstructs the mesh and all 100 crop records. It verifies the three digests before accepting the result. Set `$Atlas` to that private file and `$work` to an external work directory.

```powershell
python -B combat/damage-display/plugin-3gx/tools/glyph_inputs.py --atlas $Atlas --out "$work\digits"
```

Use `--p7-zip` instead of `--atlas` only with the matching private P7 source archive. These files stay private. See [how the bounds were checked](../../../docs/reproduce-128.md#what-the-generators-do) and the [resource notices](../../../THIRD_PARTY_NOTICES.md).

## How the plugin handles hits

P7 queues up to 128 events and uses six native drawing slots in the order `2, 3, 4, 0, 1, 5`. It checks GX/P3D progress before reusing resources and stops after the fade. The 59 shared hook entries and eight damage sites describe different parts of the plugin. Each region has its own expected instructions.

The original build directly assembled `legacy/hud_numeric_native_bindings.S` along with the entry, upper-match, upper-pass and asset assembly files. The source lists recorded 196 inputs for JPN and 200 for each MH4U port. The original offline checks covered 122 source cases, 16 peer profiles, 25 rejection cases, six slots and four schedules. Per build, the replay counted 412 active frames, 432 submitted lists and no extra queries while idle. We also rebuilt all three regional ZIPs.

### Earlier copied-event experiment

The [copied-event reader](copied-event-reference/) and [animation prototype](../shared/reference/prototype.hpp) let an earlier 3GX experiment read a fixed copy of the CRO event buffer. The 16,384-byte buffer contains 32 records of 64 bytes each. The reader rejects invalid guards, inconsistent epochs and sequence numbers that go backwards. It keeps separate hits with the same value and counts records lost when newer entries overwrite them.

The original project never established a reliable way to take a consistent live snapshot. The [offline parser](../native-cro/README.md) works on a copy. P7 captures its own events and needs no CRO reader. Keep the two implementations off the same Japanese hook.

## Original records

The original project contains `reports/damage_display_p7_final_20261213.md`, `outputs/damage_display_p7_final/merge/MERGE.md`, `outputs/damage_display_p7_final/merge/regions.json`, `outputs/modernized_v1_2_1/COORDINATION.md`, `source/feedback127/README.md` and `current_state.md`. The source lists and private merge archive survived the 2026-12-14 cleanup. The former test environment and its diagnostic tools are no longer assumed to be available.
