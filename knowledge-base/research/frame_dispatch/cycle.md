# Two concurrent status rotations

Each eligible hunter or companion gets **two** cursors. The first searches 41 rows. The second searches 27. This index is a roster position, independent of the visible row packing described in [the battle HUD](../battle_hud/roster.md).

| Actor | Source words, in order | Cursor bases relative to the HUD |
| --- | --- | --- |
| Hunter | Work `+0x1F4`, `+0x1F8`, `+0x800` | `+0x18` and `+0x20` for four slots |
| Companion | Contact state `+0xC7C`, `+0xC84`, `+0x368` plus two [predicate bits](partner.md) | `+0x28` and `+0x2C` for two slots |

For actor slot `i`, add `2 × i` to each cursor base. The first byte is an unsigned row index. Interpret the second as a **signed** countdown. With no inputs, store -1 in both timers without losing the indices. A positive timer decreases by one. A negative timer begins a search at zero. At zero, start after the last index. A match stores its primary row and sets the timer to 20. A miss sets only the timer to -1. These are update calls. No seconds conversion is established.

Each row is eight bytes. Byte zero selects a source. Byte one controls the search. Byte two can select a secondary row. Leave byte three uninterpreted. The word at four is a direct mask for the first three sources. For the last source it is a **bit number**.

Try a single bit in the third word. In the 41-row table, row 0 tests first-word mask `0x10`. If that fails, its link goes to row 12, which tests third-word mask 2. A match there returns **0**, even when the search starts at row 12 and has to wrap back around. Row 12 has marker two and is skipped as an initial candidate. The other group has different rules. Among its masks are `0x03800000` and `0xE0000000`. Neither is a single bit.

The test reconstructs the search from the two resident tables. It compares isolated source bits, mixed inputs and wrap cases against HGF003, then checks both countdowns together through HGF002. Guard alternate tables for bounds and cycles before attempting this routine. The original interface expects coherent data.
