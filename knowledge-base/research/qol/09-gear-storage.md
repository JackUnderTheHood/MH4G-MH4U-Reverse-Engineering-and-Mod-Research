# Q24 | Hunter equipment and workshop selection

The hunter equipment box has **30 pages of 100 pieces**. The Palico equipment box keeps its own capacity. A hunter equipment pane at the smithy can appear alongside Palico tasks. That pane alone tells us nothing about Palico storage.

## Visible order and physical identity

The two unlock bits each contribute 200 positions to a native base of 1,100. The extension keeps a permutation of 3,000 physical indices. A reserve record occupies 28 bytes. A VEQ1 page is 59,248 bytes, including a 3,000-element map and 1,900 reserved cells. The [bank validator](../../../qol/storage/gear/gear.inc) rejects duplicate or out-of-range indices. An occupied reserve record below the native limit would give the same slot two owners, so validation rejects it.

A displayed piece can occupy a different physical position. If game code needs a native ID, the projection first protects equipped items and references such as saved sets. Opening the extended grid requires at least 16 eligible positions. Unlock growth must leave occupied native records intact. The [set routes](10-equipment-sets.md) depend on those physical references.

## Other consumers

The [workshop paths](../../../qol/storage/gear/smith.inc) map between the active grid and a second pane. A recycling pass sees one page in display order. A last-copy check also considers matching pieces in reserve. Material availability and subtraction cross into [Q23](08-item-storage.md). The [talisman list](../../../qol/storage/gear/talisman.inc) uses two windows when nine rows per page would exceed the capacity of the one-byte page field.

The character name, match value and revision must agree with the item and set journal. An existing but mismatched bank is a failure. Keep both files from one backup. A loaded grid or a valid checksum alone cannot certify a sale or an upgrade.

Evidence · QS098, QS100, QS101, QS102, QS106 and QS107. The [regional records](findings.tsv) identify individual instruction sites. An enclosing function may still have partial or unknown semantics.
