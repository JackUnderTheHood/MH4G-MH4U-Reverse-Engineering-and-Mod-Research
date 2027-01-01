# Ancestral Steppe 08 · Meadow 0.12.8

These are public notes. To reproduce the original package, give `seal --readme` the original `README.md` from your private handoff. See [how to seal an export](../../README.md#historical-package-templates).

This handoff updates the lighting, normals and grass material of the flattened floor around the low jump. It retains the raised rear climb, side trails, waterfall, vista, small stock prop, location edits and native zone changes of Terrace 0.12.7.

## For the regional packager

Use the same region throughout. Read `mapping.json` and verify the parent hashes before applying the patch. From Terrace exactly one of the 45 original paths changes. The only edited ARC member is the scene MOD named `m01a08d`.

| Region | Title | Original RomFS key |
| --- | --- | --- |
| JPN | 000400000011D700 | data/m01a08.arc |
| USA | 0004000000126300 | loc/data/m01a08.arc |
| EUR | 0004000000126100 | loc/data/m01a08.arc |

* Each **Delta45** ZIP contains one replacement relative to Terrace. Each **Rollback** ZIP restores the single Terrace resource.
* **Complete45** is a full regional master, including the previously validated placements. Take the regional ARC through the established private terrain route. Refresh the resource identity table if the plugin uses it. Keep both existing VFT1 tables when integrating over the identical Terrace master. Check the other 44 source routes before reuse.
* No changes are required to gameplay hooks. Keep one shared R2 plugin, the terrain switch and the existing package layout. Do not deploy these original-path ZIPs over a switched build. That would also override the original room when terrain is off.
* The game still loads each room normally.

## Offline checks

Keep the sibling Terrace transfer folder available. Run `python -B verify.py` here with standard Python. The verifier checks the inventory, nine regional archives, the changed member, all 45 paths per region, exact rollback and oriented triangles including alpha at all three corners. The source model has 58 draws and 10,590 triangles. Both counts are unchanged. Splitting render corners at the outside boundary adds 94 vertex records and 4,704 uncompressed bytes. There are no position or collision edits.

For the source-facing preview and lighting measurements see `reports/meadow-0128/checks` in the Terrain Editor workspace. The previews come from a local software renderer. They do not reproduce the final game lighting, exposure or motion.

## In-game check

Enter a fresh solo quest with the terrain option enabled. In Area 08, look across the short jump toward the shaded passage, move across its left and right approaches and turn back toward the river. Watch for a dark diagonal line, a pale rectangular patch, texture shimmer or a change to the jump. Check the rear wall, both ends of the climb and the waterfall. Then disable the option before starting a new quest to check the original room.
