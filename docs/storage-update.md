# Hunter storage and Layered Equipment update

This Phase 3 addition follows the v1.3.0 component handoff from the Valor and Flattened Terrain project. [QoL](../qol/storage/README.md) owns the two hunter boxes, the shared journal and equipment sets. [Layered Equipment](../equipment/layered-equipment/linked-sets/README.md) owns the worn-item selector, materials, appearance and dyes. The older Modernized 1.3 release is a different product.

## Read the evidence

| Feature | Study | Case | New site evidence |
| --- | --- | --- | --- |
| Q23 | [Item storage and shop receipt](../knowledge-base/research/qol/08-item-storage.md) | case.item-storage | 41 item routes, three shared material paths and two load or save boundaries |
| Q24 | [Hunter equipment and workshop](../knowledge-base/research/qol/09-gear-storage.md) | case.gear-storage | 48 equipment and workshop routes, plus shared paths |
| Q25 | [Set paging and validation](../knowledge-base/research/qol/10-equipment-sets.md) | case.equipment-sets | 17 equipment set routes, plus shared paths |
| Appearance | [Catalog and visual projection](../knowledge-base/research/appearance/linked-sets.md) | case.linked-looks | One material gate and three weapon prechecks |

Each region has 111 distinct storage sites and four visual sites. Some records are tagged for more than one stage. These 115 hook findings plus 16 other findings account for the increase from 11,181 to 11,312. All four new cases remain partial. A local instruction or call site does not certify the purpose of the whole containing function.

The [source register](../catalog/imports-storage.json) and the two existing research series record the component owners. Fourteen source files were checked against the owner's indexes and separately pinned dependencies. Two additional private address resources supplied the site and call projections. Only scoped addresses and source references are carried here. The original instruction listings, mixed package inputs, build products and test files stay outside this candidate. No excluded branch or combined build is used to supply a new execution result.

## Reproduce

1. Run the [component checks](../qol/storage/README.md#reproduce-the-component-comparison). They reconstruct the storage source with a fixed digest. They check each region against its own callback-to-address digest, the older hook bank and the other new sites. They also reject a repeated reward adapter and a second menu insertion.
2. For the [synthetic ARM test](../qol/storage/replay.py), use an Arm GNU compiler with objcopy and nm, and Unicorn 2.1.4 in the active Python environment. Pass the path to the compiler directory as $arm and choose a new external output path as $scratch. The test uses no game image or save.

```powershell
python -B qol/storage/replay.py --arm-bin $arm --out $scratch
```

The 37 controls cover four unlock combinations, eight valid and eleven invalid pages, and fourteen set selections. The fixture takes the layouts, integrity functions, selectors and validators from the checked source. It supplies a synthetic character and session. Invalid pages include a duplicate or out-of-range position, incorrect revision, slot, native limit, changed contents and an occupied record in the native range. The test does not open a save, call a menu or exercise the full journal workflow.

3. To repeat the integration check, resolve each [clean r2v128 pilot](reproduce-128.md) with the approved private inputs in a new folder. Keep its original source and verification receipt intact. In a second scratch copy apply only the prepared comparison units to the source directory. Follow that region's build script through object compilation. Preserve the generated Japanese Pinyin data. Japan compiles main, menu, transmog_unified, qol and hooks. Western builds include menu and the appearance code through main and compile main, qol and hooks. Check the compiler dependency files and the assembly input against the generated sources.

All eleven translation units assembled or compiled. Their dependencies covered all six Japanese and ten files in each Western comparison. A second generation reproduced the checked input hashes. The comparison ends before linking. The reviewed historical profile has 276 Japanese and 273 US and European hook sites. The comparison would require 391, 388 and 388 respectively. A release needs corresponding hook storage, integration code, loader validation and memory measurements. No new packaged build, hardware test, game session, browser interaction, visual or live save validation is claimed here.
