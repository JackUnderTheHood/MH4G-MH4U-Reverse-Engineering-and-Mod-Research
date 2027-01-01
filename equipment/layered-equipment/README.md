# Layered armor and weapons

## Which menu do you have?

In [the v1.3.0 integration](linked-sets/README.md) the main action opens one grid. Choose a worn weapon or armor piece there. The 40 layered outfits remain independent of the [120 saved equipment sets](../../qol/storage/README.md). The instructions below describe earlier versions with separate armor and weapon actions.

Change how your equipment looks while keeping its stats, skills, slots and weapon class. You can choose a look from the catalog even if you have never owned or crafted that gear.

## Apply a look

1. Open **Item Box → Change Appearance** at home or in either hall. Choose **Layered Armor** or **Layered Weapon**.
2. Select the item you have equipped. Choose a rank and rarity, then browse the catalog or press **Y** to search. Armor must fit the same body part and hunter sex. Weapons must be in the same weapon class.
3. Press **A** to preview. Use **L** and **R** to change the camera distance. During the preview, **X** shows or hides the weapon.
4. Press **A** again to apply the look, or **B** to cancel or go back. To remove a look, use **X in the catalog**. Its function changes during a preview.

The menu uses the game's camera and pigment controls. It becomes available when the plugin finishes loading the feature. The status on **START → Mod** is fixed. Use the Item Box to change a look.

## Search by name

| Game | Title ID | Search |
| --- | --- | --- |
| MH4G JPN v1.2 | `000400000011D700` | Japanese Auto accepts equivalent hiragana and katakana. With the supported Simplified Chinese translation, use Latin initials. |
| MH4U USA v1.1 (1072) | `0004000000126300` | English, French, Spanish, German or Italian. Search ignores case and Latin accents. |
| MH4U EUR v1.1 (1040) | `0004000000126100` | Same five languages and search rules. Use the EUR files. |

## Where the appearance is saved

The look belongs to the **actual item**. If two equipment sets use the same helmet, both show its latest look. Loading an old set will not bring back a look you cleared. Separate copies of a helmet can have separate looks. Identical items can be hard to tell apart after a move.

Back up your save and the [MTG1 file for that character](research/persistence.md). They are separate files. The mod can show your look on your own character, Guild Card, equipment screens, sets and title preview. It leaves remote characters and sent or received data to the game. We have no confirmation that another player sees your look online.

**Edit Hunter** is a separate action. It requests the game's character editor the next time you load the same slot. Save, return to the title and reload. Use a backup when testing this. Saving changes to the hunter can change the actual game save.

## Versions and source

[Modernized 1.3](../../integrations/modernized/README.md) uses the program from 1.2.1. Feedback test.7 adds rules for recognizing items after you move or upgrade them. A player reported that earlier fixes worked, without naming the build or equipment. See [the smithy checks](research/source-history.md) for what was verified offline.

[How the menus and models work](research/native-interfaces.md) · [Catalog tools](tools/README.md) · [Knowledge base](../../knowledge-base/topics/component-bridges.md) · [Build guide](../../docs/rebuilding.md) · [Test results](../../docs/migration-status.md)
