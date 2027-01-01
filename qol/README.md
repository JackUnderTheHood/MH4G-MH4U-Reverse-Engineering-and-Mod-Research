# Quality of life (QoL)

QoL covers everyday actions such as gathering, sharpening, tracking monsters and collecting quest rewards. **The features you see depend on the package and game region.** Check the [game ID and update](../docs/getting-started.md) if a menu option is missing.

| Package | Open the menu | What to expect |
| --- | --- | --- |
| Stand-alone Azahar QoL | **L + R + SELECT** | JPN 1.1.13 includes the later Q14–Q19 features. USA and EUR 1.1.8 stop at Q12. |
| [P7 with QoL 1.1.9](../combat/damage-display/plugin-3gx/README.md) | **L + R + SELECT** | Includes Q14–Q16 and damage numbers in all three regions. |
| [Modernized 1.2.1 / 1.3](../integrations/modernized/README.md) | **START → Mod → QoL** | 15 QoL options on two pages. Life and Guard Points have separate menu entries. |
| [Valor and Flattened Terrain 1.2.7](../integrations/valor-flattened-terrain/README.md) | **START → Mod → QoL** | 17 QoL options on three pages. Adds R3 Target Cycle and Send All to Item Box. |
| [Valor and Flattened Terrain 1.2.8](../docs/reproduce-128.md) | **START → Mod → QoL** | The 17 switches are joined by a fixed [Guild Quest status row](features/README.md#q22--expanded-guild-quests-fixed-status-in-128). |
| [Valor and Flattened Terrain 1.3.0 components](storage/README.md) | **START → Mod → QoL**, page 3 | Three more fixed rows show the two 30-page hunter boxes and 120 equipment sets. |

The [25 Q numbers](../knowledge-base/research/qol/stages.tsv) mark steps in development. Some changed only the internal code. A stage can add a fixed information row or share an earlier switch.

## Find a feature or a fix

- [What each option does](features/README.md) includes controls, examples, exceptions and the tests behind them.
- [Settings and menu order](settings/README.md) explains what carries over between versions.
- [Changes from other projects](ownership.md) shows which fixes belong to QoL, Life, damage display or another component.
- [Regional fixes](features/regional-fixes.md) explains why the game can show a map or health bar for the wrong character.
- [Feedback changes](features/feedback.md) covers sharpening, moving while using items, small monsters and the two Valor options.
- [Release history](research/releases.md) separates earlier gameplay reports from later offline checks.

## For developers

The [main source](src/) and [regional changes](variants/) preserve the code each pack actually used. Pick the matching region and profile in the [build guide](../docs/rebuilding.md). The [Shared Adapter](../shared/adapters/README.md) coordinates common hooks with [Life](../equipment/honing-life/README.md), [Charge Blade](../weapons/charge-blade/README.md) and other components.

Early CRO tests explain how the game works. The current plugins use CTRPF and 3GX. Check the results for the exact plugin before assuming that a feature works on a 3DS.

[Offline tests](research/README.md) · [Knowledge base](../knowledge-base/topics/native-infrastructure.md) · [Results by component](../docs/migration-status.md)
