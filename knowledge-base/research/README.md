# Research catalog

These 505 English studies describe how a result was obtained, where it applies and what could still change it. Start with the [list by game system](systems.md) if you have a gameplay question. For a known location, use the [address guide](../functions/README.md). To see why two projects disagree, check [corrections](corrections.tsv) and [connections](connections.tsv).

## Reading a result

For example, a hit can add damage to a running total before the game writes monster HP. Start with [damage arithmetic](damage/damage-arithmetic.md), look up `DF002` in the [damage findings](damage/findings.tsv) and follow its source IDs to [the register](damage/sources.tsv). Then open `J12-21199` to find work on the same native function by the Life project. The hook in that function and the HP writer answer different questions.

```sh
python -B knowledge-base/query.py --id DF002 --details
python -B knowledge-base/query.py --id J12-21199 --links none --limit 50
python -B knowledge-base/query.py --id XF074 --details
```

Each series has a guide, numbered findings and an independent source register. A source ID identifies one input in that series. A SHA-256 digest identifies its exact content. Several IDs can refer to the same original. The [document receipts](records/) retain a safe project label and a digest for archived material. Their subject labels help locate possible evidence. Only the findings and studies state the reviewed conclusions.

## Choose a starting point

| Question | First stop |
| --- | --- |
| How do I work from a feature to a test? | [Development cases](../development/README.md) |
| Can I move a hook to another region? | [Matching evidence](../regional/README.md) |
| Who owns the field at this offset? | [Field checks](field_checks/README.md) |
| Where do I find file layouts? | [Resources](resources/README.md) and [format studies](file-types/README.md) |
| Which tables have only an indirect public result? | [Table reviews](reviews/README.md) |

The 115 series below contain 11,312 findings. Each series links to its studies, findings and source register. A study can also appear in several [game systems](systems.md). A repeated source digest means that the authors reused an input. Count it once when looking for independent support.

## Evidence, regions and development

| Guide | Studies | Findings | Source IDs | Data |
| --- | ---: | ---: | ---: | --- |
| [Function identification and verification](methods/README.md) | 5 | 76 | 32 | [Findings](methods/findings.tsv) · [Sources](methods/sources.tsv) |
| [Regional matches and disagreement checks](regions/README.md) | 3 | 91 | 10 | [Findings](regions/findings.tsv) · [Sources](regions/sources.tsv) |
| [Native operation reviews](operations/README.md) | 6 | 32 | 14 | [Findings](operations/findings.tsv) · [Sources](operations/sources.tsv) |
| [Following original studies into the game](history/README.md) | 4 | 20 | 19 | [Findings](history/findings.tsv) · [Sources](history/sources.tsv) |
| [Native operations behind the 1.2.8 hooks](native/README.md) | 2 | 47 | 10 | [Findings](native/findings.tsv) · [Sources](native/sources.tsv) |
| [From startup slots to type descriptors](type_catalog/README.md) | 4 | 465 | 10 | [Findings](type_catalog/findings.tsv) · [Sources](type_catalog/sources.tsv) |
| [From a type table to its first allocation](class_factory/README.md) | 4 | 770 | 11 | [Findings](class_factory/findings.tsv) · [Sources](class_factory/sources.tsv) |
| [Identify a completed system object](system_instances/README.md) | 5 | 35 | 15 | [Findings](system_instances/findings.tsv) · [Sources](system_instances/sources.tsv) |
| [Check a field before using it](field_checks/README.md) | 8 | 92 | 22 | [Findings](field_checks/findings.tsv) · [Sources](field_checks/sources.tsv) |
| [Recovered tables and publication limits](reviews/README.md) | 3 | 27 | 33 | [Findings](reviews/findings.tsv) · [Sources](reviews/sources.tsv) |
| [Shared Adapter and plugin architecture](adapter/README.md) | 5 | 64 | 41 | [Findings](adapter/findings.tsv) · [Sources](adapter/sources.tsv) |
| [Startup admission and isolation](launch/README.md) | 3 | 18 | 33 | [Findings](launch/findings.tsv) · [Sources](launch/sources.tsv) |

### Regional matches and disagreement checks

Check the identity of an entry before considering a hook inside the routine. Use the disagreement cases to see which evidence could overturn a match.

- [How a port helps identify a stock entry](regions/ports.md) · 44 findings
- [When the starts disagree](regions/disagreements.md) · 4 findings
- [Checking a regional entry by behavior](regions/cpu.md) · 43 findings

### Native operation reviews

Check preserved names against entry behavior, look up conflicting observations and see which names remain open.

- [What a candidate search actually changes](operations/candidate-selection.md) · 7 findings
- [Retirement, rebuild and reference lifetime](operations/lifetime.md) · 4 findings
- [Item, HUD and equipment operations](operations/menus-and-equipment.md) · 4 findings
- [When the listing differs from the Japanese program](operations/stock-discrepancies.md) · 5 findings
- [Movement and effect controls](operations/transforms.md) · 5 findings
- [Seven entry names still withheld](operations/open-roles.md) · 7 findings

### Following original studies into the game

Compare the early purpose with the callable unit. Look for the original inputs, limits and side effects.

- [Separate association, action and movement](history/battle-and-movement.md) · 7 findings
- [Model and request gates](history/equipment-and-controls.md) · 2 findings
- [From motion selection to a pose comparison](history/motion-and-effects.md) · 5 findings
- [Default textures and native text paths](history/text-and-textures.md) · 6 findings

### Native operations behind the 1.2.8 hooks

Locate the three outfit operations, the stock list limits and the callers of the quest handlers.

- [How equipment presets and appearance sets stay in step](native/presets.md) · 20 findings
- [From a Guild Quest list to its native records](native/guild-lists.md) · 27 findings

### From startup slots to type descriptors

Trace each tagged call, the parent and lookup chains, packed allocation fields and the nine size changes.

- [Where the game starts registering types](type_catalog/startup.md) · 5 findings
- [How to read a type descriptor](type_catalog/descriptor.md) · 10 findings
- [Type registrations that change by region](type_catalog/regional.md) · 3 findings
- [What a registration entry tells you](type_catalog/groups.md) · 447 findings

### From a type table to its first allocation

Compare refusal with the first attempted write. Keep the root, tagged and null routes separate and look up each exact entry.

- [From a registered type to an allocation request](class_factory/request.md) · 2 findings
- [What the allocation controls prove](class_factory/controls.md) · 2 findings
- [Reading a factory binding](class_factory/methods.md) · 764 findings
- [Boundaries of a class match](class_factory/exceptions.md) · 2 findings

### Identify a completed system object

Test construction and repeated requests before using manager pointers. Compare the final type, actual writes and regional entry evidence.

- [When a system object is ready to inspect](system_instances/factory.md) · 16 findings
- [What happens on a second request](system_instances/repeat.md) · 5 findings
- [From a manager name to the correct field](system_instances/managers.md) · 6 findings
- [Checking a type through the final object table](system_instances/accessors.md) · 5 findings
- [Entry points outside the original Japanese listing](system_instances/peers.md) · 3 findings

### Check a field before using it

Trace the storage origin, touch rows, list membership and matrix pointer. Compare sort keys and selection gates. Test weighted boundaries, maximum capacities and sizes that remain open.

- [Where item storage ends and equipment begins](field_checks/boxes.md) · 9 findings
- [Follow the sample pointer and the counter decision](field_checks/touch.md) · 11 findings
- [Why two gathering selectors disagree at a boundary](field_checks/choices.md) · 11 findings
- [Reservation and membership in a gathering pool](field_checks/gathering.md) · 26 findings
- [Read an aligned draw matrix without confusing the pointer and its target](field_checks/matrix.md) · 6 findings
- [What reaches the sort key?](field_checks/sort.md) · 11 findings
- [Where the spare whetstone enters the stock flow](field_checks/selection.md) · 8 findings
- [How to read a byte count](field_checks/sizes.md) · 10 findings

### Recovered tables and publication limits

Use the source table ID to find its review. Read the scope and any short or missing rows before using an aggregate result.

- [Read the AI relation corrections in order](reviews/relations.md) · 8 findings
- [What the old damage plans actually establish](reviews/numbers.md) · 3 findings
- [Sixteen rendering tables and the limits of a draw trace](reviews/drawing.md) · 16 findings

### Startup admission and isolation

Start with one exact region and platform. Follow a refused site to the other affected callbacks before checking the settings menu.

- [Can the linked plugin select this title?](launch/admission.md) · 6 findings
- [Which other callbacks does a failed check affect?](launch/isolation.md) · 6 findings
- [Run the START callback while the model is in the menu](launch/menu.md) · 6 findings

## Hunters, equipment and quests

| Guide | Studies | Findings | Source IDs | Data |
| --- | ---: | ---: | ---: | --- |
| [Hunter state, gauges and reactions](hunters/README.md) | 3 | 66 | 6 | [Findings](hunters/findings.tsv) · [Sources](hunters/sources.tsv) |
| [Layered equipment and character editing](appearance/README.md) | 8 | 320 | 51 | [Findings](appearance/findings.tsv) · [Sources](appearance/sources.tsv) |
| [Equipment assignment, preview and dyes](apparel/README.md) | 5 | 72 | 4 | [Findings](apparel/findings.tsv) · [Sources](apparel/sources.tsv) |
| [Record versions and equipment display](layouts/README.md) | 2 | 32 | 9 | [Findings](layouts/findings.tsv) · [Sources](layouts/sources.tsv) |
| [Honing identity and Life activation](honing/README.md) | 4 | 40 | 5 | [Findings](honing/findings.tsv) · [Sources](honing/sources.tsv) |
| [Item eligibility and consumption](inventory/README.md) | 4 | 74 | 4 | [Findings](inventory/findings.tsv) · [Sources](inventory/sources.tsv) |
| [Carried tools, actual losses and item grants](tool_awards/README.md) | 4 | 20 | 15 | [Findings](tool_awards/findings.tsv) · [Sources](tool_awards/sources.tsv) |
| [From quest rows to Wystone cooldown](wystone_init/README.md) | 5 | 60 | 20 | [Findings](wystone_init/findings.tsv) · [Sources](wystone_init/sources.tsv) |
| [Moving items and stamina policy](movement/README.md) | 5 | 68 | 15 | [Findings](movement/findings.tsv) · [Sources](movement/sources.tsv) |
| [Combination lookup and success checks](recipes/README.md) | 2 | 43 | 14 | [Findings](recipes/findings.tsv) · [Sources](recipes/sources.tsv) |
| [Quest state, introduction and terrain routing](quests/README.md) | 3 | 67 | 15 | [Findings](quests/findings.tsv) · [Sources](quests/sources.tsv) |
| [Quest records and placement coordinates](placements/README.md) | 3 | 47 | 13 | [Findings](placements/findings.tsv) · [Sources](placements/sources.tsv) |
| [Terrain Editor and Flattened Terrain](maps/README.md) | 6 | 240 | 53 | [Findings](maps/findings.tsv) · [Sources](maps/sources.tsv) |
| [Guild, appearance and terrain extension records](extensions/README.md) | 3 | 34 | 27 | [Findings](extensions/findings.tsv) · [Sources](extensions/sources.tsv) |
| [Text input and candidate selection](keyboard/README.md) | 2 | 59 | 4 | [Findings](keyboard/findings.tsv) · [Sources](keyboard/sources.tsv) |
| [Input direction and menu callbacks](controls/README.md) | 4 | 56 | 24 | [Findings](controls/findings.tsv) · [Sources](controls/sources.tsv) |
| [Input snapshots and delayed buttons](buttons/README.md) | 5 | 60 | 14 | [Findings](buttons/findings.tsv) · [Sources](buttons/sources.tsv) |
| [Target cycling and reward collection](rewards/README.md) | 4 | 51 | 14 | [Findings](rewards/findings.tsv) · [Sources](rewards/sources.tsv) |
| [Quality of life from Q1 to Q25](qol/README.md) | 10 | 665 | 108 | [Findings](qol/findings.tsv) · [Sources](qol/sources.tsv) |

### Hunter state, gauges and reactions

Resolve the player and body pointers before checking a field. Distinguish a value being charged from the later reaction that uses it.

- [Which player does a helper read?](hunters/body-and-skills.md) · 15 findings
- [Follow a hunter HP or stamina change into the HUD](hunters/gauges.md) · 41 findings
- [From impact to a guard reaction](hunters/guard-and-item.md) · 10 findings

### Equipment assignment, preview and dyes

Resolve the slot, sex and pending equipment first. Then compare the model and material chosen for a preview with those on the saved item.

- [Which equipment slot changes?](apparel/assignment.md) · 6 findings
- [Pending equipment and the model change mask](apparel/pending.md) · 16 findings
- [Register a model and update its visibility bits](apparel/models.md) · 18 findings
- [From a saved swatch to a material call](apparel/dyes.md) · 15 findings
- [A matched material can still receive no parameter](apparel/parameters.md) · 17 findings

### Record versions and equipment display

Choose the format and record boundary before interpreting values. Check which equipment reading produces the visible sharpness range.

- [Choose a record boundary before applying a field](layouts/versioned-records.md) · 13 findings
- [Which equipment value determines sharpness?](layouts/sharpness.md) · 19 findings

### Honing identity and Life activation

Follow the selected item across its copies. Use the event test for activation and the stat path for a displayed value.

- [One selector, three copies](honing/mirrors.md) · 12 findings
- [When the preview carries a honing selector forward](honing/preview.md) · 11 findings
- [Separate the stat request from the honing choice](honing/stats.md) · 16 findings
- [Check the Life event at its actual boundary](honing/event.md) · 1 finding

### Item eligibility and consumption

Start with the item and its container. Follow an eligible request to the actual count change and check the saved pouch independently.

- [Which item can the player use?](inventory/gates.md) · 22 findings
- [Actor pouch and saved pouch](inventory/bags.md) · 15 findings
- [Full bags and item requests](inventory/requests.md) · 15 findings
- [From item commitment to HP, stamina and a result request](inventory/settlement.md) · 22 findings

### Carried tools, actual losses and item grants

Compare the marker with the use ID. Follow two sets of tool counters to the actual debit and the separate award and priority updates.

- [Selected row, active item and HUD state](tool_awards/selection.md) · 7 findings
- [When does gathering cost a tool?](tool_awards/wear.md) · 6 findings
- [Before and after a gathering award](tool_awards/award.md) · 5 findings
- [A quantity lookup has two possible owners](tool_awards/quantity.md) · 2 findings

### From quest rows to Wystone cooldown

Separate the shared setup level, two active slots and independent HUD denominators. Check the reset path and the second actor request.

- [Quest rows and the two Wystone inputs](wystone_init/setup.md) · 23 findings
- [Two ways the active timer can end](wystone_init/reset.md) · 11 findings
- [Which status slots contribute to the mask](wystone_init/status.md) · 6 findings
- [From an item row to the Wystone gauge](wystone_init/display.md) · 6 findings
- [Effect submission and the second request](wystone_init/request.md) · 14 findings

### Moving items and stamina policy

Trace a movement input and the proposed ground point, then check ownership, the stamina ceiling and item settlement in the selected build.

- [From a stick sample to a position update](movement/travel.md) · 34 findings
- [Does the proposed step leave the ground?](movement/floor.md) · 17 findings
- [Is an effect still scheduled?](movement/ownership.md) · 11 findings
- [What do 150, 200 and 360 measure?](movement/stamina.md) · 2 findings
- [What the released moving-item callbacks decide](movement/settlement.md) · 4 findings

### Combination lookup and success checks

Resolve the native recipe first. Compare the game table limits with the range accepted by the plugin.

- [Which pairs are real recipes?](recipes/lookup.md) · 24 findings
- [The two combination rates and the actual roll](recipes/rates.md) · 19 findings

### Quest state, introduction and terrain routing

Identify the active manager and region. Compare the field a native reader uses with the one selected by the released terrain callback.

- [The quest manager, its counter and its result record](quests/state.md) · 30 findings
- [From a quest member to an intro request](quests/intro.md) · 32 findings
- [Flattened Terrain v1.2.8 reads the wrong manager field in MH4U](quests/terrain-policy.md) · 5 findings

### Quest records and placement coordinates

Compare the selected list and packet before reading the coordinates. A successful lookup establishes an input to placement.

- [Which records would a quest edit change?](placements/lists.md) · 8 findings
- [From a selected quest row to an actor](placements/packets.md) · 27 findings
- [A successful coordinate lookup can still produce zero](placements/coordinates.md) · 12 findings

### Guild, appearance and terrain extension records

Identify the owner and record version before modifying a private copy. For quests, check which slot was committed and what the counter UI still has cached.

- [Q22 Guild Quest journal for editor authors](extensions/guild-editor.md) · 17 findings
- [Keeping appearance bindings when equipment changes](extensions/appearance-banks.md) · 12 findings
- [VFT1 reversible quest edits](extensions/terrain-edits.md) · 5 findings

### Text input and candidate selection

Check the active field and result buffer before comparing candidates. Retain the title and language when reproducing a character mismatch.

- [Following a game text result](keyboard/results.md) · 39 findings
- [Native candidate controls and the JPN extension](keyboard/candidates.md) · 20 findings

### Input direction and menu callbacks

Trace an input through its direction and state conditions before examining the callback. Use the menu path for settings that appear to change and then revert.

- [Which direction does the cancel use?](controls/directions.md) · 22 findings
- [From action flags to status publication](controls/status.md) · 18 findings
- [Four released control policies](controls/callbacks.md) · 4 findings
- [Notification, inventory and intro gates](controls/menus.md) · 12 findings

### Input snapshots and delayed buttons

Separate held buttons from new edges and delayed chords. Check the active command cache and the regional veto before attributing an action.

- [From controller input to a command](buttons/snapshot.md) · 16 findings
- [When A and B resolve](buttons/pairs.md) · 9 findings
- [Where the request goes after decoding](buttons/commands.md) · 16 findings
- [Roll direction, raw sectors and fresh edges](buttons/directions.md) · 7 findings
- [What can discard a snapshot](buttons/policy.md) · 12 findings

### Target cycling and reward collection

Choose a target or a panel action, then verify its destination and eligibility. A filled box can change the result even with a valid selection.

- [Target cycling and native eligibility](rewards/target.md) · 6 findings
- [Five actions on two native layers](rewards/panel.md) · 19 findings
- [What actually fits in the box?](rewards/box.md) · 21 findings
- [Replaying camera and result callbacks](rewards/checks.md) · 5 findings

## Combat and motion

| Guide | Studies | Findings | Source IDs | Data |
| --- | ---: | ---: | ---: | --- |
| [Guard Points and Charge Blade timing](guard/README.md) | 6 | 188 | 59 | [Findings](guard/findings.tsv) · [Sources](guard/sources.tsv) |
| [Valor and Hybrid Charge Blade](valor/README.md) | 6 | 159 | 33 | [Findings](valor/findings.tsv) · [Sources](valor/sources.tsv) |
| [Weapon Honing Life](life/README.md) | 6 | 190 | 73 | [Findings](life/findings.tsv) · [Sources](life/sources.tsv) |
| [Motion layer clocks](motion/README.md) | 1 | 31 | 9 | [Findings](motion/findings.tsv) · [Sources](motion/sources.tsv) |
| [Movement before terrain contact](root_motion/README.md) | 4 | 47 | 13 | [Findings](root_motion/findings.tsv) · [Sources](root_motion/sources.tsv) |
| [Motion cursor, compressed keys and equipment nodes](curves/README.md) | 4 | 45 | 12 | [Findings](curves/findings.tsv) · [Sources](curves/sources.tsv) |
| [Contact tests and eligible targets](contacts/README.md) | 4 | 113 | 9 | [Findings](contacts/findings.tsv) · [Sources](contacts/sources.tsv) |
| [Guard conditions, event identity and collection](eligibility/README.md) | 4 | 64 | 10 | [Findings](eligibility/findings.tsv) · [Sources](eligibility/sources.tsv) |
| [From a hit to part and HP changes](impacts/README.md) | 6 | 149 | 14 | [Findings](impacts/findings.tsv) · [Sources](impacts/sources.tsv) |
| [Monster HP, statuses and reactions](vitality/README.md) | 4 | 54 | 9 | [Findings](vitality/findings.tsv) · [Sources](vitality/sources.tsv) |
| [Poison, blast and repeated ticks](ailments/README.md) | 3 | 62 | 8 | [Findings](ailments/findings.tsv) · [Sources](ailments/sources.tsv) |
| [Projectile ownership and damage observation](projectiles/README.md) | 4 | 52 | 23 | [Findings](projectiles/findings.tsv) · [Sources](projectiles/sources.tsv) |
| [Gunlance parent and follow-up objects](ordnance/README.md) | 5 | 75 | 14 | [Findings](ordnance/findings.tsv) · [Sources](ordnance/sources.tsv) |
| [Charge Blade phials and shield requests](bursts/README.md) | 5 | 87 | 18 | [Findings](bursts/findings.tsv) · [Sources](bursts/sources.tsv) |
| [What chooses one delayed phial family](discharge/README.md) | 5 | 45 | 17 | [Findings](discharge/findings.tsv) · [Sources](discharge/sources.tsv) |
| [Direct Palico event options](palico/README.md) | 4 | 24 | 11 | [Findings](palico/findings.tsv) · [Sources](palico/sources.tsv) |
| [Companion actors and local ownership](companions/README.md) | 4 | 71 | 10 | [Findings](companions/findings.tsv) · [Sources](companions/sources.tsv) |
| [Damage calculation, native CRO and 3GX](damage/README.md) | 5 | 299 | 68 | [Findings](damage/findings.tsv) · [Sources](damage/sources.tsv) |

### Motion layer clocks

Compare current and previous frames in the same layer before interpreting an action change or crossed event.

- [Which clock does a motion hook see?](motion/layers.md) · 31 findings

### Movement before terrain contact

Trace the two clocks, hold timers, displacement sampling and yaw repair. Use the same step sequence in each comparison.

- [A movement tick before terrain contact](root_motion/tick.md) · 21 findings
- [What a motion request can change before it succeeds](root_motion/transition.md) · 9 findings
- [From layer samples to moving the root](root_motion/sample.md) · 10 findings
- [Root reset, turn words and yaw repair](root_motion/turns.md) · 7 findings

### Motion cursor, compressed keys and equipment nodes

Check the interval before decoding a rotation or remapping a node. The final cursor word and the key pointer have different roles.

- [Choose the right motion cursor](curves/cursors.md) · 18 findings
- [Motion key widths, duration and value](curves/packing.md) · 6 findings
- [From an equipment track to its node](curves/equipment.md) · 10 findings
- [Every effective LMT motion descriptor](curves/population.md) · 11 findings

### Contact tests and eligible targets

Prove that a test shape reaches the same coordinate space as its target before investigating why the target was filtered out.

- [Test one monster contact](contacts/geometry.md) · 31 findings
- [From local points to a cached shape](contacts/transforms.md) · 13 findings
- [Find which target an event can reach](contacts/roster.md) · 26 findings
- [Explain why a contact is skipped](contacts/filtering.md) · 43 findings

### Guard conditions, event identity and collection

Check the action, equipment, relative heading and alternate guard paths. Trace the actor pointers and event serial to the receiver before attributing a contact.

- [When a guard becomes eligible](eligibility/facing.md) · 14 findings
- [Locate the two embedded events](eligibility/records.md) · 18 findings
- [Original source, effective owner and serial](eligibility/identity.md) · 15 findings
- [Follow one contact into the receiving object](eligibility/receiver.md) · 17 findings

### From a hit to part and HP changes

Check the target body, physical and elemental contributions, part thresholds and HP write in that order. Motion away from a contact is a separate result.

- [How a monster gets a body, hitzones and HP](impacts/body-setup.md) · 46 findings
- [From a physical contact to a selected column](impacts/physical.md) · 29 findings
- [Element amounts and feedback calls](impacts/elements.md) · 21 findings
- [Part countdowns, thresholds and the extra ledgers](impacts/parts.md) · 24 findings
- [What does one damage number measure?](impacts/settlement.md) · 15 findings
- [When a body moves a point](impacts/separation.md) · 14 findings

### Monster HP, statuses and reactions

Identify the denominator and final writer before interpreting a percentage. Track decay and reaction conditions separately from the displayed damage.

- [Two percentages for one enemy](vitality/percentages.md) · 12 findings
- [Which HP value did the tool observe?](vitality/hp-writers.md) · 6 findings
- [Status amounts and decay clocks](vitality/decay.md) · 20 findings
- [What a reaction test can prove](vitality/reactions.md) · 16 findings

### Poison, blast and repeated ticks

Start with the threshold that consumes an amount. Trace the next tick and its request separately when HP and the visible status appear to disagree.

- [Poison and blast buildup](ailments/thresholds.md) · 27 findings
- [A periodic tick and a burst reach HP differently](ailments/ticks.md) · 13 findings
- [A visual timer can fire without a damage tick](ailments/requests.md) · 22 findings

### Projectile ownership and damage observation

Check who supplied the projectile and which area and seat each lookup uses. Use the fallback study for missing or conflicting ownership.

- [Which hunter is in this area?](projectiles/area.md) · 19 findings
- [Follow a type 22 projectile](projectiles/carriers.md) · 20 findings
- [From one contact to one queued label](projectiles/observer.md) · 9 findings
- [Great Desert siege ownership in v1.2.8](projectiles/fallback.md) · 4 findings

### Gunlance parent and follow-up objects

Compare three factory selectors and the observed final source. Check parent and child flags, field transfer and request gates.

- [Which object actually handles a Gunlance shell?](ordnance/dispatch.md) · 11 findings
- [Two shell requests with different layouts](ordnance/requests.md) · 17 findings
- [Follow the parent before the child exists](ordnance/parent.md) · 21 findings
- [A parent can finish without another object](ordnance/exit.md) · 7 findings
- [Child setup, time and repeated contact](ordnance/child.md) · 19 findings

### Charge Blade phials and shield requests

Follow two different object types and the type 3 child. Verify the remaining count and attachment path before comparing captured hits.

- [Which object emits the delayed phials?](bursts/identity.md) · 13 findings
- [Which slot sends the request?](bursts/target.md) · 17 findings
- [One update can issue one delayed child](bursts/emission.md) · 20 findings
- [Following the type 3 child](bursts/children.md) · 32 findings
- [Track requests in their own namespaces](bursts/cues.md) · 5 findings

### What chooses one delayed phial family

Verify the six action modes, saved count and initialized spread. Compare the two request types and their timing with the previous contact sample.

- [How the delayed phial family is selected](discharge/choice.md) · 20 findings
- [From a saved count to a sequence of positions](discharge/sequence.md) · 1 finding
- [Reading the motion threshold helper](discharge/timing.md) · 8 findings
- [Two contact slots and two feedback bits](discharge/contact.md) · 11 findings
- [Discharge effects around the timed request](discharge/effects.md) · 5 findings

### Direct Palico event options

Track the owner, action conditions, affinity inputs and ordered additions before attributing a direct companion hit.

- [Direct Palico records](palico/origin.md) · 4 findings
- [Which companion actions can change the category](palico/gates.md) · 13 findings
- [Affinity comes from four codes and two option bits](palico/affinity.md) · 5 findings
- [Companion additions and fallback properties](palico/selection.md) · 2 findings

### Companion actors and local ownership

Check both slots during admission and teardown. Compare a typed companion actor with its direct event and its region-specific count mirror.

- [Which Palico owns the event](companions/slots.md) · 6 findings
- [Admitting a quest companion](companions/roster.md) · 25 findings
- [From the actor table to the event argument](companions/actor.md) · 8 findings
- [Count, slot and resource lifetimes](companions/release.md) · 32 findings

## Monsters and ecology

| Guide | Studies | Findings | Source IDs | Data |
| --- | ---: | ---: | ---: | --- |
| [Monster behavior and AI](monsters/README.md) | 7 | 200 | 39 | [Findings](monsters/findings.tsv) · [Sources](monsters/sources.tsv) |
| [Monster construction and virtual methods](families/README.md) | 2 | 70 | 7 | [Findings](families/findings.tsv) · [Sources](families/sources.tsv) |
| [Monster setup and retirement](lifecycle/README.md) | 4 | 110 | 7 | [Findings](lifecycle/findings.tsv) · [Sources](lifecycle/sources.tsv) |
| [Monster activation and setup records](birth/README.md) | 6 | 129 | 7 | [Findings](birth/findings.tsv) · [Sources](birth/sources.tsv) |
| [Seltas links and other monster peers](partners/README.md) | 3 | 49 | 8 | [Findings](partners/findings.tsv) · [Sources](partners/sources.tsv) |
| [Departure decisions and contribution channels](decisions/README.md) | 4 | 77 | 7 | [Findings](decisions/findings.tsv) · [Sources](decisions/sources.tsv) |
| [Script priority, action changes and HP bands](routing/README.md) | 4 | 70 | 6 | [Findings](routing/findings.tsv) · [Sources](routing/sources.tsv) |
| [After an action is published](aftermath/README.md) | 6 | 78 | 8 | [Findings](aftermath/findings.tsv) · [Sources](aftermath/sources.tsv) |
| [Local monster event records](signals/README.md) | 5 | 84 | 7 | [Findings](signals/findings.tsv) · [Sources](signals/sources.tsv) |
| [Visibility and segment queries](sensing/README.md) | 4 | 76 | 8 | [Findings](sensing/findings.tsv) · [Sources](sensing/sources.tsv) |
| [Monster script resources and interpretation](programs/README.md) | 3 | 45 | 10 | [Findings](programs/findings.tsv) · [Sources](programs/sources.tsv) |
| [Action thresholds and continuations](selection/README.md) | 2 | 38 | 6 | [Findings](selection/findings.tsv) · [Sources](selection/sources.tsv) |
| [Candidate scores and target choice](scores/README.md) | 5 | 69 | 10 | [Findings](scores/findings.tsv) · [Sources](scores/sources.tsv) |
| [Departure decisions and ordinary area routes](ecology/README.md) | 4 | 60 | 12 | [Findings](ecology/findings.tsv) · [Sources](ecology/sources.tsv) |
| [Arrival, retirement and small monster retreat](exits/README.md) | 3 | 57 | 18 | [Findings](exits/findings.tsv) · [Sources](exits/sources.tsv) |

### Monster construction and virtual methods

Resolve a species to a construction family before looking up methods. A common virtual slot can have several region-specific implementations.

- [Recover the actor behind a roster slot](families/construction.md) · 12 findings
- [Look up monster methods by family](families/methods.md) · 58 findings

### Monster setup and retirement

Identify the active owner before tracing the roster. Track seat selection, removal, resource release and embedded arrays independently.

- [From an actor to a ready monster](lifecycle/setup.md) · 36 findings
- [How a roster sweep picks another hunter](lifecycle/handover.md) · 21 findings
- [Distinguish the roster sweep from deactivation](lifecycle/retirement.md) · 31 findings
- [Destruction of the embedded monster members](lifecycle/members.md) · 22 findings

### Monster activation and setup records

Check the activation mode, owner bit, quest code and region. Then follow placement, requested actions, attachment rows, initial levels and reference release separately.

- [Activation and the starting HP record](birth/activation.md) · 20 findings
- [Placement keys, room rules and action requests](birth/placement.md) · 11 findings
- [Secondary action publication and the motion call](birth/motion.md) · 20 findings
- [Part attachment and the three-slot limit](birth/model.md) · 41 findings
- [Starting gauge and optional parameter rows](birth/rows.md) · 28 findings
- [Reference replacement and last release](birth/references.md) · 9 findings

### Seltas links and other monster peers

Keep family work separate from common state. Test the first invalid candidate and compare the reverse direction before assuming a reciprocal link.

- [Seltas and Seltas Queen do not search in the same order](partners/pairs.md) · 17 findings
- [Attachment changes and action notifications](partners/actions.md) · 20 findings
- [Peer keys, area filters and the alert transition](partners/peers.md) · 12 findings

### Departure decisions and contribution channels

Compare the exact caller order and early exits. A byte store can leave the old value intact, and a request can survive a rejected response.

- [Which departure check can win?](decisions/departure.md) · 14 findings
- [Which metadata survives settlement?](decisions/reconstruction.md) · 36 findings
- [Separate accumulation from HP](decisions/channels.md) · 14 findings
- [Two timer paths and a surviving request bit](decisions/responses.md) · 13 findings

### Script priority, action changes and HP bands

First trace the cursor. Check the actual action, applied scale and threshold separately before assigning a behavior.

- [The first available program and the next cursor](routing/programs.md) · 19 findings
- [From requested action to published pair](routing/publish.md) · 20 findings
- [Which percentage is selected?](routing/weights.md) · 6 findings
- [Two bounded gauge paths](routing/gauges.md) · 25 findings

### After an action is published

Follow one group and action through gauge adjustment, registration cleanup and conditional requests. Read the actual consumer before giving a timer a unit or a request a visible result.

- [What happens after an action is published](aftermath/dispatch.md) · 11 findings
- [Action costs, scaling and repeated responses](aftermath/rates.md) · 12 findings
- [Matching and retiring an owner registration](aftermath/ownership.md) · 13 findings
- [A hunter referring to this monster](aftermath/hunters.md) · 5 findings
- [Roster counters and the group-eleven notice](aftermath/release.md) · 23 findings
- [Conditional request IDs and profile flags](aftermath/queue.md) · 14 findings

### Local monster event records

Identify the selector and separate the outer header from the inner key. Compare the actual part values, target keys, status sources and the local decision to forward a record.

- [Which monster state record is prepared](signals/selector.md) · 10 findings
- [The 148-byte actor record](signals/large.md) · 27 findings
- [The 108-byte actor record](signals/smaller.md) · 34 findings
- [Shared record headers and different service gates](signals/headers.md) · 8 findings
- [Why a six-byte operation has several callers](signals/spans.md) · 5 findings

### Visibility and segment queries

Start with the two eligibility masks. Compare the caller, area, distance and query conditions before tracing a selected target.

- [Which actors enter a candidate mask?](sensing/candidates.md) · 26 findings
- [Planar reach, angle wrap and the height exception](sensing/geometry.md) · 13 findings
- [From an owner to a world segment](sensing/segments.md) · 21 findings
- [Two collision filters with different continuations](sensing/callbacks.md) · 16 findings

### Monster script resources and interpretation

Resolve the program for one species and follow a selected operand. Use the capture comparison to identify what was actually observed.

- [From a monster key to a command cursor](programs/binding.md) · 32 findings
- [Read a monster command file without executing it](programs/commands.md) · 9 findings
- [Where the old monster script recording stops](programs/capture.md) · 4 findings

### Action thresholds and continuations

Distinguish the moment a condition passes from the command that continues a sequence.

- [What happens when several candidates qualify?](selection/thresholds.md) · 20 findings
- [What actually runs after a program change?](selection/continuations.md) · 18 findings

### Candidate scores and target choice

Follow an input to its consumer before assigning a weight. Check distance, saturation, ties and the final selection independently.

- [Follow a candidate into the target vector](scores/descriptors.md) · 13 findings
- [Read the tuning data behind a monster's choices](scores/tuning.md) · 15 findings
- [How the six detection counters change](scores/distance.md) · 23 findings
- [One received amount, several different scores](scores/accumulation.md) · 14 findings
- [When a monster takes the largest score](scores/choice.md) · 4 findings

### Departure decisions and ordinary area routes

Check eligibility and elapsed state before looking for a route. A graph edge alone cannot explain a departure.

- [Trace the time a monster stays in a room](ecology/residence.md) · 15 findings
- [Distinguish a departure request from an area change](ecology/decisions.md) · 19 findings
- [From an AI operand to the next room](ecology/routes.md) · 10 findings
- [Reproduce a room graph](ecology/field-graph.md) · 16 findings

### Arrival, retirement and small monster retreat

Separate arrival, a request to leave and removal from a roster. The joint-build checks cover the retreat decision under controlled inputs.

- [A room can be reached while the destination is still pending](exits/arrival.md) · 7 findings
- [When does a monster actually leave the roster?](exits/retirement.md) · 30 findings
- [Q19 in the joint v1.2.8 plugin](exits/retreat.md) · 20 findings

## Formats, effects and sound

| Guide | Studies | Findings | Source IDs | Data |
| --- | ---: | ---: | ---: | --- |
| [Resource formats and conversion](resources/README.md) | 5 | 63 | 25 | [Findings](resources/findings.tsv) · [Sources](resources/sources.tsv) |
| [Native resource readers and file layouts](file-types/README.md) | 6 | 907 | 22 | [Findings](file-types/findings.tsv) · [Sources](file-types/sources.tsv) |
| [Effect directories and missing resources](dependencies/README.md) | 3 | 36 | 12 | [Findings](dependencies/findings.tsv) · [Sources](dependencies/sources.tsv) |
| [Motion effects and status requests](effects/README.md) | 4 | 57 | 23 | [Findings](effects/findings.tsv) · [Sources](effects/sources.tsv) |
| [Effect owners and retirement](owners/README.md) | 5 | 80 | 6 | [Findings](owners/findings.tsv) · [Sources](owners/sources.tsv) |
| [Effect generators and request routing](generators/README.md) | 4 | 108 | 7 | [Findings](generators/findings.tsv) · [Sources](generators/sources.tsv) |
| [Effect placement and resource lifetime](mounts/README.md) | 4 | 41 | 19 | [Findings](mounts/findings.tsv) · [Sources](mounts/sources.tsv) |
| [Effect attachment, rotation and submission](optics/README.md) | 4 | 47 | 22 | [Findings](optics/findings.tsv) · [Sources](optics/sources.tsv) |
| [Effect rotation, attachment and color](basis/README.md) | 4 | 63 | 13 | [Findings](basis/findings.tsv) · [Sources](basis/sources.tsv) |
| [Animated transform and color tracks](keyframes/README.md) | 4 | 57 | 14 | [Findings](keyframes/findings.tsv) · [Sources](keyframes/sources.tsv) |
| [Model colors and particle updates](particles/README.md) | 5 | 81 | 15 | [Findings](particles/findings.tsv) · [Sources](particles/sources.tsv) |
| [Owner tint and particle lifetime](tints/README.md) | 5 | 66 | 14 | [Findings](tints/findings.tsv) · [Sources](tints/sources.tsv) |
| [Environment fog and the earlier default rewrite](lighting/README.md) | 4 | 50 | 12 | [Findings](lighting/findings.tsv) · [Sources](lighting/sources.tsv) |
| [Owner clock and parent admission](cadence/README.md) | 4 | 47 | 12 | [Findings](cadence/findings.tsv) · [Sources](cadence/sources.tsv) |
| [Generator timing and five-layer lifetime](envelopes/README.md) | 5 | 73 | 26 | [Findings](envelopes/findings.tsv) · [Sources](envelopes/sources.tsv) |
| [Model effect coordinates, clocks and key intervals](coordinates/README.md) | 4 | 59 | 12 | [Findings](coordinates/findings.tsv) · [Sources](coordinates/sources.tsv) |
| [Circular Guard Point effect](ring/README.md) | 9 | 242 | 62 | [Findings](ring/findings.tsv) · [Sources](ring/sources.tsv) |
| [Audio requests, banks and queues](sound/README.md) | 5 | 118 | 33 | [Findings](sound/findings.tsv) · [Sources](sound/sources.tsv) |
| [Actor sound requests and voice cleanup](actor_audio/README.md) | 3 | 71 | 10 | [Findings](actor_audio/findings.tsv) · [Sources](actor_audio/sources.tsv) |
| [From reserved sound commands to the worker](audio_publish/README.md) | 4 | 56 | 9 | [Findings](audio_publish/findings.tsv) · [Sources](audio_publish/sources.tsv) |
| [From a cue ID to a spatial sound command](cue_events/README.md) | 4 | 60 | 20 | [Findings](cue_events/findings.tsv) · [Sources](cue_events/sources.tsv) |

### Native resource readers and file layouts

Find the actual member type and reader first. Treat an extension, a header signature and a successful consumer call as separate facts.

- [Archive identity, quests and scene data](file-types/world.md) · 106 findings
- [From an archive entry to the right native method](file-types/dispatch.md) · 548 findings
- [Buffering, copies and return values](file-types/streams.md) · 27 findings
- [Models, materials, shaders and effects](file-types/graphics.md) · 88 findings
- [Text, layout and keyboard resources](file-types/text.md) · 78 findings
- [Sound resource directories and lifetimes](file-types/audio.md) · 60 findings

### Effect directories and missing resources

Verify the member index before counting effects. A valid directory can still refer to a missing dependency.

- [EFL directory and live dependency rows](dependencies/members.md) · 20 findings
- [What a missing dependency looks like](dependencies/lookups.md) · 13 findings
- [Counting effect resources across regions](dependencies/coverage.md) · 3 findings

### Motion effects and status requests

Find the event row that is actually selected. Trace its binding and request before assigning a visual effect to an ailment.

- [From an MEF member to a live row](effects/motion-rows.md) · 19 findings
- [Which motion effect did this monster load?](effects/binding.md) · 26 findings
- [Status requests, rooms and EFL names](effects/request-paths.md) · 6 findings
- [Poison and Blast labels in the linked plugin](effects/status-labels.md) · 6 findings

### Effect owners and retirement

Separate a successful request from a constructed effect. Identify its logical owner and group before testing cleanup.

- [Why a successful effect request can still be empty](owners/requests.md) · 19 findings
- [From the factory to the first row test](owners/construction.md) · 22 findings
- [Parent, logical attachment and orientation](owners/attachment.md) · 19 findings
- [Three ways an effect can be registered](owners/groups.md) · 10 findings
- [Retirement, cleanup and reuse](owners/retirement.md) · 10 findings

### Effect generators and request routing

Identify the generator class, then check selection and the transform it uses. Revisit the failure cases if a request succeeds without the expected emission.

- [Finding the right generator class](generators/classes.md) · 77 findings
- [How a request becomes a generator list](generators/selection.md) · 9 findings
- [Why five generators can share four transforms](generators/transforms.md) · 20 findings
- [Reading a generator failure at the right boundary](generators/failures.md) · 2 findings

### Effect placement and resource lifetime

Identify the attachment root before following storage and pool use. A release request alone cannot tell you when a frame stopped using the resource.

- [How a mounted effect chooses its root](mounts/root.md) · 7 findings
- [Admission and storage before the first particle](mounts/storage.md) · 16 findings
- [Calculate one model generator's reservation](mounts/pool.md) · 14 findings
- [Replaying the private GP mount in version 1.2.8](mounts/release.md) · 4 findings

### Effect attachment, rotation and submission

Check the parent and orientation first, then compare the submitted command state with the extra treatment used by the ring.

- [Which transforms the released ring keeps](optics/anchoring.md) · 6 findings
- [Recover an actor rotation without guessing the order](optics/rotation.md) · 18 findings
- [From a command cache to the next pending job](optics/sealing.md) · 15 findings
- [Check the extra GP draws separately from the five layers](optics/treatment.md) · 8 findings

### Effect rotation, attachment and color

Compare the point direction, both group inputs and the selected camera. Trace the admission checks at the caller before interpreting a color slot.

- [Three ways to turn an effect](basis/orientation.md) · 8 findings
- [Follow both groups from one transform member](basis/groups.md) · 29 findings
- [Select the active camera before computing a direction](basis/cameras.md) · 8 findings
- [Check the owner before changing a recovery color](basis/color.md) · 18 findings

### Animated transform and color tracks

Identify the clock and the key stride, then follow the active channel through both interval paths. Compare per-byte rounding and the final local pose independently.

- [Which time reaches a transform](keyframes/clocks.md) · 11 findings
- [Intervals and three-axis samples](keyframes/vectors.md) · 15 findings
- [Two distinct fractions in a packed-color track](keyframes/colors.md) · 17 findings
- [Keyed transforms in ordinary effect lists](keyframes/files.md) · 14 findings

### Model colors and particle updates

Check the timed color weight, the default branch, the two output slots and the first update that can end a particle. Follow every effective type-five color input into a controlled stock initializer.

- [The base color and the two output slots](particles/colors.md) · 25 findings
- [The auxiliary record and the two counters](particles/slots.md) · 13 findings
- [Scalar failure and vector updates](particles/movement.md) · 21 findings
- [Model selection and animation phase](particles/phase.md) · 18 findings
- [Color inputs across the stock model lists](particles/survey.md) · 4 findings

### Owner tint and particle lifetime

Compare a stored color with the callback that actually reads it. Follow both banks, the two chains and the count after a failed scalar update.

- [Where the model defaults come from](tints/defaults.md) · 23 findings
- [Which tint reaches a model](tints/callback.md) · 16 findings
- [Visits, removals and the last tint](tints/update.md) · 7 findings
- [Particle lifetime and list membership](tints/lists.md) · 9 findings
- [How the motion pass changes the two positions](tints/positions.md) · 11 findings

### Environment fog and the earlier default rewrite

Reproduce the paired historical colors with several different environment values. Follow the camera and palette before the first base store.

- [Two recorded colors cannot determine the original lighting](lighting/ambiguity.md) · 1 finding
- [How an effect finds ColorFog](lighting/lookup.md) · 14 findings
- [How distance changes two owner color inputs](lighting/fog.md) · 10 findings
- [A second writer before particle creation](lighting/defaults.md) · 25 findings

### Owner clock and parent admission

Check class, status and control transfer. Trace a rate from the resource into a whole update and separate fractional displacement from elapsed steps.

- [Check the owner before reading the clock](cadence/entry.md) · 4 findings
- [From a resource rate to a whole effect step](cadence/clock.md) · 19 findings
- [The embedded link and the parent class](cadence/parent.md) · 15 findings
- [Following a parent and refreshing a transform](cadence/motion.md) · 9 findings

### Generator timing and five-layer lifetime

Recheck the animation and each color writer through the final release. Trace phase changes, scheduler delays, rejected births and reuse of an apparently inactive slot.

- [Five GP layers through their last live update](envelopes/release.md) · 6 findings
- [What explains the earlier GP color measurements](envelopes/history.md) · 2 findings
- [From three durations to a particle gain](envelopes/phases.md) · 18 findings
- [Birth requests, available slots and completion](envelopes/schedule.md) · 24 findings
- [Reuse, scale and positions](envelopes/slots.md) · 23 findings

### Model effect coordinates, clocks and key intervals

Find the actual model row and the clock it uses. Check both coordinate buffers before interpreting a rendered difference.

- [Locate the model coordinate source](coordinates/control.md) · 14 findings
- [Compare both sides of the particle](coordinates/banks.md) · 15 findings
- [Keys, samples and closing intervals](coordinates/polynomial.md) · 18 findings
- [Effective EFL model descriptors](coordinates/descriptors.md) · 12 findings

### Audio requests, banks and queues

Start with the requested ID and the selected voice or bank. Follow queue admission separately from the final playback result.

- [Follow a sound request by ID](sound/requests.md) · 26 findings
- [From an SNDB group to eligible samples](sound/banks.md) · 31 findings
- [Which requests reach a voice](sound/voice.md) · 25 findings
- [What happens after a sound call](sound/queue.md) · 31 findings
- [Follow the GP cue through the combined release](sound/opening.md) · 5 findings

### Actor sound requests and voice cleanup

Resolve a sound link, compare four row writers and trace the three different ways a command or voice can be stopped.

- [From an actor to a pending cue](actor_audio/events.md) · 19 findings
- [Stop a matching voice without losing the wrong link](actor_audio/release.md) · 23 findings
- [A fade can reach zero before it finishes](actor_audio/levels.md) · 29 findings

### From reserved sound commands to the worker

Test both ring cursors before and after publication, then follow pause masks, listener transforms and the shutdown paths.

- [Which sound commands can a worker read?](audio_publish/queues.md) · 12 findings
- [Hold, resume and consume sound commands](audio_publish/worker.md) · 14 findings
- [Which position and gains reach the output service?](audio_publish/output.md) · 22 findings
- [What the sound service lifetime test covers](audio_publish/lifetime.md) · 8 findings

### From a cue ID to a spatial sound command

Check ownership, token selection, priority and listener distance. Compare SCST response curves with the original readers and selectors.

- [What a registered sound event proves](cue_events/dispatch.md) · 5 findings
- [Decode the cue before changing its priority](cue_events/attributes.md) · 24 findings
- [A distance test and an attachment can use different positions](cue_events/position.md) · 10 findings
- [SCST sound curves from bytes to the native response](cue_events/curves.md) · 21 findings

## Text, HUD and graphics

| Guide | Studies | Findings | Source IDs | Data |
| --- | ---: | ---: | ---: | --- |
| [Single screen and high resolution](display/README.md) | 7 | 181 | 40 | [Findings](display/findings.tsv) · [Sources](display/sources.tsv) |
| [Display settings, buffers and frame submission](screens/README.md) | 4 | 96 | 9 | [Findings](screens/findings.tsv) · [Sources](screens/sources.tsv) |
| [Display filters and sampling](filters/README.md) | 5 | 60 | 10 | [Findings](filters/findings.tsv) · [Sources](filters/sources.tsv) |
| [Guide resources and diagram selection](notes/README.md) | 2 | 27 | 9 | [Findings](notes/findings.tsv) · [Sources](notes/sources.tsv) |
| [Tips and monster records in Hunter’s Notes](notebook/README.md) | 5 | 45 | 8 | [Findings](notebook/findings.tsv) · [Sources](notebook/sources.tsv) |
| [From a pane to a message](lexicon/README.md) | 4 | 50 | 7 | [Findings](lexicon/findings.tsv) · [Sources](lexicon/sources.tsv) |
| [Native glyph lookup, line breaks and spacing](letters/README.md) | 3 | 69 | 9 | [Findings](letters/findings.tsv) · [Sources](letters/sources.tsv) |
| [Text, child pools and CPU records](typeset/README.md) | 5 | 46 | 11 | [Findings](typeset/findings.tsv) · [Sources](typeset/sources.tsv) |
| [From a layout file to HUD slots](hudpool/README.md) | 7 | 98 | 14 | [Findings](hudpool/findings.tsv) · [Sources](hudpool/sources.tsv) |
| [HUD services, Arena desk and animation lists](panels/README.md) | 8 | 94 | 14 | [Findings](panels/findings.tsv) · [Sources](panels/sources.tsv) |
| [When the battle HUD receives a frame](frame_dispatch/README.md) | 4 | 36 | 21 | [Findings](frame_dispatch/findings.tsv) · [Sources](frame_dispatch/sources.tsv) |
| [The battle HUD and party rows](battle_hud/README.md) | 4 | 41 | 18 | [Findings](battle_hud/findings.tsv) · [Sources](battle_hud/sources.tsv) |
| [Wystones, weapon slots and numeric text](weapon_hud/README.md) | 5 | 48 | 14 | [Findings](weapon_hud/findings.tsv) · [Sources](weapon_hud/sources.tsv) |
| [From a sharpness change to seven stock tracks](sharpness_hud/README.md) | 3 | 14 | 19 | [Findings](sharpness_hud/findings.tsv) · [Sources](sharpness_hud/sources.tsv) |
| [The selected ammo counter and its alternatives](ammo_hud/README.md) | 5 | 45 | 17 | [Findings](ammo_hud/findings.tsv) · [Sources](ammo_hud/sources.tsv) |
| [Taking an item from a shared grid](item_grid/README.md) | 5 | 50 | 23 | [Findings](item_grid/findings.tsv) · [Sources](item_grid/sources.tsv) |
| [From a selected row to an item label](item_bar/README.md) | 3 | 13 | 20 | [Findings](item_bar/findings.tsv) · [Sources](item_bar/sources.tsv) |
| [HUD animation clocks, binding and property writes](timelines/README.md) | 5 | 45 | 12 | [Findings](timelines/findings.tsv) · [Sources](timelines/sources.tsv) |
| [Damage numbers in the plugin](digits/README.md) | 4 | 73 | 47 | [Findings](digits/findings.tsv) · [Sources](digits/sources.tsv) |
| [Native text records and draw requests](drawing/README.md) | 4 | 73 | 8 | [Findings](drawing/findings.tsv) · [Sources](drawing/sources.tsv) |
| [Projection slots and screen coordinates](projections/README.md) | 3 | 44 | 7 | [Findings](projections/findings.tsv) · [Sources](projections/sources.tsv) |
| [Equipment preview, lens units and overlay lifetime](preview/README.md) | 4 | 76 | 9 | [Findings](preview/findings.tsv) · [Sources](preview/sources.tsv) |
| [Native HUD and text rendering](renderer/README.md) | 6 | 194 | 51 | [Findings](renderer/findings.tsv) · [Sources](renderer/sources.tsv) |
| [Descriptor tables, construction and retirement](registry/README.md) | 4 | 68 | 8 | [Findings](registry/findings.tsv) · [Sources](registry/sources.tsv) |
| [Texture memory, file reads and display surfaces](textures/README.md) | 6 | 155 | 14 | [Findings](textures/findings.tsv) · [Sources](textures/sources.tsv) |
| [Rendering commands and cache identity](packets/README.md) | 4 | 64 | 8 | [Findings](packets/findings.tsv) · [Sources](packets/sources.tsv) |
| [Drawing cost, reuse and retirement](performance/README.md) | 4 | 125 | 124 | [Findings](performance/findings.tsv) · [Sources](performance/sources.tsv) |
| [Native display startup and ownership](recovery/README.md) | 7 | 142 | 83 | [Findings](recovery/findings.tsv) · [Sources](recovery/sources.tsv) |
| [Material color selectors and overrides](combiner/README.md) | 2 | 35 | 6 | [Findings](combiner/findings.tsv) · [Sources](combiner/sources.tsv) |
| [Service initialization and frame timing](timing/README.md) | 2 | 45 | 8 | [Findings](timing/findings.tsv) · [Sources](timing/sources.tsv) |

### Display settings, buffers and frame submission

Trace a control from its registered entry to the state it actually reads or changes. Record the selected view and buffer before following the frame.

- [Find a setting by its registration](screens/registration.md) · 13 findings
- [Know whether the getter reports an edit or the live setting](screens/settings.md) · 49 findings
- [Read the upper and lower pointers that the CPU actually publishes](screens/buffers.md) · 14 findings
- [Distinguish the queued display pass from the next surface transfers](screens/frames.md) · 20 findings

### Display filters and sampling

Compare the selected program, state and camera for the same pass. Read the sampling constraints before concluding that the pixels changed.

- [Trace a filter preset to the selected program](filters/programs.md) · 14 findings
- [Check the draw state that survives a screen pass](filters/commands.md) · 13 findings
- [Reconstruct the camera before comparing stereo images](filters/cameras.md) · 12 findings
- [Measure the scene filter before adjusting ring brightness](filters/gradient.md) · 10 findings
- [Follow the 2D anti-aliasing and stereo choices](filters/sampling.md) · 11 findings

### Guide resources and diagram selection

Follow the guide reader to the selected diagram. Match the resource key within the correct region and language.

- [Follow a guide from the menu to the selected page](notes/reading.md) · 22 findings
- [Match a guide to a layout and a node](notes/diagram-keys.md) · 5 findings

### Tips and monster records in Hunter’s Notes

Check the branch and selection position before reading a profile. Follow the requested counts, size class and pane update separately.

- [Separate registration from the tips directory](notebook/tips.md) · 9 findings
- [Follow a monster selection to a page](notebook/species.md) · 10 findings
- [Count groups and the order of truncation](notebook/numbers.md) · 6 findings
- [Separate stored size, threshold class and display value](notebook/sizes.md) · 11 findings
- [Change one page bit or one pane](notebook/panes.md) · 9 findings

### From a pane to a message

Resolve the two handle words, selected bank and command position before measuring the text. A unit count does not establish a rendered width.

- [Pane search, reserved keys and the returned handle](lexicon/panes.md) · 9 findings
- [From an equipment category to a text request](lexicon/names.md) · 6 findings
- [Packed text indices and replacement versus append](lexicon/records.md) · 25 findings
- [Measuring a message before reserving children](lexicon/lines.md) · 10 findings

### Native glyph lookup, line breaks and spacing

Follow a character through the directory and its line layout. Measure spacing with the selected font and scale held fixed.

- [Find the row the game will use](letters/directories.md) · 16 findings
- [From text to a chain of leaves](letters/lines.md) · 41 findings
- [Measure the text the caller actually passes](letters/spacing.md) · 12 findings

### Text, child pools and CPU records

Check the state, workspace and leaf addresses first. Follow the requested size and actual scale into a CPU record. Verify distinct output ordinals separately.

- [Direct text and its two state objects](typeset/inputs.md) · 11 findings
- [Which count survives a clear](typeset/children.md) · 11 findings
- [What the text interpreter saves](typeset/commands.md) · 7 findings
- [From a paired group to a text record](typeset/drawing.md) · 15 findings
- [Where the two glyph scale factors come from](typeset/defaults.md) · 2 findings

### From a layout file to HUD slots

Check the bank counts against the number of typed payloads. Follow links and output positions separately, then distinguish the remaining work from a visible result.

- [What a HUD layout manager reserves](hudpool/allocation.md) · 31 findings
- [Three paired streams](hudpool/buffers.md) · 11 findings
- [Registering and replacing a HUD owner](hudpool/owners.md) · 22 findings
- [Acknowledging work and retiring links](hudpool/retirement.md) · 8 findings
- [From LYT records to a runtime tree](hudpool/tree.md) · 15 findings
- [Checking all effective layout members](hudpool/stock.md) · 10 findings
- [When requested text actually gets children](hudpool/expansion.md) · 1 finding

### HUD services, Arena desk and animation lists

Verify a program and its target nodes in their actual archive and language. A missing group, an exhausted handle pool and a hidden pane have different causes.

- [Three different levels of HUD storage](panels/service.md) · 20 findings
- [Replacing one entry in a layout](panels/slots.md) · 4 findings
- [Arena title transport](panels/titles.md) · 4 findings
- [Building a desk from six actual layouts](panels/desk.md) · 12 findings
- [Controller, target and program](panels/tracks.md) · 28 findings
- [What the playback inputs establish](panels/time.md) · 4 findings
- [LANL version 5 layout animation lists](panels/directory.md) · 18 findings
- [Direct targets and alternate ranges](panels/matches.md) · 4 findings

### When the battle HUD receives a frame

Follow the regional admission byte to the Q17 call. Test the two status rotations, companion inputs and bulk hide path.

- [What actually reaches Q17?](frame_dispatch/entry.md) · 12 findings
- [Two concurrent status rotations](frame_dispatch/cycle.md) · 13 findings
- [The companion has an extra mask source](frame_dispatch/partner.md) · 5 findings
- [Separate the HUD reset from a timed notice](frame_dispatch/reset.md) · 6 findings

### The battle HUD and party rows

Check where the frame returns, who owns each of the four rows and when a timer or visibility request can change.

- [Where Q17 returns to the battle HUD](battle_hud/frame.md) · 15 findings
- [Which actor owns a party row](battle_hud/roster.md) · 8 findings
- [Why an amount can stall, disappear or exceed one](battle_hud/limits.md) · 9 findings
- [What changes when the HUD toggles a group](battle_hud/groups.md) · 9 findings

### Wystones, weapon slots and numeric text

Distinguish an active inventory row, a permitted weapon layer and the value that reaches the text request.

- [What the two Wystone slots actually change](weapon_hud/stones.md) · 16 findings
- [Two separate gates before the weapon number](weapon_hud/eligibility.md) · 6 findings
- [What the 21 entries at the old digit candidate do](weapon_hud/rows.md) · 10 findings
- [A signed decimal in the weapon panel](weapon_hud/numbers.md) · 8 findings
- [From the short decimal buffer to a text request](weapon_hud/strings.md) · 8 findings

### From a sharpness change to seven stock tracks

Trace the tier through seven animations and three small icons. Separate the shifted row, the five windows and the timed cue.

- [From sharpness to a running animation](sharpness_hud/tiers.md) · 5 findings
- [The five weapon windows](sharpness_hud/windows.md) · 6 findings
- [A timer can be armed without inserting a sound](sharpness_hud/cue.md) · 3 findings

### The selected ammo counter and its alternatives

Follow an inventory slot to the count handoff, and compare the symbol, indicators and other text receivers.

- [Following 35 and 99 through the ammo widget](ammo_hud/count.md) · 14 findings
- [A visible item can have no decimal quantity](ammo_hud/symbols.md) · 7 findings
- [How the panel obtains a two-word eligibility mask](ammo_hud/mask.md) · 12 findings
- [Which indicator does the row enable](ammo_hud/gate.md) · 4 findings
- [Two more formatting paths near the weapon control](ammo_hud/labels.md) · 8 findings

### Taking an item from a shared grid

Use the regional cell bank and both masks. Compare room with held quantity, then check whether the local actor actually received the item.

- [The 40-cell item selector behind an old number candidate](item_grid/selection.md) · 11 findings
- [Address a cell and check both masks](item_grid/masks.md) · 11 findings
- [Room for an item and quantity already held](item_grid/quantity.md) · 9 findings
- [When selecting a cell changes the pouch](item_grid/transfer.md) · 4 findings
- [Grid handles, coordinates and icon colors](item_grid/icons.md) · 15 findings

### From a selected row to an item label

Separate panel admission, row search, adjacent icons and the first quantity that reaches the text receiver.

- [From a panel rule to a moving item strip](item_bar/routing.md) · 9 findings
- [The row count and the neighbor search can disagree](item_bar/neighbors.md) · 3 findings
- [Which number would the item bar submit?](item_bar/quantity.md) · 1 finding

### HUD animation clocks, binding and property writes

Trace the sampled position and source key to a typed destination. A pending stamp alone can overstate a property change.

- [The position read now and the one used next](timelines/clock.md) · 7 findings
- [Choose a set of targets](timelines/targets.md) · 11 findings
- [Evaluate one track](timelines/evaluation.md) · 6 findings
- [Where the value lands](timelines/channels.md) · 19 findings
- [Compare every direct track](timelines/population.md) · 2 findings

### Damage numbers in the plugin

Trace the label and its queue position through the selected screen projection. The last stage here is a software operation on controlled buffers.

- [What a damage number stores](digits/labels.md) · 27 findings
- [How numbers occupy the command builder](digits/batches.md) · 24 findings
- [From the upper HUD callback to a logical position](digits/projection.md) · 12 findings
- [When the plugin draws into a CPU buffer](digits/software.md) · 10 findings

### Native text records and draw requests

Check a record before comparing text spans. Then follow its state bindings, capacity and submission order.

- [Build and inspect one HUD record](drawing/records.md) · 19 findings
- [Why two characters can cost one span or several](drawing/spans.md) · 22 findings
- [Identify the state a packet actually references](drawing/bindings.md) · 22 findings
- [Check entry capacity and sorting](drawing/ordering.md) · 10 findings

### Projection slots and screen coordinates

Verify the selected camera and constants before comparing projected coordinates. Keep the sampled screen and eye explicit.

- [Which view gets a turn?](projections/slots.md) · 12 findings
- [Decode a camera update past the initial matrix](projections/constants.md) · 12 findings
- [Keep projected damage in the camera's coordinate system](projections/coordinates.md) · 20 findings

### Equipment preview, lens units and overlay lifetime

Check the menu, actor and camera as different owners. Identify the angle conversion and test a refused clear before interpreting a dark overlay.

- [Why a larger box can still lack a preview](preview/box.md) · 14 findings
- [Camera distance and hunter rotation](preview/view.md) · 25 findings
- [Check the angle unit at the call boundary](preview/lens.md) · 9 findings
- [Check whether the overlay was actually cleared](preview/fade.md) · 28 findings

### Descriptor tables, construction and retirement

Check the range before translating a pointer. Follow the descriptor kind, name entry, allocation and actual retirement path before reusing an inline binding.

- [Test the complete interval before translating](registry/bounds.md) · 6 findings
- [Which registration entries have a separate lifetime?](registry/manager.md) · 21 findings
- [Retained inputs and derived binding data](registry/states.md) · 34 findings
- [Three different name and descriptor operations](registry/checks.md) · 7 findings

### Texture memory, file reads and display surfaces

Trace a file to a measured byte request, installed child and staging queue. Keep the original height, rounded descriptor, effective backing address and displayed output separate.

- [Match TEX level lengths to the native reader](textures/files.md) · 13 findings
- [Count bytes before reading a texture pointer](textures/storage.md) · 49 findings
- [Follow a memory request through the two candidate pools](textures/heaps.md) · 12 findings
- [Distinguish a mapped pointer from an enqueued transfer](textures/transfers.md) · 23 findings
- [Check the height used for the allocation](textures/surfaces.md) · 35 findings
- [A published graphics owner can still be incomplete](textures/system.md) · 23 findings

### Rendering commands and cache identity

Compare the pointers and occupied words before interpreting a command buffer. A repeated input can leave a payload unchanged or bypass the entire call.

- [Read cursor positions in words](packets/start.md) · 11 findings
- [Separate pointer reuse from payload selection](packets/sources.md) · 24 findings
- [Follow one unit through the packet](packets/units.md) · 13 findings
- [Which part of the terminal command changed?](packets/tail.md) · 16 findings

### Material color selectors and overrides

Check which copy receives a change, how the next selector is decoded and when a later write can replace the value.

- [Decode the second program pass](combiner/selectors.md) · 13 findings
- [Check the two copies made during program refresh](combiner/overrides.md) · 22 findings

### Service initialization and frame timing

Use the current service pointer and the observed step at the consumer. A configured rate alone cannot establish elapsed game time.

- [Locate the clock inside the main service](timing/main-service.md) · 15 findings
- [Which step did the overlay see?](timing/frame-step.md) · 30 findings

## Original study lists

These lists keep the original study titles and links. See [the third phase](../../docs/phase3-migration.md) for changes since the [original migration](../../docs/research-migration.md).

## Guard Points and Charge Blade timing

- [AED recovery animation and Guard Point feasibility](guard/aed-recovery.md) · 46 findings
- [Charged Double Slash GP](guard/charged-double-slash.md) · 21 findings
- [Fast Morph Slash GP](guard/fast-morph.md) · 19 findings
- [Native guard window, contact and recoil](guard/guard-contact.md) · 39 findings
- [Red-shield phial burst, hitboxes and damage](guard/phial-burst.md) · 50 findings
- [Regional release qualification and ABI](guard/regional-and-abi.md) · 13 findings

## Valor and Hybrid Charge Blade

- [Hunter Arts: command paths, rewards and hit ownership](valor/arts.md) · 17 findings
- [Steps, guard reaction and Valor Sheathe](valor/defense.md) · 32 findings
- [Discharge, charged shield and hit records](valor/discharge.md) · 40 findings
- [Native dispatch and command selection](valor/dispatch.md) · 25 findings
- [Motion conversion, sound and effect lifecycles](valor/presentation.md) · 22 findings
- [Regional qualification, loader profiles and official v1.2.8 package records](valor/regional.md) · 23 findings

## Weapon Honing Life

- [Event processing, damage submissions and HP writers](life/damage.md) · 34 findings
- [Native Life selector, chance and recovery](life/native.md) · 44 findings
- [Charge Blade phial identity and Life admission](life/phials.md) · 29 findings
- [Native Life effect, custom glow and calling boundaries](life/presentation.md) · 29 findings
- [Life modification history and regional integration](life/versions.md) · 28 findings
- [Gunlance, ammunition and weapon coverage](life/weapons.md) · 26 findings

## Circular Guard Point effect

- [GP-opening audio and native playback](ring/audio.md) · 32 findings
- [Integration, failure boundaries and performance](ring/integration.md) · 17 findings
- [Particle generator ownership, scale and age](ring/lifecycle.md) · 29 findings
- [Material, texture, UV and sort inputs](ring/materials.md) · 24 findings
- [Rounded shield formation, attachment and orientation](ring/orientation.md) · 33 findings
- [Draw submissions, display and brightness studies](ring/presentation.md) · 28 findings
- [GP-window identity and native request dispatch](ring/request.md) · 49 findings
- [EFL, EAN and native model resources](ring/resources.md) · 25 findings
- [Video evidence, time and visual comparisons](ring/video.md) · 5 findings

## Quality of life from Q1 to Q25

- [Foundation, native UI, map and climate (Q1–Q8)](qol/01-foundation-map-climate.md) · 51 findings
- [Gathering, carving and tool admission (Q9)](qol/02-gathering.md) · 97 findings
- [Item combination, Wystones and moving items (Q10, Q11, Q15)](qol/03-item-flow.md) · 97 findings
- [Sharpening and sharpness HUD (Q1, Q2, Q12, Q13, Q17)](qol/04-sharpness.md) · 63 findings
- [Quest board, intro videos, large-monster targeting and rewards (Q14, Q16, Q20, Q21)](qol/05-quest-ui-target-rewards.md) · 68 findings
- [Directional cancel and small-monster departure (Q18, Q19)](qol/06-actions-monster-departure.md) · 79 findings
- [Expanded native Guild Quests (Q22, integrated v1.2.8)](qol/07-guild-quests.md) · 87 findings
- [Q23 · Hunter item storage and the merchant counter](qol/08-item-storage.md) · 50 findings
- [Q24 · Hunter equipment and workshop selection](qol/09-gear-storage.md) · 53 findings
- [Q25 · Equipment sets 41 through 120](qol/10-equipment-sets.md) · 20 findings

## Layered equipment and character editing

- [Equipment records, tables and model selection](appearance/equipment.md) · 70 findings
- [Moving item identity and equipment growth](appearance/identity.md) · 30 findings
- [Native Item Box, camera and hunter editing](appearance/menus.md) · 60 findings
- [Model, sex, pigment and sound readers](appearance/models.md) · 22 findings
- [Appearance sets, native equipment presets and persistence](appearance/outfits.md) · 70 findings
- [Native keyboard, Pinyin and regional language support](appearance/text.md) · 56 findings
- [Investigation chronology and evidence limits](appearance/validation.md) · 4 findings
- [A shared catalog picker, relic glow and linked sets](appearance/linked-sets.md) · 8 findings

## Terrain Editor and Flattened Terrain

- [Editor and reproducible terrain authoring](maps/authoring.md) · 15 findings
- [Resource structures and collision queries](maps/formats.md) · 67 findings
- [Ground, steps, walls and crossings](maps/geometry.md) · 35 findings
- [Scene shading and material corrections](maps/lighting.md) · 15 findings
- [Room travel and actor placement](maps/placements.md) · 76 findings
- [Regional routing and quest lifecycle](maps/runtime.md) · 32 findings

## Damage calculation, native CRO and 3GX

- [Native damage arithmetic and actual HP loss](damage/damage-arithmetic.md) · 55 findings
- [Native CRO damage display: progression and unresolved renderer entry](damage/native-cro.md) · 74 findings
- [P7 performance, address qualification and release validation](damage/p7-validation.md) · 13 findings
- [CTRPF/3GX drawing, projection and native resource lifetimes](damage/plugin-rendering.md) · 60 findings
- [Hit-record identity, hitzone and damage source recognition](damage/source-recognition.md) · 97 findings

## Native HUD and text rendering

- [Immutable backing and delayed pose consumption](renderer/animation-bank.md) · 13 findings
- [Bounded command consumption and output records](renderer/consumer-packets.md) · 39 findings
- [Glyph construction, input format and shader boundaries](renderer/glyph-shader.md) · 24 findings
- [Native text preparation and render ownership](renderer/hud-ownership.md) · 43 findings
- [Render producer, storage and native entry lists](renderer/producer-consumer.md) · 57 findings
- [From admission to the first stable displayed number](renderer/visible-numbers.md) · 18 findings

## Native display startup and ownership

- [Native timing, selected construction and cold CPU composition](recovery/cold-composition.md) · 31 findings
- [EV1233 live material and generation qualification](recovery/material-and-generation.md) · 19 findings
- [Retained animation memory and command-cache evolution](recovery/memory-and-cache.md) · 18 findings
- [Final native scheduling and renderer setup frontier](recovery/native-scheduling-frontier.md) · 26 findings
- [When two valid records have the same epoch](recovery/owner-lifetime.md) · 7 findings
- [Ownership, cold input completion and the startup dependency](recovery/ownership-and-startup.md) · 28 findings
- [Private CPU submission and the external-consumer distinction](recovery/submission-and-consumption.md) · 13 findings

## Drawing cost, reuse and retirement

- [GX decoder cost and the first visible draw](performance/gx-cost.md) · 23 findings
- [Host-side performance attribution and later regression controls](performance/host.md) · 33 findings
- [Deferred queue binding and shared resource coverage](performance/queue.md) · 42 findings
- [Repeated-use stability, retained poses, and retirement](performance/retirement.md) · 27 findings

## Monster behavior and AI

- [Large-monster interaction experiments and independent Duel policies](monsters/aggro-experiments.md) · 23 findings
- [Hit direction, health mutation and reaction boundaries](monsters/combat-hp.md) · 26 findings
- [Ecology, area decisions and native travel](monsters/ecology-departure.md) · 31 findings
- [Monster ownership, identity and lifecycle](monsters/objects-lifecycle.md) · 29 findings
- [Script resources, schedulers and accepted actions](monsters/scripts-actions.md) · 30 findings
- [Small monsters, native exits and retirement](monsters/small-monsters.md) · 21 findings
- [Candidate quantities, target descriptors and caller provenance](monsters/target-selection.md) · 40 findings

## Shared Adapter and plugin architecture

- [Audio initialization, lifetime and performance research](adapter/audio-performance.md) · 11 findings
- [Shared Adapter, hook ownership and ARM replay](adapter/hooks.md) · 13 findings
- [Game identity and regional correspondence](adapter/identity.md) · 11 findings
- [CTRPluginFramework, 3GX loading and hardware boundaries](adapter/loader.md) · 10 findings
- [Native framework and CRO experiments](adapter/native-framework.md) · 19 findings

## Single screen and high resolution

- [Regional presentation and contextual input](display/controls.md) · 19 findings
- [Menus, transitions and native page lifetimes](display/menus.md) · 52 findings
- [Native display, map and target ownership](display/native.md) · 42 findings
- [Camera geometry, allocation boundaries and field sharpness](display/projection.md) · 25 findings
- [Candidate status and reproducible evidence](display/status.md) · 4 findings
- [Resource identity, texture ingress and HD sampling](display/textures.md) · 21 findings
- [Font atlas and localized interface](display/type.md) · 18 findings

## Resource formats and conversion

- [LMT animation banks and MSS sound schedules](resources/animation.md) · 9 findings
- [ARC containers and localized resource selection](resources/archives.md) · 13 findings
- [LYT record layout and shared atlas authoring](resources/layouts.md) · 13 findings
- [Native messages, locale identity and catalog transport](resources/localization.md) · 13 findings
- [W14 command, hit and parameter tables](resources/native-tables.md) · 15 findings

## Function identification and verification

- [ABI and arithmetic boundaries](methods/contracts.md) · 22 findings
- [Entry and object-root provenance](methods/entry-provenance.md) · 17 findings
- [Two numbering systems and one wrong digest](methods/identity-recheck.md) · 2 findings
- [From inventory to candidate](methods/inventory.md) · 15 findings
- [Short leaves and adjacent entries](methods/short-leaf.md) · 20 findings
