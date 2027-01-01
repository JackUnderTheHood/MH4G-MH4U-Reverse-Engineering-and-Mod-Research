# Find a development case

## Hunter storage and appearance cases

[Item box](../research/qol/08-item-storage.md) · [Hunter equipment](../research/qol/09-gear-storage.md) · [Equipment sets](../research/qol/10-equipment-sets.md) · [Linked looks](../research/appearance/linked-sets.md)

Use case.item-storage, case.gear-storage, case.equipment-sets or case.linked-looks. The new sites appear as research records. The released-hook view remains pinned to the archived builds.

Start with a question in [cases.tsv](cases.tsv). Follow its ID in [links.tsv](links.tsv) to see the source, evidence, affected callbacks, dependencies and tests. Each title below opens a first reading. The [developer guide](../../AI_DEVELOPMENT_GUIDE.md) walks through the method from a new checkout.

The Q22 case links 32 Japanese entries. Nineteen contain the 31 guild hooks. Three more cover the cache and registration, six provide UI context and four describe quest or user-data type paths. An associated operation need not contain a hook. Compare the [menu paths](../research/native/guild-lists.md) with the [panel comparison](../research/panels/README.md) before assigning a call to the quest controller.

A case describes one historical problem. **Resolved** means that the cited checks answer that question within the recorded limits. **Partial** means that a particular step is settled and another step still needs evidence. **Open** means the cause or a safe remedy is still missing. A working build or a reproduced defect can sit in an open case. Read the `limits` column before changing behavior.

| First reading | ID for `--feature` | QoL | Outcome | What to follow |
| --- | --- | --- | --- | --- |
| [Guard Point circular effect](../../knowledge-base/research/owners/requests.md) | `case.gp-ring` | — | open | Follow a shield window into an effect request, attachment, material and display pass. |
| [Valor Charge Blade and Hybrid actions](../../knowledge-base/research/motion/layers.md) | `case.valor` | — | resolved | Resolve the active actor, input, action and layer before dispatching a borrowed motion. |
| [Charge Blade guard acceptance](../../knowledge-base/research/guard/guard-contact.md) | `case.guard` | — | resolved | Separate action admission, temporary guard eligibility, actual guard contact and the result. |
| [Absolute Evasion and Absolute Readiness](../../knowledge-base/research/valor/arts.md) | `case.arts` | — | resolved | Follow an Art choice from an input slot to command handling, motion and the effect on equipment. |
| [Port an MHXX effect to the target engine](../../knowledge-base/research/effects/motion-rows.md) | `case.effects` | — | partial | Follow one motion event into its list, dependent resources, filtered generators and attachment lifetime. |
| [Damage numbers in the native and 3GX paths](../../knowledge-base/research/damage/damage-arithmetic.md) | `case.damage` | — | partial | Separate contact, contribution, HP settlement, the display event, draw submission and the visible number. |
| [Shot hitzone 45 and yellow numbers](../../knowledge-base/research/projectiles/fallback.md) | `case.shot-45` | — | open | Classify the damage source and choose the active hitzone column before selecting a display style. |
| [Layered weapons and armor](../../equipment/layered-equipment/README.md) | `case.layered` | — | resolved | Keep item identity and combat properties independent of the model, pigment and preview projected onto an equipment slot. |
| [Layered weapon sounds and armor voices](../../knowledge-base/research/actor_audio/events.md) | `case.equipment-audio` | — | partial | Follow the projected equipment identity into the local sound bank and the character voice context. |
| [Forty custom layered outfits](../../knowledge-base/research/apparel/assignment.md) | `case.outfits` | — | partial | Separate native equipment presets, a temporary fitting-room draft and the external layered outfit journal. |
| [Expanded Guild Quests](../../knowledge-base/research/extensions/guild-editor.md) | `case.guild` | Q22 | resolved | Join the active character to the extended rows, the visible list and the smaller counter cache. |
| [Full Pinyin input and search](../../equipment/layered-equipment/tools/README.md) | `case.pinyin` | — | resolved | Follow a text edit through the native poll and controller, then check the Japanese spelling and candidate indices. |
| [Move while drinking a potion](../../knowledge-base/research/movement/travel.md) | `case.moving-items` | Q15 | partial | Follow the item action, native settlement, pending healing and the separately drawn recovery span. |
| [Rise-style sharpness bar](../../knowledge-base/research/qol/04-sharpness.md) | `case.sharpness` | Q17 | resolved | Separate the weapon gauge, sharpening commit and the bars shown by the battle HUD. |
| [Flattened Terrain](../../knowledge-base/research/quests/terrain-policy.md) | `case.flatten` | — | open | Join the selected quest, regional resource member and stage or enemy edit before changing a position. |
| [Large monster target selection](../../knowledge-base/research/scores/choice.md) | `case.aggro` | — | partial | Trace roster membership, area tests, candidate timers and selection before interpreting the next action. |
| [Small monster retreat](../../knowledge-base/research/aftermath/dispatch.md) | `case.retreat` | Q19 | resolved | Distinguish native transition, local retirement, interruption and the next spawn generation. |
| [Regional resource mapping](../../docs/reproduce-128.md) | `case.regional-resources` | — | resolved | Compare the effective base and update member, type registration, reader and release path in the same title. |
| [Luma 5 MiB and Azahar compatibility](../../docs/reproduce-128.md) | `case.luma` | — | partial | Compare the actual image charge, selected profile, early hooks, software fallback and later settings. |
| [Weapon Honing Life](../../equipment/honing-life/README.md) | `case.honing` | Q8 | partial | Track the active equipment record, native contribution and recovery before attributing a Life event. |
| [Terrain Editor](../../terrain/editor/README.md) | `case.terrain-editor` | — | partial | Inspect room geometry, collision, stage and actor placements independently before transferring an edit. |
| [Item combination and the 100 percent switch](../../knowledge-base/research/recipes/lookup.md) | `case.combination` | Q10 | open | Resolve a pair and follow the effective rate to both the display and the actual attempt. |
| [Map, tracking and capture](../../knowledge-base/research/battle_hud/frame.md) | `case.map` | Q3 | resolved | Match the gameplay actor, HUD owner and map cache before painting a tracked icon. |
| [Cold and heat protection](../../qol/features/README.md) | `case.climate` | Q4, Q5 | partial | Separate environmental ticks from ordinary HP, stamina, action and drink timers. |
| [Shared Adapter and re-entry](../../shared/adapters/README.md) | `case.adapter` | Q6, Q7 | resolved | Find the single owner of a site before adding another listener or changing a shared service. |
| [Repeated gathering without tools](../../knowledge-base/research/buttons/policy.md) | `case.gathering` | Q9 | resolved | Separate a repeated input request from the award, item capacity check and node lifetime. |
| [Wystone Drive only](../../knowledge-base/research/actor_audio/events.md) | `case.wystone` | Q11 | resolved | Follow the active slot through activation, the timer read, expiry and the displayed value. |
| [Whetstone and roll cancellation](../../knowledge-base/research/inventory/bags.md) | `case.whetstone` | Q1, Q2, Q12, Q13 | resolved | Distinguish the quest-only spare, the normal stone, an accepted sharpening stroke and a later roll. |
| [Hub Advanced quest rotation](../../knowledge-base/research/controls/callbacks.md) | `case.advanced` | Q14 | resolved | Decide whether a quest that already meets its progression conditions passes the rotation check. |
| [Quest intro and START skip](../../knowledge-base/research/aftermath/dispatch.md) | `case.intro` | Q16 | resolved | Resolve the chosen intro independently of the native skip request and the final transition. |
| [SAED to AED with Down + X](../../knowledge-base/research/controls/directions.md) | `case.cancel` | Q18 | resolved | Switch direction calculation for six local cancel commands inside the native timing window. |
| [R3 Target Cycle](../../knowledge-base/research/rewards/target.md) | `case.targets` | Q20 | partial | Pass the two native target request bytes to the camera after local, area and availability checks. |
| [Send All to Item Box](../../knowledge-base/research/rewards/box.md) | `case.rewards` | Q21 | partial | Move cells from the current ordinary grid through native storage and appraisal helpers. |
| [Edit a hunter without triggering transfer](../../knowledge-base/research/appearance/menus.md) | `case.hunter-edit` | — | partial | Preserve genuine transfer behavior and the identity of the selected character during a bounded re-edit. |
| [Equipment box, hall and save-slot previews](../../knowledge-base/research/apparel/dyes.md) | `case.preview` | — | partial | Project the correct local appearance into a temporary menu, hall or title display without changing the equipped object. |
| [Upper and lower surfaces, stereo and sharpness](../../knowledge-base/research/screens/buffers.md) | `case.displays` | — | open | Compare the requested edit, applied mode, pending transfers and CPU-published addresses before reasoning about a frame. |

## From a feature to its dependencies

Run these from the project root. Add `--db` with a [current database](../tools/README.md) to reuse an index. Use `--details` for context and `--json` when handing results to another tool.

```sh
python -B knowledge-base/query.py --feature case.equipment-audio --limit 5
python -B knowledge-base/query.py --trace --stage Q22 --limit 5
python -B knowledge-base/query.py --hook OutfitClearHook --region usa
python -B knowledge-base/query.py --history "armor schedule"
```

The SQLite projection keeps original links separate from derived links. For example, list the evidence for one case, then inspect exact hook sites in one build. A function can appear because it supplies a field or supports a related study. Only the hook table identifies the released callback.

```sql
SELECT relation, target FROM case_link
WHERE case_id = 'case.guild' ORDER BY relation, target;

SELECT DISTINCT native_id, record, basis, via, role, position
FROM case_native WHERE case_id = 'case.guild'
ORDER BY native_id, record, basis, via, role, position;

SELECT case_id, owner, region, printf('0x%08X', pc) AS site,
       authority, jpn_owner, jpn_position
FROM case_hook WHERE owner = 'OutfitClearHook' ORDER BY case_id, region;
```

## From an observation back to the case

```sql
SELECT DISTINCT case_id, native_id, record, basis FROM case_native
WHERE native_id = 'J12-19624' ORDER BY case_id, record, basis;

SELECT DISTINCT f.case_id, f.id, u.relation, u.record, u.native_id
FROM case_field AS f JOIN field_use AS u ON u.id = f.id
WHERE f.id = 'DF032' ORDER BY 1, 2, 3, 4, 5;

SELECT DISTINCT case_id, target, region, method, native_id, mapping_grade
FROM case_resource WHERE suffix = 'efl' COLLATE NOCASE
ORDER BY case_id, target, region, method, native_id;

SELECT earlier, assumption, decision, revision, grade, path
FROM issue_revision WHERE earlier = 'prior.MVF001';
```

- `case_tag` carries systems and components. Each Q number has one primary route. Several cases can use a common hook, file or format.
- `case_record` reports how a link was derived. `case_native` uses Japanese placements. A container, caller or former claim is not proof of a full function role. Look up the corresponding regional grade separately.
- `case_resource` follows a format to candidate handlers. A handler with the right signature does not prove that a particular instance was loaded. For private extension layouts follow `extension` links to `extension_field`.
- `case_startup` joins a hook to cold startup challenges. A refusal may have protected another unit. Inspect `effect`, `refused`, `blocked` and `choice` before counting failures.

To add a case, assign a stable ID, describe one problem and its limits, then link at least one research record, implementation and verification path. Paths start at the repository root. A verification link can point to an offline check or a documented test procedure. Run the catalog check and query the new ID in both directions.
