# Q19 in the joint v1.2.8 plugin

Use the [route list](../../formats/retreat-routes.tsv) for the exact selector. Match the command key against the **requested** row of [the stock member list](../../formats/enemy-keys.tsv). Numbers in the route list are decimal. A blank program means the direct path. Program zero is valid. The movement pair packs the group in the low byte and the action ID in the high byte. The table describes plugin choices. Stock command bytes stay outside this repository.

## Start and finish

A living eligible large actor in the hunter's room can trigger pressure even with the alert and target fields clear. The [older preview](../monsters/small-monsters.md) used a narrower condition. Keep matching leader exceptions for the five small selectors in the route list. Two copies of the same leader still qualify for the exception. Another large actor can change the result.

1. For 13 selectors the plugin checks a program, entry and first command before requesting native script selection. The three stock titles pass all 13 checks. The other 16 selectors go straight to an action. A wrong first command also tests the fallback path. A direct action is still a native action request.
2. Selector 62 samples the mode-four area resolver, restoring both scratch bytes. A local result tests a separate action and the completion gate. A linked actor in 73 through 76 is protected. Selector 109 can already be in the later burrow action, group seven ID seventeen. Restarting the first action would interrupt it.
3. The retirement callback tracks a living owner with the same state, key, selector and origin. A matched actor may already be off map. A different concrete area or a kill fails the tested guard. The next eligible spawn check can clear a matching state-four wait after the last source of room pressure leaves. A changed key, selector, area, state or publication byte prevents that write.
4. Reacquire the actor at publication. A new matching publication into a previously empty slot clears the old attempt and retirement identity. Reset also clears the manager and attempt bank. The [native release test](retirement.md) explains why address equality is weak evidence.

## Recovery after a hit or an obstruction

| Observation | Response in the linked tests |
| --- | --- |
| Hard reaction with an owned transition | Remember the destination. Once the reaction ends, a stale request can return to the local or area script. |
| Another reason, a running command, protected target, active motion or a complete portal tuple | Leave the live departure alone. |
| Terrain response at a recognized selector and action | Record the interruption. For a real area goal, resume through the area script. |
| Both destination bytes are 254 and the selector is 56, 57 or 64 | A local terrain interruption can consume the restart budget. Restart the first time. On the second, request a terminal action. Selector 64 also refreshes the target position. |
| Terminal action refused | Retry only at an eligible boundary after a change. The guarded second rejection can reach the native retirement marker. |

The test covers 35 selector and action combinations, each against a concrete room and the off-map sentinel. It adds 84 negative controls including neighboring IDs. Type eight movement is normally protected. A stale movement target needs the local recovery conditions, a changed program and a matching saved origin. A hard hit does not count as a failed terminal request.

## Reproduce the evidence

Run the [linked policy tests](../../tools/retreat_policy.py) with a private directory containing the exact four linked ELFs in [the receipts](../../regional/packages-128.tsv). Supply both stock inputs to check the three command sets as well. The optional flag names match [the command reader](../../tools/enemy_scripts.py).

```text
python -B knowledge-base/tools/retreat_policy.py LINKED --config CONFIG --titles TITLES
```

The [per-profile totals](../../regional/retreat-policy.json) count ARM callbacks, including repeated steps on one actor. The universal image runs under three title contexts. Each Luma profile uses its own image. XGF041 through XGF060 test the linked policy with synthetic rosters, memory and service results. The attempt layout is 32 rows of 20 bytes. Its progress byte at +0x0C distinguishes idle, script requested, native exit, local selector 62, retry, area retry and area script requested in that order.

No callback test here models geometry, advances native animation or measures device performance. Use the older observations with their own version labels. To settle a new case, follow one identity through its actual command, action, room, HP, marker, publication and slot clear. Keep an interrupted live crossing as a control.
