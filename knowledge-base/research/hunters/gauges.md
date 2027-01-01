# Follow a hunter HP or stamina change into the HUD

Use the [body and work links](body-and-skills.md) first. These results concern the hunter. The monster contribution, final monster HP and a damage number have different owners.

## HP

J12-19885 takes an actor in R0 and a signed change in R1. Local eligibility and body byte +0x371 equal to 8 can block both signs. The three manager checks below block a **negative** change. Healing still works in the same synthetic state.

| Consumer | JPN offset | USA and EUR | Test |
| --- | --- | --- | --- |
| J12-13976 mode 0 | +0xAD22 | +0xAD24 | Byte in 3 through 7 |
| J12-13972 | +0xAD4C | +0xAD50 | Word equals 100 |
| J12-14012 first case | +0xAD4C and +0xAD20 | +0xAD50 and +0xAD20 | Code 1002 and signed count at least 15 |
| J12-14012 second case | +0xAD4C, +0xAD60, +0xDA5C | +0xAD50, +0xAD64, +0xE264 | Code 1450, bit 30 and a nonzero final byte |

The manager is the object passed to these predicates. J12-14012 reloads the global for the signed count. Mode 1 of J12-13976 accepts 3, 4 or 7. Mode 2 accepts 3 or 4 with a zero byte at JPN +0xD529 or Western +0xDD31. Mode 3 accepts 5 or 6. Mode 4 accepts 5. Modes 5 and 6 accept 4 through 7. Mode 7 failed. These codes have no inferred quest names.

1. On admission, add to the signed halfword at body +0x34C. The original program agrees with LF041. Narrow the sum to a signed halfword before evaluating the next conditions. The overflow control uses an exaggerated change of 32,767 solely to distinguish this ordering.
2. A result below 70 makes a call with a subobject at manager +0xDA18 in JPN or +0xE220 in USA and EUR. The handoff precedes the lower clamp. The replay intercepts the call, so its effects are open.
3. Clamp to zero and to the positive maximum at +0x34E. Raise +0x35C to the new HP if it was lower. Keep an already higher value. Its later decay is outside the test.
4. Reaching the maximum from below with key 0x77 or 0x0D submits event code 0x83 with variant 4 before the companion update. Starting at the maximum did not submit it.

There is also an earlier loss path. With key 0x25 or 0x24 and work bit 28 at +0x1F4 clear, a loss smaller than current HP can accumulate at work +0x2F8. Key 0x78 or 4 or the short-list value 0x2C also allowed an equal loss. A sum of 180 persists. At 181 the counter clears, +0x2F4 resets, +0x2F0 receives 5400 and variant 1 reaches the event service. The event constructor returns the supplied buffer in the fixture. The service checks the variant and actor then stops. These are call arguments, with no evidence here of event delivery or time units.

## Stamina

J12-19436 compares a float at body +0x354 to a signed integer threshold. It accepts equality. The [moving item path](../qol/03-item-flow.md) supplies 150 to the roll gate. That comparison alone spends nothing.

| Entry | Rule |
| --- | --- |
| J12-19523 | Add signed R1 to the cap at +0x358. Clamp to 150 through 900 and trim the current amount. Only a requested result **above** 900 stores 21600.0 at +0x364. |
| J12-19524 | Work +0x1F8 picks base cost 3 for bit 7, otherwise 2 for bit 6, otherwise 1. Halve for 0x6F or 0x110, halve for short-list 0x17 and multiply by 1.2 for 0x70. Tail into the scaled path. |
| J12-19525 | Clear R1 before the shared update. |
| J12-19526 | Use float S0 directly for nonzero R1. Otherwise multiply by actor +0x14. Apply to current stamina and clamp to zero through cap. |

Ineligible players and manager code 100 block the update and cap paths. Either positive work float at +0x220 or +0x838 blocks a debit. With work bit 28 at +0x1F4 set, the debit is halved for key 0x25 or quartered for 0x24. The first key wins with both present. The tests used a step of 2 and separately checked gains and losses. The secondary 21600 value remains in game units.

## Gauge transforms

J12-20083 takes a **pointer to** the actor pointer. Either nonpositive maximum suppresses all seven updates in the fixture. Read the node through the HUD link, then its transform at node +0x08. Each non-null marker at node +0x0C receives byte 3 at marker +0x12. Let S be stamina cap divided by 600 and H be maximum HP divided by 100, clamped to 0.7 through 1.5.

| HUD link | Transform field | Value |
| --- | --- | --- |
| +0x2A0 | +0x10 | -4 − 222 × S |
| +0x2A8 | +0x28 | S |
| +0x2B0 | +0x28 | current stamina / cap × S |
| +0x278 | +0x10 | -4 − 222 × H |
| +0x280 | +0x28 | H |
| +0x288 | +0x28 | companion HP / maximum HP × H |
| +0x290 | +0x28 | current HP / maximum HP × H |

The 45 gauge controls per build use different current and companion values. Synthetic nodes, null optional parents and two intercepted submission helpers isolate the CPU writes. A pane may still be hidden, replaced or drawn differently. No frame was rendered. See [HSF007–016 and HSF032–066](findings.tsv) and the [executable checks](../../tools/actor_probes.py).
