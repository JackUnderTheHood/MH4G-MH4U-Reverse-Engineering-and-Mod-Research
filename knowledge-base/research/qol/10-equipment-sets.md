# Q25 | Equipment sets 41 through 120

Fifteen pages of eight rows give the hunter **120 equipment sets**. An equipment set records equipment references. The [40 layered outfits](../appearance/linked-sets.md) remain a separate collection. Selecting a set can also restore the look and dyes linked to that set.

| UI number | Zero-based row | Source |
| --- | --- | --- |
| 1–40 | 0–39 | Native preset list |
| 41–120 | 40–119 | Character journal at row index minus 40 |
| 121 or later | 120 or above | No equipment row |

Each extra row is 86 bytes. [The accessor](../../../qol/storage/sets/slot_access.inc) requires the active character before it returns an extra row. The look and dye arrays use the full zero-based set index. Subtracting 40 there would associate extra sets with the wrong style.

## Two boundary failures to check

An early read can encounter a provisional inventory. After a later successful match the [deferred validator](../../../qol/storage/sets/set_routes.inc) can resume at index 40, leaving the original 40 alone. Invalid equipment can still fail the game's own checks. A rejected piece and a missing journal have different causes.

Page 13 mixes labels 97–104. The number renderer uses 0.625 of its original advance starting at index 99. It restores the original width when a two-digit label returns. The separate name field retains its anchor. This explains the intended geometry without claiming pixel-level verification.

The [fixed row](../../../qol/storage/sets/menu25.py) uses display ID 59. IDs 57 and 58 belong to Q23 and Q24. All three share the fixed ON behavior with the existing Guild Quest row and add no persisted settings bits.

Evidence · QS098 and QS103–QS108. See [source preparation and limitations](../../../qol/storage/README.md).
