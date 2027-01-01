# Where fixes from other projects live

The storage owners are [Q23, Q24 and Q25](storage/README.md). Q23 also holds the common character journal and the merchant view. Q24 protects physical equipment references. Q25 owns equipment set indices. [Layered Equipment](../equipment/layered-equipment/linked-sets/README.md) owns appearance, dyes, material decisions and the catalog selector.

A fix can start in one pack and belong to a different component. For example, the Valor team found eight files that needed a better way to identify the local hunter. **Five are in QoL, one in Life and two in damage display.** The code lives with the feature it changes. A historical pack still builds with the version it used at the time.

Use the [import map](../catalog/imports.json) to find the original project. The first table shows where to edit a feature now. The second shows which versions include it.

| Change | Where to edit it | Which builds use it |
| --- | --- | --- |
| Sharpening timing and feedback | [Q12](src/q12_whetstone.inc), [Q17](src/q17_sharpness_feedback.inc), [HUD](src/q17_sharpness_hud.inc), [QoL coordinator](src/qol.cpp) | QoL 1.1.13 groups sprite updates. Modernized previews the effect before applying the change. Valor restores sharpness on the last stroke and shows the blade effect later. |
| Moving item recovery, actor checks and particle cost | [Q15](src/q15_moving_items.inc) and [revisions](variants/) | Later Valor builds support all 14 weapon classes. Use the quest archive that matches the build. |
| Late map resolution, tracking and capture | [Map code](src/map_info.cpp) and [regional evidence](features/regional-fixes.md) | Valor 1.2.5 onward and the subsequent Western resource fix. The language-specific map archives belong to the install recipe. |
| Five actor/HUD corrections from RegionalFix test.2 | [Climate](src/climate.cpp), [input](src/gathering_input.cpp), [timing](src/gathering_timing.cpp), [map](src/map_info.cpp), [sharpening](src/qol.cpp) | We checked the Meadow code in all three regions. Drawing a prompt or map can still use the HUD pointer. |
| The other three actor corrections | [Life](../equipment/honing-life/src/life_honing.cpp), [hunter barrels](../combat/damage-display/plugin-3gx/src/hunter_barrels.inc), [Palico damage](../combat/damage-display/plugin-3gx/src/palico_damage.inc) | Life uses the local hunter for healing. Damage display checks the source of barrel and Palico hits. |
| Small-monster departure feedback | [Q19 release](src/q19_small_monster_retreat.inc), [test.3 transformer](tools/q19_feedback.py), [candidate](variants/feedback7-jpn/q19_small_monster_retreat.inc.diff) | Feedback test.7 uses the new rule in all three regions. Meadow keeps the earlier rule. |
| R3 Target Cycle and Send All to Item Box | [Q20/Q21](src/q20_q21.inc), [labels](settings/labels.json), [switches](settings/switches.json) | All three Valor profiles, bits 23 and 24. The first five-row reward test and the current seven-language captions are retained separately. |
| Guild Quest expansion | [Q22 shared and regional code](src/q22/), [journal format](../knowledge-base/research/extensions/guild-editor.md) | Version 1.2.8. Its 31 callbacks and fixed QoL row use no new switch bit. Appearance slots have separate owners. |
| Western START wording in the appearance project | [Regional revisions](settings/western-revisions.json) and [native menu](../equipment/layered-equipment/src/start.inc) | The English test.8 changes and the four EUR translations came from different revisions. The final gathering wording applies to both. [Item Box captions](../equipment/layered-equipment/tools/menu-revisions.json) remain with appearance. |
| Down + X and style handling | [Q18](src/q18_directional_control.inc), [Valor action compatibility](../weapons/charge-blade/valor/research/combat.md) | QoL recognizes the native input. Valor owns its command tables and action boundaries. |
| More charged entries and effect presentation | [GP logic](../weapons/charge-blade/shared/src/charge_blade_gp.cpp), [visual study](../weapons/charge-blade/research/charge-combos-and-presentation.md) | These changes apply to specific plugin builds. The original IPS is unchanged. |

## Which version does each pack use?

The [stage selectors](../catalog/stages.json) choose the implementation independently for each region.

| Pack | Saved bit numbers | Moving items and sharpening | Map, retreat and later controls |
| --- | --- | --- | --- |
| Standalone JPN 1.1.13 | 0–20 | Earlier Q15 effect and original Q17 timing | Original map and Q19, no Q20/Q21 |
| Standalone USA/EUR 1.1.8 | 0–14 | Q12, before Q14–Q17 | Original map, before Q18–Q21 |
| P7 with QoL 1.1.9 | 0–18, damage at 18 | Q14–Q16, earlier Q15 effect | Original map, before Q17–Q21 |
| Modernized 1.2.1 / 1.3 | 0–22, damage at 22 | Earlier Q15 effect and Q17 deferred preview | Original map and Q19, no Q20/Q21 |
| Valor Meadow 1.2.7 | 0–25 | Q15 recovery layers, Q12 final stroke and Q17 blade cue | Retry plus Western assets, original Q19, Q20/Q21 |
| Valor Feedback test.7 | 0–25 | Same selected recovery and sharpening code as Meadow | Same map and Q20/Q21, Q19 Feedback test.3 |
| Valor 1.2.8 | 0–25 plus style bits 30 and 31 | Same Q12, Q15 and Q17 sources as Feedback test.7 | Same Q19 and Q20/Q21. Adds Q22 and its own persistence and recovery path. |

A saved bit can represent a shared option, an old name for a current switch or a fixed status row. The bit count can exceed the menu count. See [settings](settings/README.md) for the actual menu order and stored record format. The tests check which functions and settings each of the 18 builds includes. Timing still needs a playtest.

## How to verify the split

Start with the [feature behavior](features/README.md), [feedback chronology](features/feedback.md) and [actor checks](research/owner-checks.json). The tests compare all eight files for each game. They apply the Q19 change twice to make sure the second pass changes nothing. They also check which builds include Q20/Q21 and compare the menu labels. The actor report lists separate hashes for the originals and the normalized copies.

```sh
python -B tools/stage.py --profile meadow --region eur --map
python -B tools/stage.py --profile feedback7 --region eur --map
python -B tools/impact.py --path qol/src/q20_q21.inc
python -B -m unittest discover -s tests -p "test_cross_project_ownership.py"
```

The `--path` command lists six regional builds and thirteen ZIP layouts. Only Meadow and Feedback test.7 use this file. A broad change to settings serialization needs a wider check with `tools/impact.py --component qol`. Re-run default, migration, unknown-bit and language checks before assigning a new bit.
