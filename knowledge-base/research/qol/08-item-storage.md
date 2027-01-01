# Q23 | Hunter item storage and the merchant counter

The third QoL page displays **Item Box 30 Pages** as a fixed row. The box holds 3,000 stacks. A stack retains its item ID and quantity. The normal carrying pouch keeps its own rules. See [the shared storage source](../../../qol/storage/items/storage.template.inc) and [the two box labels](../../../qol/storage/items/menu7.py).

## Why changing the page count is insufficient

The two unlock bits in the character body at +0xF220 contribute 100 stacks each to the base 1,200. The native item records start at +0x15E and each occupies four bytes. The extra record can hold 1,800 stacks. At the largest native size it supplies only 1,600. Writing 3,000 entries through the original item pointer would extend into other character data.

The item grid and the selected stack have separate readers. The merchant can also open a receipt view before the ordinary panel exists. In the dispatcher, 0xA1CE74 distinguishes this caller by its return site and owner. The receipt is a snapshot. A refresh of that read-only view must never overwrite a newer transaction. A different route projects the visible data for a writable item grid.

The 48-slot reward transfer still uses its existing loop. The storage adapter brackets that loop with a matching character transaction. When the smithy requests material totals, the extension checks both the caller and the base register. The subtraction path can re-enter once and flush the changed stacks. Other callers keep their original span.

## Load and save

A box120 journal page has tag VBX2 and size 18,216 bytes. It carries the item reserve, 80 extra equipment records for saved sets and a style and dye bank for 120 sets. A stored key binds the inventory and character. Elapsed time is outside that comparison. A failed early match can retry at a later box entry. An initialized working copy must survive a failed write. Each save targets the other page and checks the bytes it reads back.

Keep the matching [equipment bank](09-gear-storage.md) and [equipment sets](10-equipment-sets.md) with the character. A record length alone cannot demonstrate ownership. The [source check](../../../qol/storage/README.md) does not write saves or verify merchant behavior in play.

Evidence · QS098, QS099, QS101, QS106, QS107 and QS108. Hook keys in the source are Japanese dispatch labels. Use the regional columns in [findings](findings.tsv) for other images.
