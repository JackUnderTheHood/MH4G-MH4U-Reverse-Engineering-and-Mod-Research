# Equipment, appearance and storage

A native box record, a donor definition, the displayed avatar and a saved look have different owners. Identify the character and the box record before interpreting a donor. A color or model change in a draft does not prove that a binding was committed.

## Box coordinates

| Field | JPN owner offset | USA and EUR owner offset | Within the character block |
| --- | --- | --- | --- |
| Selected character | +0x50 | +0x50 | Outside the block |
| Character block | +0x58 | +0x5C | +0 |
| Equipped indices | +0x15C | +0x160 | +0x104 |
| Equipment array | +0x1796 | +0x179A | +0x173E |
| Native preset rows | Derive from the block | Derive from the block | +0x12602 |

Read a slot as a zero-based index in 1,500 records of 28 bytes. Body +0x1744 is the start of the **first decoration block**, six bytes into the first equipment record. A preset refers to the equipment at its box index. It does not duplicate every item. See [AF001–018](../research/appearance/findings.tsv) and [the actual preset operations](../research/native/presets.md).

- **Type before offset.** Kind +0 and definition +2 lead to the appropriate definition table. Armor pigment, relic properties, decorations, honing, attachments and insect growth reuse portions of a record. Interpret +4 and +0x12 through +0x1B only for the selected kind. The [definition tests](../research/layouts/sharpness.md) also distinguish the native armor flag test and compact weapon paths.
- **Changes and identity.** Start with the exact 28-byte witness and stable slot. Reconcile moves one to one. Apply a progression exception only with its own constraints on upgrades, jewel changes, polishing, honing, attachments or feeding. Two indistinguishable items do not carry an observed serial number. Refuse an incompatible match. Keep the original witness and choose native appearance when the donor cannot be verified. See [moving item identity](../research/appearance/identity.md).
- **Kinsect.** Kind 19 can change growth bytes +0x14 through +0x1B. A directed evolution check also tests species and level. The [bank study](../research/extensions/appearance-banks.md) compares the original predicate against a synthetic matrix. A passing identity check neither charges the player nor proves the game permits that evolution.

## What each save actually remembers

| Owner | Layout and limits | Practical test |
| --- | --- | --- |
| Game | Forty 86-byte native preset rows. Seven indices, a localized label, seven decoration blocks and two trailing bytes. | Clear and write preserve the tail. Swap moves the complete row. Follow J12-18317, J12-18318 and J12-18319 to their callees. |
| Appearance bindings | Two banks per profile. MTG1 bank size 45,048 and MTG2 size 51,048. Each has 1,500 witness and donor pairs. MTG2 adds a tone plane. | Check slot, identity and revision before conversion. Zero-donor marker records can still carry identity evidence. |
| Custom looks | Forty entries across five pages. VLS2 stores a base look, snapshots, initialization state, extensions and native preset tones. | A mask says which of 14 weapon categories was remembered. A remembered empty appearance differs from an absent category. Treat padding and unused lanes as opaque. |

Use the [extension map](../formats/extensions.tsv), [versioned storage rules](../research/layouts/versioned-records.md) and [appearance replay](../research/extensions/appearance-banks.md). Native and custom sets happen to share a count. The native save and mod journals have distinct formats and recovery rules.

## Preview, character selection and audio

Start from the [menu state](../research/appearance/menus.md). The preview belongs to the active menu, local actor and parameter binding. Test confirm, cancel, clearing, invalid donors and menu exit separately. The [outfit study](../research/appearance/outfits.md) covers the local model projection, name keyboard, profile selection and native preset synchronization. The [model and voice study](../research/appearance/models.md) explains sex-specific model availability, reversible mapping, character selection, armor colors and restoration. A donor tone belongs to its appearance. Preserve the underlying armor color.

For a sound mismatch, log the owner, class, definition, caller, selected bank, request kind and resource result. The model number does not always name the sound archive. The documented hammer item 204 has native model 062 and primary bank 061. Keep the dedicated correction away from the secondary request and shared effects. A helmet can select a special voice while armor material uses another path. [Bank requests](../research/appearance/models.md) and [file loaders](../research/file-types/audio.md) answer different questions. Historical listening evidence is limited to the reported cases.

See also [validation history](../research/appearance/validation.md) and [the Q22 editor guide](../research/extensions/guild-editor.md) for a different character-scoped journal. Neither reader needs a real player's save to run its tests.
