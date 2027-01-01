# Valor Charge Blade

The [Valor and Flattened Terrain pack](../../../integrations/valor-flattened-terrain/README.md) brings moves inspired by MHXX to MH4G and MH4U. You can build a blue Valor gauge, keep the usual red-shield system with some Valor moves, or turn both styles off.

This guide covers **Meadow 1.2.7**. [Feedback test.7](research/history.md) is a later test build. The available play reports do not identify a test of these Valor controls in that exact build.

## Choose a style

Open **START → Mod → Charge Blade GP**. Both styles start off until you choose one. Turning one on switches the other off. The plugin saves the style for this game. An invalid or conflicting saved choice leaves both off.

| Choice | How to play |
| --- | --- |
| Both off | Use the usual Charge Blade moves. You can still choose [Guard Points](../shared/README.md), effects and QoL options separately. |
| **Valor Charge Blade** (`勇气盾斧`, `ブレイヴ盾斧`) | With your weapon drawn, use **Y** for Valor Sheathe. Build the blue gauge with qualifying hits and sheathe contacts. When it fills, you gain Valor steps, fast morphs and the ED II/III loop. |
| **Valor + 4U Hybrid Mode** (`勇气+4G混合模式`, `ブレイヴ+4G混合モード`) | Charge the shield normally. A red shield gives you the steps and ED II/III loop. The shield alternates between red and blue on screen. The game's red-shield timer still controls how long the moves last. |

## Controls

**ED** means Element Discharge. II and III are the second and third attacks. **AED** and **SAED** are the Amped and Super Amped Element Discharges. A **GP** is a brief chance to block during a move.

| Input | Full Valor | Hybrid with a red shield |
| --- | --- | --- |
| **Y** with weapon drawn | Tap to start and release Valor Sheathe. Hold to stay in the stance. | Sheathe normally. |
| Direction + **B** | Step while Valor is active. A sword step has a GP. An axe step does not. | The same steps while the red shield lasts. |
| **X** after a sword step | Rising slash. | A left or right step without a block gives a roundslash. After a small or medium block, press **X** again for a rising slash. Heavy recoil ends the step. |
| **X+A** or **R+A** after a sword step | Shield thrust or load phials, respectively. | Same. |
| **X** or **A** after an axe step | Axe attack without spending a phial, or ED I, respectively. | Same. |
| **A** after ED II or ED III | Press during the follow-up window to alternate between ED III and ED II. | The same loop while red shield lets you start the move. |
| **X+A** in axe form | Start a high-output attack when the game allows it. The result depends on charge and phials. | Usual high-output attack, also available from ED III. |
| **R+A**, then **A** in sword form | Load phials, then go to ED II while blue. | The shield must still be red when the game accepts **A**. If it expires first, you get ED I. |
| **R+X+A** during a supported jump with the weapon sheathed | Draw into an aerial morph, even while the gauge is filling. | Usual game controls. |

If a follow-up fails, check the [input timing](research/combat.md). The numbers there are animation clock units. The game can take an input update to recognize a button combination. Holding a button and pressing it just before the window opens can produce different results.

## Effects

Go to **START → Mod → Charge Blade Effects** for **GP circular effect**, **MHXX Charged Slash Glow**, **MHXX Phial Discharge Trails** and **Shield Spin Effect**. The last switch changes the visuals for SAED and Ripper Shield III. Ripper Shield can still block and hit with the spin effect off.

Feedback test.7 keeps the regular charge sound whether the extra glow is on or off. In full Valor, the Valor move handles its own charge event. See [guard and presentation](research/combat.md#guard-and-presentation).

## Hunter Arts

**START → Mod → Hunter Arts** turns the feature on or off. At the **Item Box**, choose up to three different Arts and set their controls. The style choice persists across restarts. The Art setup is for the current session.

| Control type | Buttons |
| --- | --- |
| 1 (default) | D-pad Up, Right, Down or Left. Up starts with Absolute Evasion and Right with Absolute Readiness. You can put Ripper Shield III on a free direction with a Charge Blade equipped. |
| 2 | **R+A+B**, **ZL**, **ZR** |
| 3 | **ZL+X**, **ZL+A**, **ZL+B** |

Choose type 2 or 3 if you use the D-pad for the camera. With type 1, the plugin reserves the D-pad during gameplay while Arts are on and at least one equipped Art is available. Leaving one direction empty does not restore camera control for that direction.

| Hunter Art | Cost | What it does |
| --- | ---: | --- |
| Absolute Evasion (`绝对回避`, `絶対回避`) | 250 | Dodge in a chosen direction and finish with the weapon sheathed. |
| Absolute Readiness (`绝对回避【临战】`, `絶対回避【臨戦】`) | 420 | Dodge and finish with the weapon drawn. Restore up to 10 sharpness. Supported ranged weapons use their own reload or coating rules. |
| Ripper Shield III (`盾锯Ⅲ`, `チェインソーサーⅢ`) | 640 | Guard with the spinning shield, hit up to six times and load phials from sword energy. Charge Blade only. |

## For developers

The 3GX plugin uses the game's Charge Blade controller, command tables, motions, equipment, hit and guard routines. It shares hooks through the [Shared Adapter](../../../shared/adapters/README.md). The [menu code](src/valor_menu.inc) saves the two style choices in bits 30 and 31 of the per-title settings record.

- [Source](src/) starts from Meadow JPN. The current ED III controller is in [ed_chain.inc](src/ed_chain.inc).
- [Variants](variants/) supply the changes for each region and Feedback. The [prototype](prototype/) preserves the earlier ED III and step code.
- [Local tools](tools/README.md) prepare the nine [private inputs](../../../catalog/local-inputs.json) for each build. Keep generated files outside the repository.
- [Combat research](research/combat.md) explains how each move works. [History](research/history.md) separates player reports from offline checks.

[Knowledge base](../../../knowledge-base/topics/charge-blade.md) · [Build and verification](../../../docs/rebuilding.md) · [Evidence status](../../../docs/migration-status.md)
