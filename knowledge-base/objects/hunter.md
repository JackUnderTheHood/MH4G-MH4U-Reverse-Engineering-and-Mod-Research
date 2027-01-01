# Player, work, motion and combat state

A hunter joins several objects. Start with a live actor, a local player check and a specific update. Keep the save equipment record separate from the work area used in combat. The [hunter fixtures](../research/hunters/body-and-skills.md) deliberately make a linked body disagree with the usual inline location.

## Find the right owner

1. Use the versioned player lookup from the relevant feature. The JPN active actor root in [moving items](../research/qol/03-item-flow.md) is 0x0106C3F4. It gives no portable manager array layout. J12-24319 distinguishes the local actor using a session mode, signed session index, body slot and kind. A current quest manager has a different purpose and [its own regional layout](../research/quests/state.md).
2. Read actor +0xE30 as a pointer to the body and +0xA29C as a pointer to work. A weapon feature can name that second view after the weapon. Reacquire both after actor replacement. Do not assume identical lifetime for a menu draft, saved equipment and the current loadout.
3. Verify the actor and selector before interpreting a field. Body +0x31 is a selector on some actor paths. An inventory kind at record +0 and active equipment kind at body +0x1C0 serve separate interfaces. See HSF021–031, QF047–048, QF155 and [equipment](equipment.md).

## Follow the action, then its result

| Question | Owner and first check | Where to continue |
| --- | --- | --- |
| Which action is active? | Actor +0x11A8 is a packed view. Body +0x370 aliases it **only** if the body is at actor +0xE38. Inspect group +0x371 and substate +0x372 in write order. | GF021–024, VF012, [Valor dispatch](../research/valor/dispatch.md) |
| Which motion is playing? | Primary layer at actor +0x240. Logical motion at layer +4, current, prior and end positions at +0x4C, +0x50, +0x54. The [motion replay](../research/motion/layers.md) identifies actor +0x28C as the advanced cursor and +0x290 as the prior one after an ordinary tick. | GF145–155, VF008–010, [motion recovery](../research/guard/aed-recovery.md) |
| Was the input accepted? | Body +0x3A4 bit 0x40, held bits +0x3A8, logical roll +0x3D4 bit 0x10 and stick value +0x3C4 at least 0x32 are distinct inputs. Include the resolved command and pending state. | QF049, QF160–162, VF013–015, [step and sheathe](../research/valor/defense.md) |
| Did a guard point take effect? | Work +0xF0 bit 0x10 admits a guard. Bit 0x2000 changes recoil. Inspect saved masks, guard tier, +0x4BF impact and the reaction consumer separately. | GF028–031, HSF017–018, [guard and use rate](../research/hunters/guard-and-item.md), [contact](../research/guard/guard-contact.md) |
| Was there damage or a reaction? | A matched contact, recoil branch, damage publication and HP write can disagree. Follow reaction state and the actual health consumer. | [Guard contact](../research/guard/guard-contact.md), [damage arithmetic](../research/damage/damage-arithmetic.md), [Life Honing](../research/life/damage.md) |
| Did the weapon state change? | Work +0x514 and +0x515 are loaded phials and capacity in the Charge Blade study. Keep work +0x60 shield timer separate from the body tier at +0x36E. | VF031–032, VF053–054, [discharge](../research/valor/discharge.md), [phial eligibility](../research/life/phials.md) |

A block request, an accepted guard, a burst and a visible effect each need their own witness. The [arts cases](../research/valor/arts.md) record how evasion and readiness interact with action state. A button edge alone cannot identify a roll, an art or a successful dodge.

## Numbers and flags that often collide

- **HP** uses body +0x34C and +0x34E. Current companion amount at +0x35C is separate. Body byte +0x371 equal to eight blocks the tested HP writer. Work +0x2F8 accumulates certain losses. A body list happens to start at the same displacement. See [HP, stamina and HUD](../research/hunters/gauges.md).
- **Stamina** uses body +0x354 and +0x358. The observed cap writer limits values to 150 through 900. The exact upper limit and an overshoot have different side effects at +0x364. Do not assign a wall-clock unit from those values.
- **Sharpness** uses work +0x293, +0x294 and +0x296. Distinguish the initial cap, the remaining amount, the endpoint lookup and the selected display tier. See the [endpoint tests](../research/layouts/sharpness.md) and [bar implementation](../research/qol/04-sharpness.md).
- **Effects and skills** include body key lists, separate tags and a qualifying query. Work +0x1F4 contains climate masks 0x200 and 0x400 and a separately tested loss policy bit. Work +0x1F8 has several consumers. Wystone types, levels, active times and cooldowns occupy separate lanes at +0x2C0 through +0x2D4. QF130 at +0x2D8 remains open. See [climate](../research/qol/01-foundation-map-climate.md), [items](../research/qol/03-item-flow.md) and HSF041–048.

The [field comparisons](../fields/views.tsv) state when evidence can be joined. Consult the [replay ledger](hunter-replay.tsv) and the individual studies for synthetic versus historical observations. No single combined C layout for all actor classes is established.
