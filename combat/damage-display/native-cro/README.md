# Native CRO damage-display research (MH4G JPN v1.2)

**Research paused on 2026-11-16.** The last recording, R380, shows the renderer setup function returning and the game reaching the start of `Common` with a non-null argument. Recording stopped before its first instructions ran. We still do not know whether it finished, accepted the drawing commands, kept the resources alive long enough, completed the GPU work or showed an animation.

This experiment used the built-in HUD of MH4G JPN v1.2 (`000400000011D700`). The R3/Q9 adapter loaded the module, checked it, published its state and managed the shared hooks. The HUD helpers used memory reserved by the adapter. Testing was disabled when the project paused. For playable damage numbers, see the separate [3GX plugin](../plugin-3gx/README.md).

## Author-source inventory

| Directory or file | Role |
| --- | --- |
| `src/ev532/selected/` | 64 EV532 source files listed in a later 3GX import. |
| `src/ev532/not-selected/` | The other five EV532 files, left out of that import. |
| `src/ev532/later-tail/` | Two other versions found at the original paths, with diffs against EV532. We found these later. We do not know when the code was written. |
| `src/hud_r3_helpers.ld` | Early ARM linker script. The shared version uses a different memory layout. |
| `src/hud_resident_adapter_gate_492.S` | Author-written resident R3 adapter gate named in the EV532 migration record. |
| `src/hud_damage_pipeline_534_NOT_INSTALLABLE/` | EV534 prototype for matching damage to HP changes, formatting numbers and preparing a scene on the CPU. |
| `src/hud_single_animation_535_NOT_INSTALLABLE/` | EV535 detached single-event animation experiment. |
| `src/hud_single_value_542.S` | EV542 one-value manual diagnostic input preparation, including complete ten-digit text. |

### How we recovered two source files

We checked all 69 EV532 files against the native migration list and the later 3GX import list. Sixty-seven still matched at their original paths. We recovered `hud_r3_tail_session.S` and `hud_r3_tail_startup.S` from the P7 source snapshot. We removed the 3GX import comment, restored the native descriptor constant `0x010fd000` and converted line endings to CRLF. Both SHA-256 checksums then matched EV532.

The [manifest](source-manifest.json) records hashes for the original bytes and for text with LF line endings. The `selected` folder tells you which files the later 3GX import chose. It cannot tell you the full list linked into the original native build. Use the recovered files to study the EV532 selector. The [other versions](src/ev532/later-tail/) show how the selector checks differ.

## What you can check offline

**A full R3 build is still out of reach.** The original project needed the ARM tools, Japanese v1.2 program, R3/Q9 adapter and framework, build and relocation scripts, resource checks, font files and text shaping routines. The original builders and test drivers were missing from the project we inspected.

EV534 and EV535 need the game's text and texture routines. EV535 also needs the generated `gui_curves.h`. The early `hud_r3_helpers.ld` address applied to a local build. The EV261 migration used the adapter's existing 128 KiB reservation. Before attempting a rebuild, check the macros, expected instructions, hook owners and linker layout against the corresponding original files.

The repository omits game programs, CRO binaries, firmware, disassembly, native text routines, generated curves and memory dumps. The checks below read the saved source and artificial test data. Run them from the repository root.

```sh
python -B combat/damage-display/shared/tools/verify_sources.py
python -B combat/damage-display/native-cro/tools/copied_arena.py --help
python -B -m unittest discover -s tests -p 'test_damage_offline.py'
```

If you already have a consistent, read-only copy of the 16,384-byte event buffer, set `$ArenaCopy` to its file path. Use the epoch and sequence from your own record. The example assumes epoch 2 and a last processed sequence of 10.

```powershell
python -B combat/damage-display/native-cro/tools/copied_arena.py $ArenaCopy --epoch 2 --previous-epoch 2 --previous-sequence 10
```

The parser reports damage contributions. A new epoch starts a fresh sequence, so the parser checks existing entries without reporting them as new hits. It rejects bad records, an inconsistent buffer position or a sequence that has moved backwards. It cannot obtain a live snapshot. See [why a contribution can differ from lost HP](../shared/README.md).

## Historical evidence boundaries

| Stage | Recorded result |
| --- | --- |
| EV262 | The framework published its state in Azahar. The user reported normal return and exit. This check excluded number resources and rendering. |
| EV532 | After the selector fix, the JPN Azahar test displayed a steady `123` and ended normally after 600 qualifying calls. It used a fixed number. Real hits and 3DS behavior require separate tests. |
| EV534/EV535 | Offline ARM and model tests covered events, text and animation. Reliable live HP readings and safe buffer reuse remained open. |
| EV541/EV542 | The team observed a damage contribution and an HP change separately. The diagnostic prepared the full decimal text for one input. Automatic display of final HP loss remained open. |
| R380 | Reached the entry to `Common` and paused. Submission, stable pixels and Luma3DS behavior remain unconfirmed. |

The original project records are `outputs/hud_shared_532_NOT_INSTALLABLE/migration.json`, `reports/hud_shared_handoff_runtime_closure_262_20260907.md`, `reports/hud_damage_pipeline_offline_534.md`, `reports/hud_single_value_package_542.md`, `reports/hud_r380_live_post_helper_1233_20261115.md`, and `current_state.md` at the time of the pause.
