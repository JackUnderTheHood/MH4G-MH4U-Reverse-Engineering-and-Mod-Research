# Gathering, carving and tool admission (Q9)

## Native dispatch and timing

The JPN native gathering handler starts at 0x00B3F3D8. Its internal selector dispatches through a bounded ten-entry jump table at 0x00B3F4DC. Selection values are route indices within that handler, and the full action word elsewhere includes group/action/variant values. The static path validates early observations of gathering, mining, catching and carving. (QS084)

| Selector | Motion ID | Native call |
| --- | ---: | --- |
| 0, 6, 9 | 517 | 0x00AF1CE0 from 0x00B3F530 |
| 2 | 527 | 0x00AF54B4 from 0x00B3F60C |
| 3 | 530 | 0x00AF54B4 from 0x00B3F64C |
| 4 | 531 | 0x00AF1CE0 from 0x00B3F69C |

The maintained classification distinguishes the following action words and reward families. (QS022–QS024)

| Family | Full action word(s) | Point type | Repeat |
| --- | --- | --- | --- |
| Standing ordinary | 0x004D0000 | 0x00 | Yes |
| Crouched ordinary | 0x004E0001 | 0x00 | Yes |
| Mining | 0x00510000, 0x00510001 | 0x02, 0x1D | Yes |
| Bug catching | 0x00520000, 0x00520001 | 0x03, 0x1B | Yes |
| Standing carving | 0x00530000 | 0x01 | Yes |
| Crouched carving | 0x00540001 | 0x01 | Yes |
| Cannonball pickup | 0x00940000, 0x00950001 | 0x12 | Single |
| Melynx stash | 0x00960000, 0x00960001 | 0x06 | Eligible pending contents |
| Combat drop | Native family path | 0x1C | Single |

The rate hook at 0x00AFD8BC uses the live body motion rate (+0x39C) when the local full action word matches a gathering or cannon pickup. It doubles the valid finite floating-point rate through the saved VFP single register. The native work countdown at +0x38 needs separate treatment. The crouched ordinary/carve, mine, catch and stash paths use time-based delays. The adapter halves the native delay for those cases and the cannon pickup (40 to 20 in the modeled native case). A shared animation speed change alone previously let rewards miss the correct phase.

The current code retains a positive deadline in phase one and verifies award eligibility in the native phase-two/world gate. The world gate consumes the deadline only after admission. If a deadline would expire at the last animation frame, one more native update can attempt the reward. Repeated rejection takes the normal finish route. This preserves one native award per valid action and avoids a synthetic item grant. (QS024, QS028)

## Input and owner lifetime

A held button does not by itself authorize another action. Q9 observes input generation and native selection, checks completion and reward, and then offers a repeat. The active owner contains player, body and work; an epoch changes on handoff. Reentrant input frames and contradictory stack/owner/generation values cancel the mod session. The adapter clears future offers on release while leaving ongoing native transactions in control. A target contains manager, node, payload, serial, region and type, validated anew for consumption. (QS021–QS023)

The game reads held input at body +0x3A8. Native standing idle action is zero. Crouched idle can be 1 or 0x00180001. The alternate native R+A combo routes use 0x00000A00 or 0x000E0A01. Normal held A and native combo inputs each maintain their own gate. An earlier held-A snapshot established that a logical request was absent in an observed idle state, but did not show the precise frame at which the native request disappeared. The later replay model supports native rule re-admission rather than per-frame forcing of action IDs, animation cursor or input latches.

The JPN point pool root is 0x00F9953C. Valid nodes are aligned elements of a 128-element array beginning at manager +0x1C with stride 0x94.

| Relative to node | Width | Interpretation |
| --- | --- | --- |
| +0x04 | u8 | Occupied |
| +0x28 | u32 | Native payload pointer/value |
| +0x2C | u16 | Serial |
| +0x2F | u8 | Area |
| +0x30 | u16 | Remaining uses, or stash sentinel |
| +0x54 | u8 | Point type |

The work +0x5A4 selected payload and body +0x09 area are checked against the node. A native award attaches to an action and its validated selection. When a pool callback invalidates a selected point, the repeat award restriction is retained even if the action is still running. The hooks cover manager reset/replacement/detach, node removal, reward node and result, native rule entry/next/return, input begin/sample/end and cycle start/normal/interrupted completion. (QS023)

## Tool-free permission

Native tool requirements and tool consumption were separate problems. Ordinary gathering and carving have no tool grant. Mining routes use point types 0x02/0x1D and bug catching 0x03/0x1B. Native route confirmation, selected family and point identity precede a per-action grant. Missing → Pending → Active → Retired is the maintained lifecycle. Eligibility can promote Pending to Active only for the same generation, family and region. A consumption bypass requires the Active grant. A release of A after action start does not retire the grant early. (QS022, QS023, QS085)

Historical CRO experiments discovered a premature retirement error. Native common initialization and the family initialization each incremented body +0x05, so the owned post-motion boundary was phase 2. The phase 1 prototype had falsely denied the intended tool action. Its scoped repair changed the two immediate phase compares while keeping the published layout. 44 positive and negative final ARM tests passed, but that experiment did not fix the red-cross prompt or establish visible tool behavior. The latter prompt had its own HUD owner. Broad item usability overrides were rejected. (QS027)

The consumption and completion front-chain used native callers 0x00B3FB9C/0x00AF97A8 while some resource and inventory callees were modeled. A valid active virtual tool bypass skipped the tool consumption spy; native tools, unrelated families, changed owner or region and retired actions did not receive it. The final prompt and inventory operand adapters are distinct from the native tool use and reward transaction. (QS085)

## Negative results that shaped the implementation

- A bounded repeat candidate suffered a reported map-load crash. The retained report attributes a confirmed cleanup defect in the query epilogue addressed by a subsequent offline candidate. The user supplied no full RAM dump, so the exact failure mechanism of that live crash was not established. (QS086)
- Another candidate passed the first quest, then continuous gathering/carving and tool-free admission failed on the second. The second live root was absent from the capture. Offline reproduction showed that retained consumed intent and retired grants could reject a fresh player without setting a fault. The earlier retirement procedure cleared only part of the session, leaving stale token/action identities. The corrected design uses native handoff boundaries and validates a clean old owner before starting a new session. The observed failure need not have been solely due to address replacement. (QS026)
- Early raw searches found motion-like integers in consecutive data and packed regions. They were rejected as executable routing evidence. The confirmed handler, its jump table and animation call sites were located instead. (QS084)
- A countdown correction in the three-region 1.1.3 releases repaired missing reward timing and the crouched FE rule. The player reported double speed, held-A repeat, pickup messages and pouch increases in each region. (QS001, QS020)

## Special points and items

The saved v1.1.7 and v1.1.8 audits accounted for unusual node types using actual native dispatch paths. The JPN scan found 2,180 fixed or positive-weight records in 38 point resources: 1,388 ordinary, 537 mining, 241 catching and 14 cannonball entries. Five tutorial reward mappings remained unresolved. (QS003, QS025)

- Dah'ren Mohran back mining uses five regular type-0x1D nodes from native constructor path 0x0081457C. Basarios variants use back mineral points through 0x007E8A20 and 0x007E8AD8. Zinogre variants use type 0x1B through 0x008410E0.
- Dalamadur and Shah Dalamadur meteor minerals use 0x00C69758 and give a single native item 0x02AF before exhaustion in the modeled runs. The temporary carve descriptor through 0x00757020 follows remaining native uses.
- Meteor Chunk, crystal ore, herbivore and wyvern eggs, Powderstone and Gargwa egg drops enter a carry action that stops repeat. The native player carry predicate is 0x005CE9C8. The Dunes Night Meteor Chunk and ordinary carry behavior were user-confirmed.
- Everwood excavated equipment had linked offline repeat evidence. The player lacked that map for the scheduled JPN sample. Fishing has native action 0x5B and a separate award path via 0x00B42EA0/0x00B433A0. Siege device operation remains outside repeat gathering.

Melynx theft and stash are separate transactions. Theft at 0x00865A88 transfers a pouch item to a cat. Native transfer to the world stash occurs through 0x00868DB0 or 0x0086724C and marks world +0xD741. Five entries at world +0xD742 use a four-byte item/count stride. Search at 0x00687160 settles the pending batch. The Q9 predicate requires this pending state and a valid item quantity before repeating a search. Six of eight modeled selector indices returned the three stolen items, one gave an Insect Husk and one gave nothing. The stable JPN capture demonstrated the native Insect Husk fallback at 0x0068720C and a held-A stop after the pending entries cleared. The original stolen-item return and fresh pending-batch continuation were still unobserved in gameplay. (QS003, QS023)

## Release checks and fault isolation

The Q9 1.1.8 branch placed exclusive guard failures behind a feature-local startup decision. All 45 one-at-a-time preimage mismatches per region withheld the 41 exclusive Q9 hooks while 53 non-Q9 hooks stayed available. A deliberate fault in the shared action setter withheld dependent features. Clean startup admitted 94 historical feature hooks. Two Melynx attachment refusals and another clean restart were exercised in fixtures. Player-operated Japanese A/B diagnostics reproduced global refusal in 1.1.7 and the Q9-only refusal in 1.1.8. Replays included 231 gathering, 12 stash and 45 startup cases per region.

USA and EUR 1.1.7 held-A, R+A and stash play checks were user-accepted. Japanese 1.1.8 additionally covered startup isolation, back mining and the single-use Dalamadur meteor. Later Western 1.1.8 startup/point regressions are offline evidence. The original intermittent R+A report lacked a matching capture. No physical-console Q9 result is established. (QS003, QS020, QS025)
