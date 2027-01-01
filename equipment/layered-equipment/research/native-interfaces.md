# How layered equipment uses the game's menus

For button controls, see [Apply a look](../README.md). The mod can change which model you see while the game keeps using the item you equipped for combat and saving.

## Hook and menu ownership

The pack includes appearance code in its 3GX plugin. In a universal plugin, the game region selects the correct code. Primary JPN sources include `menu.cpp`, `transmog_unified.cpp`, `transmog_sites.hpp`, `hooks.S`, `wardrobe.hpp`, `transmog_file.hpp`, `locale_routes.cpp` and `hunter_edit.hpp`. The western host keeps the corresponding implementation in `box.hpp`, `menu.cpp`, `equipment.inc`, `visual.inc`, `common.inc`, `bindings.inc`, `definitions.inc`, `install.hpp`, `wardrobe.hpp`, `catalog_reader.inc` and `hooks.S`.

The Shared Adapter checks the original instructions before installing the hooks. In JPN, the initializer checks the entire set first. Until installation finishes, the wrappers can run the original instructions with the feature inactive. START uses the pack's single menu. After successful initialization, the appearance row shows a fixed enabled status. If another feature needs the same instruction, both must use its registered handler.

The mod extends the existing Item Box menu. It finds the layout elements, verifies the item in the chosen slot and opens the catalog. When you try a look, the menu shows the selected model on the local hunter. Confirming applies it. Leaving the catalog restores the controls. If the model fails the checks, the old gear stays in place.

The Japanese lobby ARC contains `ui406` and `ui400`. The Western games use the same layout families in the active language folder. At home and in the halls the preview uses the game's camera. If a hall lacks the color palette, the [generator](../tools/README.md) copies the home pigment controls into `tm415` using private resources.

In later Modernized builds those extra groups last only as long as the hall scene. Keep the normal end of the shared lobby load intact. An earlier version kept resources for the wrong length of time and failed when the player entered the house on a 3DS.

## Target identification

Use the checksums below to identify the unmodified update program. Each program loads at `0x00100000`. To locate an instruction in the decompressed program, subtract that base from its virtual address. Field offsets in the next table are relative to their owning object. Check the original instructions in each region.

| Region | Title | SHA-256 of clean code |
| --- | --- | --- |
| JPN | `000400000011D700` | `eb2b6b9c4bc10d2c9ea5b00d05e87a6a5bbad4768298b17c6d24e8f50f6283d5` |
| USA | `0004000000126300` | `a6d5278c851b6a6695d28626ecb1b031cbaf59e7f92d0656ba0b5b509ecdfe3f` |
| EUR | `0004000000126100` | `4ffd2ebb8c7d212a8a33cd222ccc85e8e337db9ee1ea1467189899e485017722` |

| Native character field | JPN offset | USA/EUR offset |
| --- | --- | --- |
| Save selection slot | `+0x50` | `+0x50` |
| Character save block | `+0x58` | `+0x5c` |
| Sex byte | `+0x70` | `+0x74` |
| Equipped item indices | `+0x15c` | `+0x160` |
| First equipment box record | `+0x1796` | `+0x179a` |

Within the character block, the equipment indices and records start at `+0x104` and `+0x173e` in all three supported targets. We found the four-byte shift by following the Western initializer and equipment indexing. Copying the Japanese offsets directly would read different fields.

## Catalog and language handling

The Japanese Auto loader uses the game's original font and inspects its directory. Japanese uses two sheets and 7,484 glyphs. The supported Simplified Chinese translation has six sheets and 21,706 glyphs. The matching lobby and quest resources are selected for the session. If the resources are missing or incompatible, the game uses its normal menus. Japanese V1.2 independent resource dumps were unavailable during the historic Auto build, so its Japanese lobby and five quest-message streams came from base data.

The western loader reads the active native language context. Its five IDs are 1 English, 2 French, 3 Spanish, 4 German and 5 Italian. Both western releases use a 392-record font. The localized directories use `eng`, `fre`, `spa`, `ger` and `ita`. The original two regional code images contain the same verified equipment tables. Model eligibility and instruction sites are still validated separately for each title.

The original JPN catalog exposed 1,015 armor family rows and 2,783 selectable weapon appearances across fourteen weapon classes. The western catalog exposed 4,734 armor pieces in 994 rows and 2,740 weapon appearances, including 432 relics. Those counts refer to the pinned inputs. Empty, dummy and incompatible records are excluded. Catalog links and weapon model aliases are derived from the native tables. Each Western `TM5N` file holds 8,468 labels for one language. Five files give 42,340 entries per region. The game reads the active language.

The portable generator checks labels, glyph presence, layout keys, record sizes, and unmodified compressed ARC streams. Text metrics estimate advance from the private font. The linked UI must still be checked for actual rendered text, line fit and physical keyboard behavior in each language.

## Model, sound and multiplayer limits

- Choose armor for the same body part and sex or a weapon of the same class. The **donor** supplies the visible design. The code stores real definition IDs and calls the game's model selector where required.
- The mod checks the equipped item and the local hunter before substituting a model. It can also handle the title preview and the player's own Guild Card. In the field it checks who requested the model. It excludes special temporary loadouts and remote players.
- The game uses the real item for inventory, stats, actions, attacks, ammunition, decorations and saving. Applying a look changes the [appearance file](persistence.md). The pigment choice stays on the real item. The game's pigment controls determine which donor surfaces use it.
- In Feedback test.1 the local weapon sound lookup can follow the visible weapon. The code checks the actor, class, ID, slot and the caller that copied the record onto the stack. The return addresses are `0x308094` and `0x308154` for JPN, `0x30d2d4` and `0x30d394` for USA, and `0x30d2f8` and `0x30d3b8` for EUR.
- The game still selects armor sounds and can return zero. Listening tests are needed to confirm which sounds play. The mod leaves incoming and outgoing Guild Card data alone. Offline tests cannot establish what another player sees.

## Hunter editing

Choose **Edit Hunter** to open the game’s character editor the next time you load that slot. The JPN editor uses a transfer route, while the western editor uses its native creation-style route and returns to the existing character. The caller must preserve the original character identity and progress according to the title-specific implementation.

Feedback test.6 adds optional JPN button and touch routes at `0x00b621a4` and `0x00b62278`. Native compare and branch instructions are checked. Refused hooks leave the corresponding Japanese entry locked. All regions retain the existing name when no valid rename is confirmed. Changes to the actual hunter become permanent through normal game saving. A compatible name change in the appearance sidecar is published through the validated restore path.

When testing, work on a disposable copy of the save. Check slot, name, progress, actual equipment, appearance, own Guild Card, play time and money before saving.
