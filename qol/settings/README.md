# Menu controls and saved settings

## Open the right menu

| Package | Controls |
| --- | --- |
| Stand-alone QoL and original P7 | Hold **L + R**, then press **SELECT**. Use the D-pad to choose an entry, **A** to switch it on or off and **B** to go back. Release the buttons and use the same shortcut to close the menu. |
| Modernized | Open **START → Mod → QoL**. Press **A** to select or toggle, **B** to return and left or right to turn the page. Life is on the main Mod menu. Guard Points have their own folder. |
| Valor Meadow, Feedback test.7 and 1.2.8 | Use **START → Mod → QoL**. Find **R3 Target Cycle** at the bottom of page 2 and **Send All to Item Box** on page 3. |

In Azahar, bind the button you want to use for **R3** to **Debug**. Pressing the mapped button changes the target. **L** still turns the camera. **Send All to Item Box** moves what fits from the current reward page. Excess items stay on the page. See [how the controls work](../features/README.md).

## What is on each page?

The table follows the [English menu text](labels.json). The same file records Japanese, Simplified Chinese, French, German, Italian and Spanish. Modernized has 15 QoL options. Valor adds two, for 17.

| Page | Options in order |
| --- | --- |
| 1 | Full sharpness + ∞ Whetstone · Roll to cancel sharpening · Always show map · Autotracker + Capture Guru · Cold protection · Heat protection · Hold A to gather without tools · Combination success 100% |
| 2 | Wystone: Drive Duration 5 min · Advanced quests always listed · START skips quest intro video · Use items while moving · Rise sharpness gauge · SAED to AED (Down + X) · Small monsters retreat · **R3 Target Cycle** (Valor only) |
| 3 | **Send All to Item Box** (Valor only) |

The early Valor Q20/Q21 test.3 used the shorter label **Send All to Box**. Version 1.2.7 names the Item Box explicitly. Flattened Terrain has its own entry outside the QoL list.

## What gets saved?

Supported features start on when the plugin first recognizes them in the selected stand-alone builds from 1.1.3 onward, Modernized and Valor. A choice you set to OFF normally stays off. Some early Q10 and Q11 tests started off. The migration rules below explain how the plugin handles older settings.

If a setting says ON but a feature is unavailable, check the title, game update and [other patches](../../docs/compatibility.md). The plugin checks the original instructions before it changes them. A failure in the Shared Adapter can affect several features. Later builds check gathering-specific hooks separately, so a conflict there can leave the other switches available.

- Modernized shows `HeadTransmog` (bit 21) as a fixed status. [Layered equipment](../../equipment/layered-equipment/README.md) is active once it starts successfully. Appearance records have their own file.
- [Damage numbers](../../combat/damage-display/plugin-3gx/README.md) use bit 18 in P7 and bit 22 in Modernized and Valor. The size and weight settings last for one session.
- [Life](../../equipment/honing-life/README.md), [Guard Points](../../weapons/charge-blade/README.md) and QoL share the switch file. Valor style and some Arts and effect controls have their own rules.

## For developers

Q numbers describe the history of a feature. A **bit** is its position in the saved settings. For example, Q20 uses bit 23 and Q21 uses bit 24. Several Q stages added no switch at all. The [switch table](switches.json) records the names, positions and order for each build.

Stand-alone Japanese 1.1.13 knows bits 0–20, including the older aliases at 7 and 13. Valor Recovery test.12 Q20/Q21 test.3 added bits 23 and 24. RegionalFix 1.2.6 test.2 also defines `FlattenedTerrain` at bit 25.

For 1.2.8, Q22 adds a fixed status row. The [Guild Quest file](../../knowledge-base/research/extensions/guild-editor.md) and [appearance banks](../../knowledge-base/research/extensions/appearance-banks.md) are separate from the switch journal. Bits 30 and 31 carry Valor and Hybrid. The [linked startup study](../../knowledge-base/research/launch/menu.md) tests what happens when only one bit is known or both are enabled. Both situations select ordinary play. The preview reports this choice separately and keeps the recorded masks intact.

## Settings record

The file is `/luma/plugins/<title-id>/MH4GMods-switches.bin`. Keep a separate backup for each title. The plugin alternates between two 20-byte slots. Each slot has five unsigned 32-bit words in little-endian order.

| Offset | Field |
| --- | --- |
| 0 | Magic `0x314c4f51` |
| 4 | Revision counter |
| 8 | Known bit mask |
| 12 | Enabled bit mask |
| 16 | FNV-1a checksum of the first 16 bytes |

The reader checks the magic number and checksum. Every enabled feature must also appear in the known mask. If both slots are valid, it chooses the newer revision using a signed difference that handles the counter wrapping around.

On each change, the plugin saves to the other slot. If the write stops halfway, the previous complete slot remains available. On startup, the plugin turns on requested features whose hooks are ready.

## Migration rules

- Bit 4 and historical bit 13 were separate full-sharpening and spare-whetstone settings. The combined option writes both. Either older setting being OFF keeps the combined choice off.
- Bit 6 and historical bit 7 were separate Psychic/Autotracker and Capture Guru settings. The combined option writes both and honors either legacy OFF. Always show map remains independent in bit 5.
- Modernized and Valor treat the exact known mask `0x0007ffff` (bits 0–18) as P7. They move Damage from bit 18 to bit 22 and reuse bit 18 for SharpnessHud. **QoL 1.1.10 can have the same mask.** The file alone cannot tell the two apart. Identify the original build before converting a copy.
- P7, Modernized and Valor optionally import missing shared bits 0–14 and the prior standalone damage bit 15 from `MH4GMods-v1.1.4-switches.bin`. P7 sends the old damage preference to bit 18. Modernized and Valor use bit 22. The modern QoL meaning of bit 15 remains AdvancedQuests. The legacy file is read separately and only fills previously unknown destinations.
- Q20/Q21 test.3 recognizes a record whose low 30 known bits are exactly `0x00ffffff` as a pre-pair record. It clears known bit 23 before setting new defaults, so the initial TargetCycle is ON. A later explicit OFF in a record that knows both 23 and 24 remains OFF. This is independent of the ordinary unknown-bit default.

## Preview an upgrade without saving

The [offline reader](codec.py) uses Python's standard library. Set `$Copy` to a backup of the current switch file and `$OlderCopy` to an older v1.1.4 backup. If you have no older file, omit `--legacy` and its path. Choose the destination build in the [profile list](switches.json). All 18 regional build names work. The version 1.2.8 profiles also report a style. The tool prints a preview without writing to the file or starting any game hooks.

```powershell
python -B qol/settings/codec.py $Copy --profile p7-usa --legacy $OlderCopy
python -B qol/settings/codec.py $Copy --profile meadow-usa --legacy $OlderCopy
python -B qol/settings/codec.py $Copy --profile r2v128-usa --legacy $OlderCopy
```

The [source tests](../../tests/test_cross_project_ownership.py) compare each named bit with the selected native header in all three regions. The [record tests](../../tests/test_qol_settings.py) preserve explicit OFF choices, including a prior damage preference through the P7 to Modernized or Valor transition.
