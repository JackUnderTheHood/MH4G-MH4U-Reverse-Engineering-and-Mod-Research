# Regional fixes for maps, player actions and the HUD

A map can show monster markers on a blank background. A plugin can also read the HUD when it needs the hunter who is actually playing. The second problem can affect features even when the screen looks fine. The two problems have separate fixes.

| Game | Title ID | Update |
| --- | --- | --- |
| MH4G JPN | `000400000011D700` | 1.2 |
| MH4U USA | `0004000000126300` | 1.1 (1072) |
| MH4U EUR | `0004000000126100` | 1.1 (1040) |

## Why the background can disappear

The player reported markers with no upper map in EUR. On the lower screen, the background was missing on first entry and came back after leaving and returning.

1. **Valor 1.2.5 added a retry.** The game could remember a lookup even when a pair of background files or a layout was missing. A new callback retries the lookup. Offline ARM tests reproduced the problem and recovered all 207 late-loading cases across the three games. The HUD still draws the map and chooses texture coordinates. Tracking and capture use the gameplay state. We have no fresh confirmation of the original European screen after this change.
2. **Valor 1.2.6 kept the retry.** It added Japanese startup checks and support for more numbered font folders. **L + R + SELECT** opens a read-only diagnostic dialog in this version. Change settings under **START → Mod**. Two builds produced the same dispatcher. Tests checked 234 hooks per region, including which features stop when a check fails. Controller input, visible maps and third-party fonts still need in-game checks.
3. **MapFix test.1 supplied missing language files.** In the USA and EUR versions, stages 02, 04, 05, 15, 17 and 18 look for a language prefix on the archive name. Each needs five language versions per region. Stage 01 and individual room maps load differently. The Japanese archives already had the layouts. The 60 added files matched the original regional files. The plugin and all 220 other files stayed the same.

## Which hunter should the mod check?

RegionalFix test.2 distinguishes the pointer to the active hunter from the pointer used by the battle HUD. The two can disagree. Some earlier Western code could accept an old hunter or reject the current one because it checked the HUD. The Japanese code already used separate pointers.

| Root | JPN | USA/EUR |
| --- | --- | --- |
| Gameplay actor | `0x0106C3F4` | `0x0108BB8C` |
| Battle HUD | `0x01062ED4` | `0x0108260C` |

The [eight changed files in each Western version](../research/regional-fix-owner-roles.json) fall into three groups.

- **QoL** uses the active hunter for sharpening in `qol.cpp`, climate, gathering input and timing, tracking and capture. Gathering prompts and map drawing still use the HUD.
- **[Life](../../equipment/honing-life/src/life_honing.cpp)** checks whether that hunter can heal.
- **[Damage display](../../combat/damage-display/plugin-3gx/README.md)** checks the hunter in `hunter_barrels.inc` and `palico_damage.inc`.

Replacing the HUD address everywhere would also change valid drawing code. The [ownership guide](../ownership.md) links each source file. The Japanese intermediate build stayed byte-identical. In offline tests with matching, stale, blank, missing and replaced values, the Western features followed the Japanese rules. We do not yet know how often the pointers disagree in a running game.

RegionalFix test.2 kept the 277 RomFS files from MapFix test.1 and replaced the shared plugin. Two builds matched. The team checked 234 hooks per game, how the plugin handles mismatches and rejected hooks, 23 combat groups and 12 interface resources. These results apply to the 1.2.6 experiment. Meadow 1.2.7 has a [separate hook list](../../catalog/hooks.json).

| RegionalFix test.2 file | SHA-256 |
| --- | --- |
| Archive | `36c021f5aece88b772f3d86b9f2d5ef71c101cc6e466a5568ae7bc796beb4403` |
| Shared 3GX | `b89fa3da465ba41d5dabf747e54c13e7e5b2b16e6e2d18aed1f6428985a2dc23` |
| ELF | `88611a23b3f2b245b8c0c7fa37356e8ae86e55acd4e04b50ad1d40a326a33376` |

The original QoL project keeps `outputs/Valor-FT-v1.2.6-RegionalFix-test.2/audit/root_roles.json` and the eight files under `audit/<region>/source`. See also `work/V126R2/actor_roles.py`, `work/V126R2/root_roles.json` and that build's `README.md`.

## Verify MapFix resources

Set `$Titles` to the folder containing the USA and EUR base games and updates. Set `$work` as in the [build guide](../../docs/rebuilding.md). Run this command from the repository root.

```powershell
python -B qol/tools/route_maps.py --titles $Titles --out "$work\map-check"
```

The [collector](../tools/route_maps.py) checks 60 regional paths against the Azahar and Luma3DS layouts of Meadow and Feedback test.7. Once checked independently, the two regions share 30 distinct file hashes. Use `--collect "$work\map-check"` with `tools/kits.py` alongside the other private resources. The collector leaves your game files alone.
