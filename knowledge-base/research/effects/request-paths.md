# Status requests, rooms and EFL names

The [condition timers](../ailments/requests.md) can produce requests 1002, 1003, 1004, 1006 and 1011. J12-05404 takes a context, request and selector in R0, R1 and R2. Check which actor owns the context before resolving a name.

| Owner kind | Follow from context +4 | Read |
| --- | --- | --- |
| 1 | Actor +0xE30 | Hunter body +9 |
| 2 | Actor +0xE28 | Monster state +0x14C |
| 3 | Actor +0xE28 | State +0x27 |

A value of 255 bypasses the room comparison. Other tested bytes must equal the [whole session area word](../projectiles/area.md). With session area one, the synthetic sweep compares zero, one and 255 under three owner kinds, eight keys and three selector inputs. The special conditional action for 1003 is disabled for this test.

## Separate request identity from file contents

J12-05404 finds the row in the first resource bank through J12-05460. Some branches supply constant group and variant values. The synthetic controls give all five IDs the same category, group and variant in their rows. They still reach the following five names. The effective original files also agree with these choices.

| Request | Category / group / variant | Translated slot | EFL stem | Matching MEF files per edition |
| ---: | --- | ---: | --- | ---: |
| 1002 | 1 / 8 / 0 | 94 | `qe008_000` | 110 |
| 1003 | 1 / 8 / 2 | 96 | `qe008_002` | 110 |
| 1004 | 0 / 0 / 1 | 1 | `cm000_001` | 110 |
| 1006 | 1 / 8 / 10 | 104 | `qe008_010` | 109 |
| 1011 | 1 / 8 / 8 | 102 | `qe008_008` | 2 |

J12-05400 checks the group and J12-05403 translates the variant. Walk the ordered pairs until the next start exceeds the key or a start of −1 ends the list. Add the distance from the preceding start to its base and keep the low halfword. Check the Boolean result. **An output can be written in a gap and still fail.** Group eight of category one accepts variants 0–26 and 40 in the full byte sweep. Variant 40 maps to slot 121. The tested category-zero group accepts 0–4.

J12-21462 turns the bank and slot into a typed name and forwards it through resource manager virtual +0x38. The four `qe` names occur in `core_event.arc` and `core_quest.arc`. The `cm` name occurs in `core_common.arc`. Nine Japanese matches and 45 matches in each Western edition reduce to five distinct contents. Key 1011 occurs in the actor archives for 65 and 66.

The [initial request test](../../tools/effect_probes.py) records the typed name and returns no resource. This boundary is useful for isolating an incorrect row or table lookup. Particle creation and visibility need separate checks. See MXF040–045 and [the GP request case](../ring/request.md).
