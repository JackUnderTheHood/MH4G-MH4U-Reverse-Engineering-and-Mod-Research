# Gunlance, ammunition and weapon coverage

## Native shelling eligibility and source-class correction

The native Life test used a physical thrust as a positive denominator control, five independently confirmed ordinary shells as a negative group, and a final physical thrust to confirm the counter remained live. The two thrusts each entered the random gate. The five shelling-only events did not. (LS010)

The class-nine player constructor is `0x00C988F4` in JPN. It installs `0x00E4F1C8`. Three producer sites at `0x00C9A9A8`, `0x00C9BCFC` and `0x00C9BE00` call the wrapper at `0x0064B528`, leading to `0x0064C364` and a type `0x11` request. The historical ordinary shell event had a zero mask. This is consistent with the early Life rejection in the tested group. (LS010)

**Correction to LF113 through LF115.** The [three-region factory check](../ordnance/dispatch.md) follows that request to `J12-22420`, JPN table `0x00E4D3F8`. The earlier `0x00C5C73C` and `0x00E4D698` instead belong to selector `0x17`. The [child contact](../ordnance/child.md) at `0x00C5C898` is reached from the conditional type `0x18` child. Its options can vary. These distinctions preserve the measured result and change which upstream entry to inspect.

The v5 whitelist compared the downstream source with the wrong table. A clean v5 shell exposed the mismatch. The final integer submission was 15, monster HP fell by 15 and hunter HP changed by zero. Its actual final source object had JPN vtable `0x00E4D158`, type 0x0B, subtype 00. This later source identity is the appropriate classifier input in the common damage context. The label type 0x11 describes the upstream factory stage. v6 corrected the final source comparison; two subsequent ordinary shells each dealt 15 and independently recovered one HP. (LS026, LS027)

## Gunlance move and shelling matrix

The tests below used cooldown-zero diagnostics to expose every positive contribution. They preserved the recovery add/clamp and included isolated source and target records. Where a physical strike accompanied a shell, both submission types are retained. (LS027–LS033)

| Shelling or move | Final type/subtype | Recorded damage | Total healing |
| --- | --- | --- | ---: |
| Normal ordinary | `0B/00` | 15 | 1 |
| Normal moving shell | `0B/00` | 15 | 1 |
| Normal charged shell | `0B/00` | 12 thrust, 17 shell | 2 |
| Normal Full Burst | `0B/04` | 35 downslam, five shells of 16 | 7 |
| Normal Wyvern's Fire | `0B/03` | Four pulses of 38 | 8 |
| Wide ordinary | `0B/01` | 33 | 2 |
| Long ordinary | `0B/02` | 23 | 1 |

The recorded shells all have the same corrected final source vtable. The observed common raw event `+0x48/+0x4A` pair for Normal stationary/moving/charged shells is different from the Full Burst or Wyvern's Fire pair. Different shelling types likewise have distinct values. These captures establish identity and damage variation while the resolved signed amount already combines relevant channels for healing. Full Burst damage totals 115, and Wyvern's Fire totals 152. The recovery totals are sums of individually truncated and minimum-one values. Applying the formula to the aggregate would produce different results. Full Wide and Long move-family cross products were not independently replayed. (LS027–LS033)

## Bowgun ammunition and penetration

One early static lead found a reflected `shell_type` field, a 39-entry mapping via `0x00B24194`, and reload-related fields. It belongs to an ammunition/reload producer context around `0x00C8BF58`; the name alone was insufficient to identify a Gunlance damage source. This distinction led to the later weapon case-9 anchor. (LS010)

The Light Bowgun repeat-fire test established that one trigger can cause many final submissions. In a cooldown-zero Pierce Lv2 sample, three rapid-fired projectiles each contributed four penetration ticks. The groups `(9,3,9,7)`, `(9,3,9,7)` and `(9,5,9,7)` sum to 86 damage. All 12 independently healed one HP. Every packet carried the same underlying type 02/subtype 04 even as upper transient packed bits varied. (LS034)

Freeze ammunition gave three independent submissions of 10 damage, each with underlying type 02/subtype 12. The total damage was 30 and recovery was three. Scope view can obscure the body effect, while native effect sound was audible in the Pierce diagnostic. The Freeze test deliberately avoided scope and the operator saw all three presentations. The report's stale endpoint arithmetic was corrected against the stored packet amounts and measured endpoints. (LS034, LS035)

With production settings, a subsequent Pierce Lv2 rapid-fire trigger produced 65 total damage and six hunter HP recovery, and the post-action sample caught the active private timer and all five body bindings. A second trigger gave 75 total damage and six hunter HP recovery; the operator saw the glow but the later paused capture occurred after expiry. This is evidence of working production recovery/presentation in the tested actions. Per-tick admission timing remains unspecified because the production sample did not retain the diagnostic packet log. (LS036)

## Ordinary direct-hit and low-damage coverage

The common direct-hit gate supplies a broad native eligibility route. It retains weapon class checks and event admission. The original constructor switch contains 15 indexed player cases, each with distinct vtable and case metadata. Their complete per-weapon behavior is beyond the available Life experiments. Direct Charge Blade physical hits and Gunlance thrusts served as clean controls. (LS006, LS010, LS054)

The earlier 7.5% prototype was wrong for sufficiently small hits because truncation could give zero. A single Dual Blades basic X action with exactly two contacts dealt 11 total damage and recovered two HP after the minimum-one clamp was introduced. Each individual hit was small enough that its unclamped recovery was zero. The 12-unit cooldown allowed both in that sample. The final positive-damage gate added later is crucial: a zero- or negative-damage submission must not be turned into one HP by the same minimum rule. (LS055, LS018)

| Weapon class | Saved Life-specific coverage |
| --- | --- |
| Great Sword | Native common-route inference, no dedicated controlled sample |
| Long Sword | Native common-route inference, no dedicated controlled sample |
| Sword and Shield | Native common-route inference, no dedicated controlled sample |
| Dual Blades | Direct low-damage two-contact recovery control |
| Hammer | Native common-route inference, no dedicated controlled sample |
| Hunting Horn | Native common-route inference, no dedicated controlled sample |
| Lance | Native common-route inference, no dedicated controlled sample |
| Gunlance | Direct thrust and extensive shelling matrix |
| Switch Axe | Native common-route inference, no dedicated controlled sample |
| Charge Blade | Direct hits, active Impact/Element families and tested guards |
| Insect Glaive | Native common-route inference; kinsect damage remains unqualified |
| Light Bowgun | Pierce Lv2 and Freeze rapid fire; production Pierce smoke |
| Heavy Bowgun | Native common-route inference; other shot variants remain unqualified |
| Bow | Native common-route inference, no dedicated controlled sample |

The generic path and shared recovery formula support direct eligible attacks across classes. Poison ticks, barrel bombs, blast status explosions, kinsect hits, other ammunition or auxiliary damage sources require their own event-source and admission evidence. An Impact ED-II trial with a simultaneous Blast proc was preserved as source-identity evidence only: two phial records were identified, and the combined monster damage total was unsuitable for computing the individual move's damage. (LS010, LS061)
