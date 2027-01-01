# Model, sex, pigment and sound readers

Layered selection is limited to the player's own avatar and precise equipment read sites. A candidate can be previewed through a temporary donor record, or bound to an item by confirmation. The local card and title selection have distinct native snapshots. Field actors have owner checks and temporary quest equipment is excluded. A remote hunter or foreign card cannot be admitted merely by sharing a model ID. The local card data and native save continue to contain the real equipment. [AS013, AS016]

## Sex compatibility and reversible mapping

Integration.8 used the sex bit read by the native actor model path to filter visible catalog entries. Integration.16 solved a second problem: a profile keyed on sex could appear empty after a sex change and a subsequent confirmation could overwrite the original choices. The corrected reader qualified the save slot and 24-byte name while interpreting each saved armor donor against the current sex. It preserves compatible shared entries, mappings to an eligible opposite-sex counterpart, and a recorded incompatible choice that temporarily falls back to the base. [AS004, AS006]

The pairs were derived from model numbers, grade, variant, class, actual populated part and the unique corresponding family. They avoid assumptions about adjacency or translated names. The JPN scan found 3,985 shared entries, 788 restricted entries paired in 394 pairs, and ten with no counterpart. Head IDs 274 and 434 and relic heads 492 and 508 exemplify nonadjacent pairs. The two Sailor families are female-only examples. Western raw waist row 848 was additionally identified as unpaired during outfit conversion. [AS006, AS019]

During a deliberate native hunter edit, only compatible two-byte armor IDs in actual equipment and local card are mapped. The remainder of each native item record is retained. Unpaired equipped real armor can block the edit; unpaired stored armor and exclusive recorded donors persist. In v1.2.8 the same logic is extended to all forty outfits and forty equipment snapshots. [AS007, AS019]

## Material color versus model ID

Integration.25 corrected identity matching after native dye changes but the material result could still differ from the visible donor. Integration.26 showed that the game's material code separately asked whether the base armor had a model and which default color it used. A zero-model underlying item caused the native underwear color to be chosen. The original material function did not know about the visible donor. [AS009, AS010]

| JPN native function or intercepted site | Role |
| --- | --- |
| `0x002ee204` / `0x002ee230` | Sex-dependent model presence test for material selection |
| `0x002f38c4` / `0x002f3948` | Definition byte `+0x13` selects default palette entry |
| `0x00f38098` | Native default RGB table |
| `0x002ec964` / `0x002ec994` | Native swatch reading and projected Default RGB565 |
| `0x009e0ab0` | Original pigment write path |
| `0x00af372c` / `0x00aee8b0` | Native initialization/update and channel-3 material dispatch |

The handlers replay the native instructions with a validated visible model or default color only for the appropriate actor, record and caller. Manual color and cycling remain native. A native swatch can be quantized to RGB565, while the material path reads the original palette. Native masks decide which visible surfaces are colorable. [AS010]

The paired replay compared ordinary and zero-model bases to a native copy of the visible armor. With the zero-model base and custom dye it moved from synthetic underwear word `FF102030` to `FF7310D5`, matching the native visible control. Default material moved to `FFBE8293`; the displayed swatch calculation produced `FFBD8294` after round-trip conversion. There were 424 CPU receiver samples. A discarded development wrapper incorrectly used a scratch register instead of the original R3 record pointer; restoring the saved register fixed the test. Neither the sample nor the native color word measures displayed pixels. [AS010]

v1.2.8 adds a separate appearance pigment, retained by the donor binding in the private bank. Outfit recoloring only updates currently layered armor. Original native armor color and its behavior after clearing are independent. See [outfits.md](outfits.md). [AS018, AS019, AS023]

## Equipment audio

The audio selectors were separated from visual model reads. The weapon return sites admitted by Feedback were `0x00308094` and `0x00308154` in JPN, `0x0030d2d4` and `0x0030d394` in USA, and `0x0030d2f8` and `0x0030d3b8` in EUR. The code establishes the local actor, exact weapon class and ID, inventory slot and a caller that copied the record to its stack. Later correction uses the native quest owner, and the Western archive path follows the respective native weapon request. Special helmet voices follow the resolved appearance. Body-material sounds preserve the native model rules. [AS013, AS016]

Eldaora hammer is a concrete exception. Native model 062 has a primary sound archive numbered 061. The correction is limited to item 204 and its dedicated request. The visible model, secondary request, another donor, shared sounds and weapon statistics retain native processing. Native archives can also legitimately return zero. Archive scanning and separate dedicated requests avoid assuming every model number equals its audio bank. [AS016]

Across the official verification, the pinned JPN catalogs had 2,783 weapons and 8,768 armor lookups (both sexes); the Western catalogs had 2,740 and 8,670. Native scans examined 1,443 JPN sound archives and 1,414 per Western region. All 90 dedicated hammer tests matched, including nine intentionally missing-resource controls. The player reported the Ceadeus sound, special helmet voice and quiet armor in USA Azahar and subsequently reported the formerly silent hammer audible. The last report did not specify a platform. Offline comparisons establish sound selection data and modeled requests. Listening on the relevant device is a separate test. [AS016]
