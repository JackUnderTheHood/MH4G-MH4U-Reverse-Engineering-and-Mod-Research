# Monster ownership, decisions and retirement

A monster's slot, actor, state, target, script and renderer can change at different times. Track the owner and capture point with each value. The ordinary [lifetime study](../research/monsters/objects-lifecycle.md) explains slot reuse, construction and removal. The [legacy cards](layouts.tsv) keep the earlier unproved parts of each aggregate layout.

## From a roster to a decision

| Base or transition | What to look up | Evidence and limits |
| --- | --- | --- |
| Manager to actor | The 32 pointer slots begin at +0x18. Live count is +0x98. | IF002–003, IF016 and [QNF007](../research/quests/state.md). Check a nonnegative index below 32. A reused slot proves no continuity. |
| Actor to state | Dereference actor +0xE28. Recheck active byte +0x140, phase +0x143, area +0x14C, selector +0x1C0, index +0x1C2 and constructor key +0x1C4 on that state. | IF005, IF011–018 and QF313–318. The secondary byte at +0x1C1 remains open. A single inactive byte cannot distinguish capture, death and retirement. |
| Actor to partner work | Follow the separate pointer at actor +0x8D88. Within that allocation use +0x50 for the Seltas family, +0 for Queens. | [PTF021–022](../research/partners/pairs.md) correct the original base. Read [the paired notification checks](../research/partners/actions.md) before interpreting a stored pointer. |
| Target candidates | The primary and secondary quantities at +0x330 and +0x340 have four and two lanes. Their masks are at +0x290 and +0x292. | [Candidate and descriptor study](../research/monsters/target-selection.md), IF031–042. Timer names are provisional. A successful candidate calculation does not establish the final target. |
| Descriptor to geometry | Compare +0x278 through +0x280 with the selected target registry and the vector used by the action. | IF046–054. [Aggro counterexamples](../research/monsters/aggro-experiments.md) include a vector matching another monster while the attack remained hunter-directed. |
| Program and action | Program table +0xB04, normal cursor +0xB08 and alternate cursor +0xBC0. Accepted group and ID occupy +0x1CA and +0x1CB. | [Program ownership](../research/monsters/scripts-actions.md), IF072–093 and [EMC file bounds](../research/file-types/world.md). Separate a requested action from an accepted action and a resulting contact. |

When investigating chained actions, retain the previous group and ID, pending tuple, script position and the next accepted pair. A script row alone cannot establish the probability of an action under the live state. Keep candidate quantities, raw thresholds, selection weights and elapsed time in separate columns.

## Contact and damage

Start on the [collision lists](../research/guard/phial-burst.md). The active shape, receiving shape, body part and resolved hitzone have different bases. See GF080–093 for the two list heads, links, flags and result strength. The [hit-recognition study](../research/damage/source-recognition.md) follows a selected hitzone row to the current resolver frame. It is unsafe to cache that stack pointer as a permanent part table.

- [HP and interaction](../research/monsters/combat-hp.md) covers state +0x3E8, upper limit +0x3EC, protected minimum factor +0x3F8, the contribution ledger at +0x4B4 and reaction code +0x426. See IF102–120. The exact meaning of reaction flags +0x420 remains open.
- [Damage arithmetic](../research/damage/damage-arithmetic.md) distinguishes contributions, adjusted values and the final HP path. A damage number, a status tick and a hit reaction can each arrive without proving another. DF137–140 describe separate poison observations.
- For a part break or stagger claim, require a particular part, the matching accumulator and threshold comparison, the reset or transition and its consumer. Neither a weak hitzone nor the raw reaction code establishes that chain. Keep general per-species break thresholds open where the evidence ends.

## Spawn, movement and disappearance

[Quest group selection](../research/quests/intro.md) and [actor placements](../research/maps/placements.md) follow a numbered quest from its backing member through ordinary large groups, small phases and weighted invasions. The actor's runtime position is a later observation. An assigned packet, publication to a roster, active state and first motion are separate checkpoints.

For a departure read the request, transition, reason and destination at state +0x1F1 through +0x1F4. Compare the request word and the selected route before attributing a change of area. The [ecology study](../research/monsters/ecology-departure.md) lists the shared reason paths, occupancy and age tests. The area and gate meanings can carry different grades in the earlier model and in a narrowly tested mod. Check QF326–337 beside IF126–147.

For [small monster retreat](../research/monsters/small-monsters.md), inspect both large and small residents. Preserve genuine crossings, pack exceptions and native escape animation. A hit can leave a stale transition flag. Check action progress and the original script cursor, then distinguish blocked movement, a hard reaction and actual termination. See [QoL actions](../research/qol/06-actions-monster-departure.md). A local recovery policy cannot be used to infer the game's normal AI policy.

At removal, log +0x7984 and +0x798A and revalidate the roster. Abandon old references on replacement. A living scripted exit and an HP write to zero are different observations. Only label capture or death with a separate causal witness.
