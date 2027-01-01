# From a physical contact to a selected column

Use the current [body row](body-setup.md). The resolver reads the active pointer from state +0x460 + 4 × zone. J12-15975 assumes that the index is valid. The controlled ninth read reaches adjacent memory. It does not prove a ninth zone.

## Identify the branch first

| Event +0x30 in the control | Additional input | Result |
| --- | --- | --- |
| 0 | Neutral factors | Unweighted power in this path |
| 1 | Ordinary shot | Row +2 |
| 0x8000 | Either tested value at +0x3C | Impact at +1 |
| 0x10000 | Mask 2 at +0x3C | Cut at +0 when set, impact otherwise |
| 0x20 | Hunter path with two weights | Higher adjusted physical product |
| 0x21 | Source class one | The tested weighted path remains active |

The source factor also has its own test. With emitter selector +0x10 equal to one, follow the source actor to state +0x3FC. Selector zero with flag 0x20 uses player state +0x380. The controlled neutral cases return one. Keep the selector separate from the source class at +0x66. The [observer](../damage/source-recognition.md) uses both.

## Three different comparisons

1. **Skill.** J12-21206 first subtracts fifteen from each raw physical value when the timer at state +0x7ABC is positive, flooring at zero. The larger weight selects the side eligible for J12-19716. A tie here offers impact. With skill 44 or 10, a value of at least 45 gains five.
2. **Product.** With mask 0x100 at +0x7904 and the tested condition at +0x53A or mask 32 at +0x7E80, apply the signed change reached through ETD +0x80 to both sides and floor at zero. Convert each percentage separately in single precision. Return the larger product in S0. A tie here writes zero for cut. A strictly larger impact product writes one. Only the output byte at R3 changes.
3. **Display.** The 1.2.8 observer can use that selected column, but reads the raw byte. It can also take the shot column directly. The display boundary of 45 therefore cannot establish a skill activation. A raw value of 59 can lose fifteen before the skill test and still produce a large ordinary label.

The weighted matrix covers 630 combinations. The [stock row survey](../../formats/enemy-damage.json) also puts every primary body row straight into the ordinary resolver. It keeps power at 100, uses a neutral multiplier and leaves the original row and its own zone in place. This bypasses earlier geometric rejection. Of 2,917 rows per title, 713 have shot values of at least 45. All 279 at exactly 45 contribute 45. In 1,695 rows the integer contribution falls below the byte. For instance, binary32 multiplication by 0.01 and then 100 can yield just under 46 and truncate to 45. Read a color from its actual input.

Two referenced cut bytes and three impact bytes exceed 100 per title. None of the shot samples or corresponding alternate rows does. The linked reader maps values above 100 to 255, its unknown marker. The native arithmetic and label size can therefore disagree even after selecting the right column. A real hit also needs an enabled body, matching geometry and the applicable form.

## Reproduce critical hits without guessing from color

J12-19942 writes signed affinity at +0x88, a seed halfword at +0x8A and flag 0x20000. In the controlled normal path the resolver clears +0x4C, skips zero affinity and uses the unsigned seed modulo 100. A roll below the absolute affinity gives marker two and factor 1.25 for positive affinity or marker one and factor 0.75 for negative affinity. Otherwise the marker stays zero.

A separate branch can use J12-19635. Follow actor +0xA29C. Check +0xA1F, bit 27 of +0x1F8, the index at +0xA20 and the ordered skill tests. With an adjustment of 45 and affinity 35, rolls 0–44 give marker one, 45–79 give marker two, and 80–99 give zero. The upper threshold uses a sixteen-bit unsigned sum. Source code seven or a zero adjustment selects the ordinary comparison on the studied path. A zero affinity skips both. Record all of these inputs before comparing with a captured result.

See IMF070–098, [hitzone_probes.py](../../tools/hitzone_probes.py), [resolver_probes.py](../../tools/resolver_probes.py) and [damage_policy.py](../../tools/damage_policy.py). Continue with [elements](elements.md) or [settlement](settlement.md).
