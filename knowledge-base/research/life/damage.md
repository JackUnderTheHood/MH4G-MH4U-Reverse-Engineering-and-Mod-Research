# Event processing, damage submissions and HP writers

## Common resolver and individual source instances

The [contact study](../contacts/roster.md) separates two passes. The first builds shape lists at `0x00BDA4A8`. The second pairs events and targets at `0x00BDA990`. One monster pair reaches `0x00BD42B4`, which can call `0x00BCFBEC` for a contact. At the latter entry the second argument becomes event register r4, and the third becomes target actor r7. The resolved player owner is retained in r6. The resolver performs the native eligibility, random draw, HP recovery, presentation and cooldown stages within that shared context. (LS010, LS011, LS012, LS046)

The 60-case attack-object factory at `0x0064A2A8` stores the selected type as object byte `+0xFE`. Its type-2 constructor at `0x00C38F28` copies the subtype argument into byte `+0xFD`. The type-2 wrapper `0x0064B038` preserves the producer-supplied subtype in the constructor parameters. These fields describe the source object pointed to by the collision event. An event used downstream may refer to a different class than an upstream factory object that produced it. (LS010, LS026)

The player constructor `0x00B568F8` builds two inline event records of size 0x98, starting at `player+0xA5F8`. In the first record, event `+0x90` aliases player `+0xA688`, and event `+0x94` aliases player `+0xA68C`. The accepted-contact writes at `0x00BCFD68` and `0x00BCFD6C` retain the target pointer and set the event flag respectively. Event `+0x8C` holds an adjacent source-related member in this path. (LS011)

An earlier proportional-heal design tried polling the first embedded hit flag. A miss left the flag and target zero. A physical contact set them even during native Life cooldown. Tested GP-only phial contacts and Gunlance shells left the first record inactive. The same accepted-event fields can occur in objects other than the first player record. The retained flag has no damage magnitude, and several hits can coalesce into one observation if the consumer does not clear it between events. Thus the shared resolver's resolved amount and explicit source attribution provide a substantially stronger lifesteal boundary. (LS011, LS012)

## Event fields and resolution channels

The verified event-construction path `0x009947E0 → 0x00992CE4 → 0x00B58DC8` uses a data record with a 40-byte stride for the investigated type-3 family. The constructor copies channel fields into the collision event; user-facing attack identity needs additional source and producer evidence. (LS015)

| Data record field | Event field | Bounded role |
| --- | --- | --- |
| `+0x04` halfword | `+0x38` | Main/physical base |
| `+0x0C` word | `+0x3C` | Control/damage flags |
| `+0x10/+0x14` words | `+0x40/+0x44` | Element selection and accompanying data |
| `+0x18` byte | `+0x48` | Secondary/element strength |
| `+0x1A` halfword | `+0x4A` | Damage/status category |

In the resolver, event `+0x40` selects elemental component lookups through `0x00BD6BA4`. The selected components are scaled by the event's elemental strength and runtime target context. Physical and elemental results have separate intermediate values in s17 and s18. The bounded combining path around `0x00BD1630..0x00BD1678` produces a signed integer, retained in the resolver local often identified as `[sp+0x24]`. It is a useful observation boundary for the recovery calculation. Motion power, visible contact count and this signed integer are independent measurements. (LS015, LS016, LS017, LS066)

The Life decision reuses the integer local. A controlled ordinary Charge Blade slash established final damage 15 and native Life argument 23. A temporary Life-only 7.5% formula gave three hunter HP when a separate clean axe slash reduced monster HP by 51. Modifying the shared earlier damage coefficient would have affected other damage calculations, so the recovery arithmetic was isolated instead. (LS009, LS054)

## Submission, accumulation and commit

| Native stage | JPN v1.2 | Scope |
| --- | --- | --- |
| Resolver | `0x00BCFBEC` | Event, source, target and signed amount context |
| Accumulator entry | `0x00919598` | Receives target, mode, selector, signed amount and stack argument |
| Mode-0 helper | `0x0090C25C` | Accumulates values beginning at target-internal `+0x298` |
| Later target update | `0x00925128` | Current HP writer at target-internal `+0x3E8` |
| Native hunter recovery | `0x00B5418C` | Adds positive argument and clamps at hunter maximum |

The four bounded native accumulator calls at `0x00BD16D0`, `0x00BD1700`, `0x00BD1814` and `0x00BD1858` pass the signed resolved amount in r3. The accumulator's JPN prologue saves r4–r10 and LR. Complete mode semantics remain partial, and the independently verified Western accumulator entries have no complete function extent catalog. A separate later HP read/add/store block around `0x00925148` belongs to the target HP-update stage. A logger at the accumulator records submissions; it cannot alone prove their source, one-to-one final HP commits, or a specific visual effect. (LS016, LS066, LS067)

The auxiliary `0x00919D0C` category-0x10 route updates a halfword under target-internal `+0x4B0`. It is separate from the current-HP writer. An early Element GP question arose from a zero physical result followed by other status/effect calls. The trace subsequently showed a zero integer submitted to the accumulator, with no HP delta. That conclusion was limited to the captured packet. It left room for a distinct Element GP packet with positive resolved elemental damage, subsequently identified as subtype E0. (LS015, LS016, LS018)

## Distinguishing rejection from absence of damage

For ordinary Gunlance shells and the investigated defensive phials, the native event mask may be zero even though the event reaches the shared final-damage context. In two separately bounded diagnostic controls, bypassing the mask rejection and forcing the success outcome caused native recovery presentation and its cooldown to activate for a shell and for an isolated GP phial. The type-2 subtype exclusion remained intact. This proved shared-context convergence and refuted the earlier assumption that a tested GP phial belonged to a denied type-2 subtype 1E. The production policy later excludes defensive GP packets deliberately. (LS010, LS012, LS061)

### Observation methods and failure controls

The historical source-class logger recorded vtable, type, subtype, event mask, signed amount and target. A subsequent accumulator logger recorded the raw channel fields and hunter HP before each submission, allowing predicted healing to be reconciled with the next hunter-before value. An exact target filter removed unrelated targets, but by itself could retain an outside source damaging that target. The Element SAED study explicitly encountered that contamination. Logging source identity independently from target identity is essential. (LS019–LS025, LS060)

A six-record saturated buffer could only establish that at least six calls took place. Expanded diagnostic logs used an unsaturated total, preserved bounded record slots, and checked native prologue/continuation readback. A debugger auto-continue attempt stopped before the first pending accumulator call; it was withdrawn in favor of manual pause with a behavior-preserving guest logger. Early VFP capture mistakes were corrected before treating the floating channel values as authoritative. Temporary logger changes were restored before production packaging. (LS017, LS019, LS060, LS061, LS069)
