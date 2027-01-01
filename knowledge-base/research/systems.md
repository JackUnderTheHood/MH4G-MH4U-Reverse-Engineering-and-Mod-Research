# Browse by game system

The same study can answer several questions. These links are starting points. Use the subject number with [the query tool](../tools/README.md) for the full list. "Findings" counts graded research records in the [115 series](README.md). Pages and findings can appear in multiple rows.

```sh
python -B knowledge-base/query.py --system 07 --type study --limit 100
python -B knowledge-base/query.py --system 07 --grade X --details
python -B knowledge-base/query.py --system 16 --component 03 --type study
```

| ID | Subject | Findings | Question | Read first |
| --- | --- | ---: | --- | --- |
| 01 | Game Architecture | 1392 | Which image and module own an address? | [Identify the game build](adapter/identity.md) · [Native module loading](adapter/native-framework.md) |
| 02 | Native Functions | 7005 | Does a label name a complete entry, a hook or an internal branch? | [Function census](methods/inventory.md) · [Short functions](methods/short-leaf.md) · [Structural index](../functions/README.md) |
| 03 | Memory Structures | 7651 | What is the base of a field, and when does it expire? | [Layout guide](../objects/README.md) · [Actor identity](monsters/objects-lifecycle.md) · [Field owners](field_checks/README.md) |
| 04 | Player Systems | 1398 | What happens between an input, an item debit and the HP change? | [Movement and item use](qol/03-item-flow.md) · [Health recovery](life/native.md) |
| 05 | Weapon Systems | 1725 | Which attack, motion and weapon gates apply? | [Dispatch](valor/dispatch.md) · [Charged strikes](guard/charged-double-slash.md) · [Other weapon families](life/weapons.md) |
| 06 | Combat and Damage | 1818 | Which contributions belong to the hit? | [Damage and HP](damage/damage-arithmetic.md) · [Sources](damage/source-recognition.md) · [Phials](life/phials.md) |
| 07 | Guard and Evasion | 738 | Which windows admit guard, evasion and a counter? | [Fast Morph](guard/fast-morph.md) · [Recoil](guard/guard-contact.md) · [Valor Sheathe](valor/defense.md) |
| 08 | Motion and Animation | 975 | Does the motion cursor represent an evaluated pose or the next update? | [AED recovery](guard/aed-recovery.md) · [Animation banks](resources/animation.md) · [Motion conversion](valor/presentation.md) |
| 09 | Collision and Hit Detection | 1606 | Which check created this attack event? | [Contact](guard/guard-contact.md) · [Burst hitboxes](guard/phial-burst.md) · [Hit shapes](resources/native-tables.md) |
| 10 | Monster AI | 1697 | How does a candidate action become accepted? | [Target selection](monsters/target-selection.md) · [Scripts](monsters/scripts-actions.md) · [Monster interactions](monsters/aggro-experiments.md) |
| 11 | Equipment and Appearance | 1014 | How does an appearance survive moving, upgrading or changing an item? | [Equipment records](appearance/equipment.md) · [Growth](appearance/identity.md) · [Appearance readers](appearance/models.md) |
| 12 | Items and Inventory | 1306 | What owns the reward and when is inventory written? | [Gathering](qol/02-gathering.md) · [Sharpening](qol/04-sharpness.md) · [Rewards](qol/05-quest-ui-target-rewards.md) |
| 13 | Quest Systems | 773 | How do display limits, saved capacity and active quest state differ? | [Quest lists](qol/05-quest-ui-target-rewards.md) · [Guild Quests](qol/07-guild-quests.md) · [Quest latch](maps/runtime.md) |
| 14 | Terrain and Collision | 692 | Which edits must stay consistent when a room changes? | [Ground and walls](maps/geometry.md) · [Travel and placement](maps/placements.md) · [Lighting](maps/lighting.md) |
| 15 | Rendering and Graphics | 2603 | Did a CPU producer, a consumer or a visible frame supply the evidence? | [Native draw lists](renderer/producer-consumer.md) · [Projection](display/projection.md) · [GPU command cost](performance/gx-cost.md) · [Sort keys](field_checks/sort.md) |
| 16 | Effect Systems | 2287 | Which layer, age and orientation were observed? | [EFL and EAN](ring/resources.md) · [Attachment](ring/orientation.md) · [Opacity and age](ring/lifecycle.md) · [Image comparisons](ring/video.md) |
| 17 | Audio Systems | 518 | Which request, bank and service handle play the sound? | [Guard Point sounds](ring/audio.md) · [Service lifetime](adapter/audio-performance.md) · [Equipment sound banks](appearance/models.md) |
| 18 | HUD and User Interface | 3219 | Which stage owns a glyph, a viewport or a number? | [Screen ownership](display/native.md) · [Text](renderer/glyph-shader.md) · [3GX numbers](damage/plugin-rendering.md) · [Selection and counts](field_checks/selection.md) |
| 19 | Input and Controls | 1046 | Is the command a button edge, direction or text request? | [Directional cancel](qol/06-actions-monster-departure.md) · [Screen controls](display/controls.md) · [Text input](appearance/text.md) |
| 20 | Save Data and Persistence | 572 | Which data lives in a native record or in a plugin file? | [Outfit banks](appearance/outfits.md) · [Guild Quest journal](qol/07-guild-quests.md) · [Settings](qol/01-foundation-map-climate.md) |
| 21 | Regional Differences | 5045 | Which exact build supports the port? | [Three-region entries](../regional/README.md) · [GP releases](guard/regional-and-abi.md) · [Localized UI](resources/localization.md) |
| 22 | Plugin and Runtime Architecture | 2055 | Who owns each hook and how can a failed feature be isolated? | [Hooks and routing](adapter/hooks.md) · [3GX loader](adapter/loader.md) · [Native CRO](damage/native-cro.md) |
| 23 | File Formats and Resources | 2255 | How should I read a record and validate its bounds? | [ARC](resources/archives.md) · [Map structures](maps/formats.md) · [Layout tables](resources/layouts.md) · [Register](../data-tables/README.md) |
| 24 | Research Tools and Validation | 2030 | Which result can be reproduced locally from text alone? | [Tools](../tools/README.md) · [Verification](../validation/README.md) · [Packet identity](methods/identity-recheck.md) |
| 25 | Open Questions and Disproved Hypotheses | 715 | What evidence could distinguish the remaining explanations? | [Corrections](corrections.tsv) · [Open questions](../../docs/research-gaps.md) · [Unresolved scheduling](recovery/native-scheduling-frontier.md) |

The [original topics](../indexes/topics.tsv) have stable names such as `monster-ai`. Use `--kind fields --topic monster-ai` for the original table or `--system 10` to include later studies.
