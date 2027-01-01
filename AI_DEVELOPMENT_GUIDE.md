# Developing a mod with the MH4G / MH4U research catalog

For [hunter storage and linked looks](qol/storage/README.md) start with --stage Q23, Q24 or Q25, then query the relevant finding ID. Verify the regional instruction site against its own owner. The new component sites have no linked-release receipt here. Keep the original r2v128 profile and its hook inventory intact.

Start with the behavior you want to understand. A good first question is “When a guard succeeds, which function subtracts stamina?” A poor starting point is choosing a free address near the guard hook. The answer may be in a second consumer of the same value.

[Identify the build](#identify-the-build) · [Run a first investigation](#run-a-first-investigation) · [Read evidence](#read-evidence) · [Design a change](#design-a-change) · [Port it](#port-it-to-three-regions) · [Find a case](#find-a-case) · [Leave a reproducible record](#leave-a-reproducible-record)

Read [the project rules](AGENTS.md) and [clearance rules](docs/clearance.md) before working. This phase is offline. Keep private material, caches, tests and rebuilt products outside the checkout. Original mods, installed titles, release packages and saves are read-only. No emulator launch, debugger connection, external publication or new capture belongs to this pass.

## Identify the build

You can query the catalog without owning the private research archive. To reproduce a native observation, supply your own original decompressed update program for the exact build. Identify each file independently.

| Image | Program ID | Bytes | SHA-256 prefix |
| --- | --- | ---: | --- |
| MH4G JPN 1.2 | `000400000011D700` | 16,134,144 | `eb2b6b9c4bc1` |
| MH4U USA 1.1 | `0004000000126300` | 16,261,120 | `a6d5278c851b` |
| MH4U EUR 1.1 | `0004000000126100` | 16,261,120 | `4ffd2ebb8c7d` |

Check all 64 SHA-256 digits against [the image identities](knowledge-base/regional/cross-reference/sources.json) and [build targets](catalog/targets.json). File size cannot distinguish the Western images. The reference project labels the matching US image USA v1.3.0. The project here calls it USA 1.1. Record the label and the actual file digest whenever you compare reports.

Create a private copy of [the configuration template](config.example.json). Set `code.jpn`, `code.usa` and `code.eur` to absolute paths. For resources, keep base and update trees separate. An update replaces the corresponding base path. Record which layer and member were actually resolved. See [private inputs and exact reproduction](docs/reproduce-128.md) and [the environment](docs/development-environment.md) before compiling. A matching executable cannot supply every art, font, language or historical mod input.

## Run a first investigation

Run these commands at the project root with CPython 3.12. Use the standard library for public queries. The private replay tools have additional dependencies.

```sh
python -B knowledge-base/query.py --check
python -B knowledge-base/query.py --feature case.guard --details --limit 8
python -B knowledge-base/query.py --history "recoil displacement" --limit 6
python -B knowledge-base/query.py --id MVF001 --details
python -B knowledge-base/query.py --native --id J12-19624 --links reached --direction both
python -B knowledge-base/query.py --cross-reference --region usa --address 0x00B3AD74
python -B knowledge-base/query.py --structure --object PlayerBody --offset +0x354
```

1. The case lists the mechanic, historical problem, current implementation, tests and limits. The [case directory](knowledge-base/development/README.md) covers all 22 QoL stages as well as the other projects.
2. The history search finds a superseded interpretation. Keep the measured thresholds. Follow the correction to [the actual stamina path](knowledge-base/research/movement/stamina.md).
3. J12-19673 computes impact. J12-19490 chooses a reaction grade. J12-19624 selects a negative amount and delegates to J12-19765. The common writer J12-19526 can change body `+0x354`. Validate the body pointer at player `+0xE30` before looking for a float there.
4. Compare scores 14, 15, 39 and 40. Start at 900 with no modifiers. Expect 750, 700, 700 and 540. Keep coordinates, cap and starting score as controls. Also try a foreign owner or inhibited update. A drop in stamina alone cannot prove a reaction animation.

One-shot queries build a temporary in-memory index when needed. For repeated work, make a private cache. In PowerShell, set `$Work` to an existing writable folder on a data drive outside the checkout. Choose unused output names. Rebuild after changing a source table.

```powershell
python -B knowledge-base/query.py --build-db "$Work/research.sqlite"
python -B knowledge-base/query.py --db "$Work/research.sqlite" --trace --id J12-21199 --limit 12 --json
python -B knowledge-base/tools/compare_entries.py --db "$Work/research.sqlite" --combined "$Work/entries.tsv" --html "$Work/research.html"
```

The HTML file opens locally and embeds its data. The combined TSV is a function-start table. For joins across cases, structures and releases use SQLite. Keep stable IDs as strings and addresses in the specified region. Page through each list using `--limit` and `--skip`. The [query reference](knowledge-base/tools/README.md) explains individual results and the legacy switches.

## Read evidence

Three questions need separate answers.

| Question | First stop | Common mistake |
| --- | --- | --- |
| Do we know the function's job? | [Japanese inventory and reviewed roles](knowledge-base/functions/README.md) | A function can contain an important hook while most of its body is unexplained. `FUN_…` is a locator. A descriptive name here is an editorial label. |
| Do we know the corresponding start in another image? | [Regional cross-reference](knowledge-base/regional/cross-reference/README.md) | A means reviewed starts, B a strong static inference, C a candidate and U unresolved. Even A gives no blanket approval for an interior hook or object layout. |
| What supports the statement? | The linked study, `findings.tsv`, `sources.tsv` and [validation methods](knowledge-base/validation/README.md) | A claim is bounded by its build, input and method. A source ID or digest identifies evidence. It cannot establish a conclusion by itself. |

For a finding, read the claim and limit together. Look for earlier names in [corrections](knowledge-base/research/corrections.tsv), other consumers in [connections](knowledge-base/research/connections.tsv) and an existing test in [the case links](knowledge-base/development/links.tsv). An X record preserves a rejected interpretation. A U record is still open. A replay of stored input can reproduce an observation without adding another independent gameplay sample.

```sh
python -B knowledge-base/query.py --id FUN_00b53cec --details
python -B knowledge-base/query.py --series guard --grade X --limit 5
python -B knowledge-base/query.py --trace --address 0x00BD1BA8 --details
python -B knowledge-base/query.py --trace --address 0x00BD1C18 --details
python -B knowledge-base/query.py --trace --object MonsterState --offset +0x3E8 --limit 6
python -B knowledge-base/query.py --resource EFL --limit 6
python -B knowledge-base/query.py --hook OutfitClearHook --region usa
```

Compare the two addresses above. The first is an interior research site. The second is the released `LifeApplyReplay` callback site. An association with the containing function has a different meaning from an exact overwrite at the queried address. Inspect readers and writers separately. A layout record at a matching offset may describe neither. Use [the object guide](knowledge-base/objects/README.md) for lifetime, alternative views and unknown widths.

## Design a change

1. **Define the observable.** For a new feature, specify one normal input, one rejected input and a nearby behavior that must remain unchanged. For a fix, preserve the failing example. For an optimization, record the existing distribution and worst case.
2. **Trace the state.** Find a producer, a consumer and a later observable. Record actor identity, owner lifetime, field width, signedness, bit mask and any union selector. For instance, AF018 and AF071 describe different interpretations at an overlapping equipment location.
3. **Check the path.** Follow callers and callees in both directions. Compare decoded references with reached instructions. Conditional branches, jump tables, tail calls, indirect methods and embedded data require distinct checks. A linear interval can contain more than one callable body.
4. **Choose where the change belongs.** Keep the underlying mechanic with its feature. Shared Adapter owns common callback delivery and register preservation. Use the existing [shared code](shared/adapters/README.md), the [staging map](tools/stage.py), [release sites](knowledge-base/regional/release-hooks.tsv) and [per-callback paths](knowledge-base/regional/release-paths.tsv). Verify which source variant is actually selected.
5. **Write a falsifiable test.** Predict the field, branch or output that should change. Freeze the baseline, vary one factor and reserve holdout samples. Keep an old build around to demonstrate that the test catches the defect. Preserve unexpected results and failed controls.
6. **Rebuild and inspect.** Confirm the loaded image and the exact changed member. Test each region, both plugin layouts, failure during attachment and a repeated startup. Compare the behavior of unrelated features. Use [the verification record](docs/verification.md) for the broader suite.
7. **Separate later live work.** Only a separately authorized operator can test gameplay. Specify the title, save context, settings, input sequence, expected negative control, stop condition and restoration steps. The player identifies the action and visible outcome. Until such evidence exists, mark it untested.

## Port it to three regions

Begin with the exact native start and instruction mode. Compare control flow, constants, referenced globals, independent callees, data accesses and actual behavior. Check the local MH4UltimateDC metadata at the [recorded revision](knowledge-base/regional/cross-reference/sources.json) as a separate source. It provides selected US starts, symbol metadata and piecewise European intervals. Preserve a missing interval, split, merged or inlined function as a limitation. J12-19070 is a useful example of an unresolved European reference interval.

```sh
python -B knowledge-base/query.py --cross-reference --id J12-19070 --details
python -B knowledge-base/query.py --regional-starts --region usa --mode Thumb --unpaired --limit 4
python -B knowledge-base/query.py --regional-starts --region eur --family G00003 --limit 4
python -B knowledge-base/query.py --trace --stage Q22 --limit 8
python -B knowledge-base/query.py --resource VGQ1 --details
```

For an internal hook, recover the function first. Then verify the local block, expected original instruction, mode, saved registers and flags, branch target, stack layout and continuation. Check overlapping users with `tools/impact.py --hooks r2v128 --region usa` and repeat for JPN and EUR. A failed guard must leave the affected feature on its native path. Verify any documented dependent losses, including deferred and shared registrations. See [isolation tests](knowledge-base/research/launch/isolation.md). A clean startup result alone misses stale state on re-entry.

Recover data separately. The character-save base differs by four bytes, but the appraisal queue and quest-result layouts use other changes. Check regional assets at the member level. Preserve native fallback for a missing bank, wrong owner, stale edit or mismatched resource. When documenting a historical release, preserve its observed behavior even if the port has a known defect.

## Find a case

Use the case ID with `--feature`. The [complete directory](knowledge-base/development/README.md) includes the remaining QoL and tooling cases. A case groups related evidence. It does not confer a single confidence grade on every link. The implementation link below is a starting point. Follow the release staging map before editing a variant.

```sh
python -B knowledge-base/query.py --feature case.gp-ring --details
python -B knowledge-base/query.py --feature case.shot-45 --json
python -B knowledge-base/query.py --feature case.guild --limit 6
python -B knowledge-base/query.py --resource pl_w14.arc
python -B knowledge-base/query.py --enemy-family 001 --limit 5
```

### Weapons and effects

**`case.gp-ring` · Guard Point ring.** Start at [the request](knowledge-base/research/owners/requests.md) J12-21511, follow the attachment at J12-02670 and generator selection at J12-19138. Compare `gaxe_fx`, EFL rows, parent transform and eye-specific render state against [the shared implementation](weapons/charge-blade/shared/src/gp_circular_effect.cpp). Use [the mount tests](knowledge-base/tools/mount_probes.py) before changing UVs or [the presentation pass](knowledge-base/research/ring/presentation.md). A valid submission still leaves the brightness difference open. For the associated sound, [check request 257](knowledge-base/research/sound/opening.md). A full native queue can reject the command after the plugin records its call.

**`case.valor` · Valor Charge Blade.** Follow J12-16549 and [the layer clocks](knowledge-base/research/motion/layers.md) into [the motion routes](weapons/charge-blade/valor/src/valor_motion_routes.inc). In the normal advance, player `+0x28C` holds the updated cursor and `+0x290` its previous sample. Preserve that order when matching `pl_w14.arc` LMT motion to MEF events. [Motion probes](knowledge-base/tools/motion_probes.py) check advance, skipped layers and timing. Verify the combined style separately.

**`case.guard` · Guard and GP.** Compare [guard contact](knowledge-base/research/guard/guard-contact.md), [the shared window](shared/adapters/src/shared_gp_window.cpp) and [the action setter](shared/adapters/src/shared_action_setter.cpp). Distinguish the state and motion gate, actual contact, reaction grade and the pending burst bit at work `+0x489`. The [input controls](knowledge-base/tools/control_probes.py) and [stamina experiment](knowledge-base/research/movement/stamina.md) test different consumers of this sequence.

**`case.arts` · Absolute Evasion and Absolute Readiness.** The [command study](knowledge-base/research/valor/arts.md) starts from the MHXX equipped slot. Keep its source addresses out of the MH4G entry table. Compare motion travel, assigned action and end-of-action equipment effects with [the Arts code](weapons/charge-blade/valor/src/valor_hunter_arts.inc). Check both the common and quest layouts. [The session test](knowledge-base/tools/session_policy.py) covers saved assignments. It cannot establish invulnerability frames or the feel of an input window.

**`case.effects` · MHXX effect transfer.** Begin with [motion effect rows](knowledge-base/research/effects/motion-rows.md) and J12-05458. Use J12-02473 to follow [member dependencies](knowledge-base/research/dependencies/members.md). Check EFL, MEF, EAN, material, model, texture and bank references separately. Compare [the phial presentation code](weapons/charge-blade/valor/src/valor_phial_visuals.inc) and [generator tests](knowledge-base/tools/generator_probes.py). A working row for one effect cannot certify another effect's cleanup rules.

### Damage and rendering

**`case.damage` · Damage numbers.** Follow geometry and contact from J12-21231 through J12-21208 to J12-21199. Compare [the accumulator](knowledge-base/research/damage/damage-arithmetic.md) with IF106 and IF107 at [the monster HP path](knowledge-base/research/monsters/combat-hp.md). Start at [the shared event model](combat/damage-display/README.md), then choose [native CRO](combat/damage-display/native-cro/README.md) or [plugin 3GX](combat/damage-display/plugin-3gx/README.md). Trace the digit atlas into [packet replay](knowledge-base/tools/packet_policy.py). Keep contribution, clamped HP loss, queue entry, CPU render packet and visible text separate.

**`case.shot-45` · Yellow ranged hits.** Use [the active hitzone lookup](knowledge-base/research/impacts/body-setup.md) J12-16062 and [the plugin observer](combat/damage-display/plugin-3gx/src/native123/stock_contact.inc). Compare shot values 44 and 45 while holding cutting and impact columns fixed, then try a missing row. Inspect [the ownership exception](knowledge-base/research/projectiles/fallback.md) before interpreting siege results. [The policy test](knowledge-base/tools/damage_policy.py) separates the forced fallback from the ordinary owner check.

**`case.sharpness` · Rise-style sharpness display.** Check the native sharpness state, J12-19884 and J12-19330 against [the Q17 study](knowledge-base/research/qol/04-sharpness.md). Compare the [HUD code](qol/src/q17_sharpness_hud.inc) and [feedback code](qol/src/q17_sharpness_feedback.inc). The atlas and layout are separate inputs. Use [the atlas test](tests/test_qol_q17_atlas.py) and exercise cancellations on either side of the final whetstone stroke. A preview cannot establish when stock consumption committed.

### Equipment, quests and input

**`case.layered` · Layered equipment.** Read [the identity rules](knowledge-base/research/appearance/identity.md) before [bindings](equipment/layered-equipment/src/bindings.inc). Separate object identity from box position, armor pigment from weapon honing and preview state from saved appearance. Examine `core_common.arc` and the active character journal. [The synthetic demo](equipment/layered-equipment/tools/synthetic_demo.py) and [character tests](knowledge-base/tools/character_journal.py) exercise reassignment and stale data.

**`case.equipment-audio` · Weapon and armor audio.** Compare J12-19318 and J12-19322 with [bank and voice rules](knowledge-base/research/appearance/models.md) and [the local projection](equipment/layered-equipment/src/visual.inc). Follow AF116 and AF120 for the sex mapping and hammer alias exception. [The resource scanner](equipment/layered-equipment/tools/romfs.py) helps compare archive membership. Follow [the request index](knowledge-base/research/sound/requests.md) into [group selection](knowledge-base/research/sound/banks.md) and [voice ownership](knowledge-base/research/sound/voice.md). A selected bank, a voice request and audible output each require different evidence.

**`case.outfits` · Forty custom sets.** J12-18317 clears, J12-18318 writes and J12-18319 swaps. Compare [native preset callers](knowledge-base/research/native/presets.md) with `OutfitClearHook`, `OutfitWriteHook` and `OutfitMoveHook`. Use [wardrobe storage](equipment/layered-equipment/src/wardrobe.hpp), [MTG bank rules](knowledge-base/research/extensions/appearance-banks.md) and [journal tests](tests/test_character_journals.py). Preserve the character, record witness and weapon kind. Reordering must move the paired appearance too.

**`case.guild` · Q22 Guild Quest expansion.** Follow the list state in J12-11780 and registration in J12-21870. The [editor guide](knowledge-base/research/extensions/guild-editor.md) describes the `0x130`-byte record, VGQ1 journal and mirrored windows. Compare [activation](qol/src/q22/common/activate.inc) with [the synthetic reader and writer](knowledge-base/tools/guild_quests.py). Check 50/10 native and 100/30 extended capacities, deletion, compaction, interrupted updates, character isolation and the counter's projected page.

**`case.pinyin` · Full Pinyin.** Start at J12-05714 and [keyboard result handling](knowledge-base/research/keyboard/results.md). Trace the candidate model into J12-06436. Compare [the builder](equipment/layered-equipment/tools/full_pinyin.py), the chosen font and [phonetic tests](knowledge-base/tools/phonetic_policy.py). Check a canceled edit, the same editor reopened and a repeated syllable. `HanPanelHook6` has a Japanese-only release site. Keyboard and editing hooks have their own regional evidence.

**`case.moving-items` · Moving while drinking.** The [Q15 implementation](qol/src/q15_moving_items.inc) retains native item settlement. Trace J12-19706, J12-19522, J12-19668 and [the floor cache](knowledge-base/research/movement/floor.md). Separate motion binding, first dose, pending amount, the actual HP store and the green-bar acknowledgement. [Linked policy tests](knowledge-base/tools/movement_policy.py) include a stale effect, a lost slot with valid scheduler membership and a duplicated gulp request.

### Environment, monsters and platform

**`case.flatten` · Flattened Terrain.** Start at J12-14064 and [the active quest](knowledge-base/research/quests/state.md). Trace the VFT1 edit to [the released terrain policy](terrain/flattened-terrain/src/terrain.inc). The native current quest field is `+0xAD4C` in Japan and `+0xAD50` in Western builds. The released check reads `+0xAD4C` in all three. [The differential](knowledge-base/research/quests/terrain-policy.md) and [ARM test](knowledge-base/tools/terrain_policy.py) preserve the failure as a regression example. Verify member fallback and code lookup separately.

**`case.aggro` · Large-monster targeting.** Begin with distance at J12-15859 and candidate timers at J12-16142 and J12-16363. Follow [choice and limits](knowledge-base/research/scores/choice.md) and [earlier trials](knowledge-base/research/monsters/aggro-experiments.md). Correlate eMC commands with the active EMD and ETD owner. [The scoring probes](knowledge-base/tools/scoring_probes.py) can compare candidate ordering. A timer, input coefficient or observed choice is insufficient to assign an unconditional probability.

**`case.retreat` · Small-monster retreat.** Compare J12-15845 with [the Q19 routes](knowledge-base/research/exits/retreat.md) and [the implementation](qol/src/q19_small_monster_retreat.inc). Look up the requested command and motion before testing a direct route. Exercise blocked terrain, an interruption, a mismatched actor and a kill. [Retreat policy tests](knowledge-base/tools/retreat_policy.py) check state and timing decisions. Preserve unknown animation and live co-presence limits.

**`case.regional-resources` · Regional resources.** Start at J12-20712 and [the archive header](knowledge-base/research/file-types/world.md). Compare the effective update member, selected reader, locale and release path before authoring a replacement. Follow [the resource builder](tools/resources128.py) and [input tests](tests/test_resource_inputs.py). An equal filename or archive suffix alone does not establish identical data or locale behavior.

**`case.luma` · Luma memory and compatibility.** Inspect [the dispatcher](integrations/valor-flattened-terrain/dispatcher.cpp), [linker](integrations/valor-flattened-terrain/link.py) and [startup study](knowledge-base/research/launch/admission.md). Luma uses a region-specific 5 MiB layout. Compare the allocated segments, remaining budget, selected constructors and refused hooks. Use [startup checks](knowledge-base/tools/startup_check.py) and [the release verifier](tools/release128.py). A matching link and synthetic startup leave real device memory pressure unmeasured.

## Leave a reproducible record

A future reader should be able to repeat the experiment without this conversation. Record these items together.

- The question, expected change, opposite prediction and unchanged controls.
- Program IDs, exact hashes, platform, selected source variant, compiler or interpreter and dependency versions.
- Entry, interior site, instruction mode, caller, callee, object base and lifetime, fields, read/write direction and affected resource members.
- Minimal input, exact commands, baseline and candidate identities, sample counts, failures, tolerances, worst case and what remains unverified.
- A short English study, findings with evidence IDs, source digests, case links and any superseded interpretation. Keep the private record needed to reproduce a digest outside the public tree.

Finish with [the migration report](docs/phase3-migration.md), [remaining questions](docs/phase3-gaps.md) and [scope audit](docs/phase3-exclusions.md). A reproducible historical artifact can still contain a defect. Approval to inspect or verify it gives no permission to distribute it.
