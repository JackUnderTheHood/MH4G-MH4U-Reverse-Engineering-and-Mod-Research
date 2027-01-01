# Item, HUD and equipment operations

The three kinds of index on this page refer to different bases. The item predicate reads a flag. The HUD appends an update. A model request changes queue state. Keep checks for capacity, valid indices and active owners at the original caller.

## Following an appearance request

For row i and slot j, start at table +0x20 + i × 0x1B8. A separate owner pointer is at table +0xC + 4 × i. Status bytes start at the row. The pending word at row +0x14 + 4 × j and cached word at row +0x108 + 4 × j have different lifetimes. Reuse is possible when the mode byte at body +0x30 differs from 5. Work requests clear body +0x93D8 + j. The path for j at least 7 also writes a halfword 4 at body +0x93D2. No upper bound for j follows here.

The additional marker at row +0x1B4 changes to 2 only from zero, after four sentinel comparisons against 0x236 at +0x24, +0x14, +0x18 and +0x20. Reaching this check is distinct from passing it.

See [the appearance study](../appearance/equipment.md) and [the original HUD cases](../qol/04-sharpness.md).

## OPF008 · Test item row flag 0x40 for quantity presentation

J12-11722 at 0x005CEBB0. The lookup reads a byte at 0x00EE2C04 + 20 times r1 + 2. It keeps bit 6 and maps the set case to one. The code does not depend on the incoming r0 value.

This shows a row predicate, not ownership, inventory count or actual item consumption. There is no bounds check here.

## OPF009 · Take a pool node and append a HUD update record

J12-18947 at 0x00ACFA2C. Read the pool through list +0x14 then +0. If used is below capacity, increment +0xC and load array[old used] via +0x10. Link the node and descriptor both ways at +0xC. Copy three words and two bytes. Set node bytes +0x12 and +0x13 to 3 and 1. Update list +0xC and initialize +0x10 for an empty list.

Exhaustion selects a null node before unconditional stores. Preserve the capacity gate in callers. No proof of visibility or final consumer timing.

## OPF010 · Gate a model slot request and mark pending work

J12-12840 at 0x00647A5C. Read manager +0xA68. Row base is table +0x20 plus 0x1B8 per row. Only slot states 0 and 1 advance. Outside body mode 5 an equal cached word at +0x108 marks state 1 and returns zero. New work clears +9 plus slot, stores the request at +0x14 plus four times slot and sets state 2.

There are additional owner and all-sentinel updates. This does not certify a resource load, equipment validity or a valid index range.

## OPF011 · Apply mapped equipment transform tracks to selected nodes

J12-05054 at 0x00348C2C. After the handle and selector gates, the result of 0x00CBC69C supplies a list and count. A 0x24-byte entry selects a remap byte via the high byte of its first word. A mapped 0xFF skips. The destination uses a 0xA8 stride. Byte 1 of the entry selects a transform path. One path writes four components at destination +0x78.

The other paths use helpers. This does not identify every track type, a particular socket or visible mesh movement.
