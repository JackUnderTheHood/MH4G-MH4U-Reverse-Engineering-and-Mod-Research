# Keeping appearance bindings when equipment changes

Use [extensions.tsv](../../formats/extensions.tsv) for byte ranges and [mod_formats.py](../../tools/mod_formats.py) for a read-only Python model. A **donor** is the appearance to display. A **witness** is the 28-byte original box record used to recognize the item. The donor changes appearance. Statistics and ownership still come from the original equipment.

## Match files to the right feature

All integers are little endian. The character slot on disk is 0 through 2. File suffixes are 1 through 3. The region prefix is MH4G or MH4U under the corresponding title directory. Banks have a fixed stride within their own file.

| File stem after the region prefix | Tag | One bank | Use |
| --- | --- | ---: | --- |
| transmog-N | MTG1 | 45,048 | Previous item bindings, import only |
| transmog-v2-N | MTG2 | 51,048 | Item bindings with tones |
| outfits-N | VLS1 | 1,164 | Previous look book, import only |
| outfits-v2-N | VLS2 | 5,164 | Current book, class memory, names and tones |

Check the newer file first in each pair. Only a missing file allows the older pair. A present but invalid file stays intact. The reader tests each bank separately, keeps the first on a revision tie and uses the positive signed 32-bit revision difference for a newer bank. After selecting a valid bank publish changes to the other bank, increment the revision while skipping zero, then verify by reading it back. The MTG and VLS readers check identity at different points.

## MTG binding and identity

MTG starts with the tag, explicit version, slot and revision at offsets 0, 4, 8 and 12. Follow with 24 raw name bytes and a sex word (0 or 1) at +0x28. Index i has a 30-byte record at 44+30i, for 0 ≤ i < 1500. Read the donor as a little-endian halfword at +28 in the record. This stride gives halfword alignment. A cast to a word pointer can be misaligned. MTG2 adds 1,500 tone words at 45,044. Compute FNV-1a over **all bytes preceding the last four** and compare the last word. The optimized zero-run path multiplies by the same power of the prime as sixteen explicit zero bytes.

The loader picks the newest valid bank for the slot before comparing its name. A mismatched name does not authorize an older bank with the right name. The plugin can try a corroborated rename. Otherwise it prepares an empty resident profile with retained revision, without automatically transferring bindings. The reference inspector rejects an owner mismatch. Conversion of a valid MTG1 keeps items and revision, replaces the tag and version, zeroes tones and recalculates the checksum. The first new-format write targets index zero.

A zero donor means unbound. Preserve those rows. A witness starting with 0xFE may remember the first four native bytes of a stationary twin. A zero-donor witness starting with 0xFF followed by ASCII MT2 carries a checksum at +4 over character appearance bytes [0x18,0x2B), relative to the name block. Its twin hint can be at +8. For a rename, require a nonempty new name, matching sex, agreement with every marker present, and a byte-exact match at every bound item position. Count only item IDs above ten. One confirmed item is enough with a marker. Without one require at least two. This is evidence used by the plugin, never a globally unique serial number.

## Decide whether a moved donor can follow an item

Read the inventory from the name block +0x173E at stride 28. Treat the first byte as the kind and +2 as the native ID. Slot identity alone is too weak. The [equipment study](../appearance/equipment.md) describes the actual native tables. The [identity study](../appearance/identity.md) records older failures.

* Check compatible instances at their original positions first. Keep a single owner per destination. Then consider exact moves and in-place growth before a second pass for growth combined with movement. A matching observation of the equipped item can break a tie. Skip a known stationary twin. A tie between different second-pass records stays unresolved. Undo chains ending on unresolved bindings and retain unrelated moves and cycles. The old donor remains available for a later reconciliation.
* Ordinary comparisons tolerate a changed removable jewel only if both IDs are below 0x122. Armor pigment can change bytes +4 and +5 and the mode at +0x13. A changed mode must be 0, 0x20, 0x40 or 0x80. Bounds and verified counterpart rules still apply. The growth path separately checks level progress or a recognized polish transition. A permitted model change needs the appropriate native forge path.
* The weapon growth check isolates the two honing bits at halfword +0x12 with mask 0xC000. An unchanged bowgun ID can also change parts in the high five bits of byte +1 while preserving its low three. The ordinary witness comparison and the growth exception have different predicates. A looser growth comparison cannot stand in for an exact rename check.
* For kind 19, feeding can change bytes +0x14 through +0x1B. Changed bytes in the first three lanes must be at most 90, the remaining five at most 108. The species halfword is at +4. A separate directed graph tests family, level and evolution. Weapon IDs 38 and 133–134 also require unchanged weapon ID and species in this path. Never infer that a passing species transition alone permits the complete item change.

The independent `kinsect_reachable` implementation uses graph traversal. For each region we compared it to a compiled copy of the source predicate for all 35 × 35 species pairs and 12 × 12 stored level pairs. Of 176,400 combinations, 3,790 passed per region, including same-species transitions. This is a check of the plugin predicate, not the number of evolutions obtainable in play. See EXF024–EXF029.

## VLS looks, equipment snapshots and preview

The VLS book shares [VGQ1 header framing](guild-editor.md) with its own tag and size. Check name and slot on each bank **before** picking the winner. The checksum omits bytes 36 through 39. A Look has six donor halfwords, a weapon kind byte and a used byte. The first 40 entries are independent custom looks. The next 40 mirror ordinary equipment presets. Initialization seeds those snapshots once from the existing presets. The [native preset study](../native/presets.md) explains which clear, write and swap operations update them.

Each VLS2 extension row stores 14 weapon donors, a mask, padding, five tones and a 14-unit UTF-16 name. For kind k in 7 through 20, mask bit k−7 says whether that category is remembered. A remembered donor of zero explicitly restores the original appearance. An unset bit means no remembered category. The VLS1 importer only seeds the corresponding bit and donor for a used look with a supported weapon kind. The final 40 × 5 words hold the ordinary preset tones.

Apply to a staged copy after checking equipment indices, part types, compatible weapon kind and donor eligibility. A tone needs a bound armor donor and a high halfword from 1 through 4. A zero tone clears it. Sex conversion checks the corresponding armor part before changing the donor. A missing counterpart can leave the original donor in storage for the return trip. It does not grant permission to render an incompatible model.

Only one resident profile backs the active preview. Title selection must release borrowed state and rebuild its lookup when the slot changes, even for identically named characters. For avatar projection, weapon sound ownership, special armor voice exceptions and UI preview restoration, follow [models and audio](../appearance/models.md), [menus](../appearance/menus.md) and [outfit cases](../appearance/outfits.md). A file-level round trip proves none of those visual or audible effects.

## Recheck the evidence

```text
python -B tests/test_mod_formats.py
python -B tests/test_character_journals.py
```

The [offline counts](../../formats/replays.tsv) separate file selection, interrupted publication, rename checks, look conversion and species decisions. The private harness used isolated source routines with a memory-backed file service. The console file service and the complete integrated plugin are outside that experiment.
