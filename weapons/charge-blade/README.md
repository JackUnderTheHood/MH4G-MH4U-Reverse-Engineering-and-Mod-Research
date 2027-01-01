# Charge Blade

A **Guard Point (GP)** is a brief chance to block a hit during a move. The shield has to meet the attack while that window is open. With a red shield, a successful block can also trigger a phial burst. A ring means a window opened. It does not tell you whether a hit landed or a burst dealt damage.

## Which version should I use?

| I want to… | Choose |
| --- | --- |
| Block during fast sword-to-axe morphs | [Fast Morph v4](fast-morph-gp/README.md) for Azahar. |
| Also block when I start charging from a standstill | [Combined v1](charged-double-slash-gp/README.md) for Azahar. It includes Fast Morph v4. |
| Use switches for each GP and its effects, or charge after another sword move | A [3GX package](shared/README.md) with the later GP code. Some combo routes still need gameplay tests. |
| Play Valor or Hybrid | [Valor Charge Blade](valor/README.md) in the [terrain pack](../../integrations/valor-flattened-terrain/README.md). |

Use one package. The [compatibility guide](../../docs/compatibility.md) explains why the patches overlap.

## Find the research

| Question | Start here | Implementation or check |
| --- | --- | --- |
| Which morph transition has a guard window, and when does red shield matter? | [Fast Morph Slash GP v4](fast-morph-gp/README.md) | [Historical source](fast-morph-gp/src/ips/) · [native mechanisms](research/native-mechanics.md) |
| Why can entry from an ordinary sword attack differ from charging at rest? | [Charged Double Slash GP, historically Double Charge Slash GP](charged-double-slash-gp/README.md) | [Historical source](charged-double-slash-gp/src/ips/) · [later combo observations](research/charge-combos-and-presentation.md) |
| How do attack state, guard result, motion, shield, recoil and phial submission relate? | [Research index](research/README.md) · [failed experiments](research/history-and-failures.md) | [Bounded execution checks](../../tests/test_guard_research.py) · [knowledge cards](../../knowledge-base/topics/charge-blade.md) |
| Where do ring and audio requests originate? | [Shared GP](shared/README.md) | [Opening detector](shared/include/gp_opening_detector.hpp) · [effect implementation](shared/src/gp_circular_effect.cpp) |
| How do Valor and Hybrid alter the action paths? | [Controls](valor/README.md) · [combat](valor/research/combat.md) | [Valor source](valor/src/) · [private generators](valor/tools/README.md) · [release history](valor/research/history.md) |
| What else consumes the same events? | [Q18 Down + X](../../qol/src/q18_directional_control.inc) · [Life](../../equipment/honing-life/README.md) · [damage sources](../../combat/damage-display/shared/README.md) | [Shared Adapter](../../shared/adapters/README.md) · [Valor and terrain](../../integrations/valor-flattened-terrain/README.md) |

## Original releases and later changes

The [v4.0.0 release](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/releases/tag/v4.0.0) offers Fast Morph v4 and Combined v1 for each region. The [older v3.0.0 release](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/releases/tag/v3.0.0) tried a different way to identify each move. See the [addresses, checksums and test results](research/regional-releases.md). The [AED recovery experiment](research/history-and-failures.md) uses one of the same JPN instructions and some of the same space.

The [3GX code](shared/src/) checks how the player entered a charge. For example, the JPN game uses `0x00340400` when standing still and `0x000A0400` after the first sword slash. The release action `0x00220400` alone cannot tell you that a guard window opened. Check the [combo evidence](research/charge-combos-and-presentation.md), [module catalog](../../catalog/modules.json) and [source selector](../../tools/stage.py) before changing the rules.

## Reproduce and extend

Run these commands from the repository root. They build all six IPS packages in temporary storage, check one JPN package choice and list which builds use the shared GP code.

```powershell
python -B tools/gp.py
python -B tools/impact.py --region jpn --select combined
python -B tools/impact.py --component cb-gp-shared
```

[Build inputs and exact ZIP checks](../../docs/rebuilding.md) · [Compatibility](../../docs/compatibility.md) · [Change and rollback exercise](../../docs/updates.md) · [Release checklist](../../docs/release-process.md)
