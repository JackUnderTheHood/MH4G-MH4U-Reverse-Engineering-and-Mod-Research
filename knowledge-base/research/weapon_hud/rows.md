# What the 21 entries at the old digit candidate do

**Each entry controls a parent and two alternative glyphs.** The stock table at JPN `0x00DCFAB8`, USA and EUR `0x00DEE904` has 21 tested groups. For row `i` the parent index is `29+i` and the two children start at `87+2i`. This explains why the table looked useful in early [damage display work](../damage/native-cro.md). The tested consumer draws a row of weapon indicators. It supplies no general decimal digit lookup.

WSF009 calls WSF010 for every tested index, even when the row is hidden. From zero, one or two occupied Wystone slots the first coordinates for the four tested weapon kinds are (152, 99), (136, 99) and (122, 99). Each row steps left by eight. With selector 6, first pair 2 of 3 and second pair 1 of 2, the first five states are 1, 1, 0, 1, 0. An extra eight units separate the groups. The remaining 16 receive 255. Selectors 35, 36 and 37 use only the second group. Selector 255 drops the first counts by a different route.

The parent receives position, scale and the low visibility bit. State 0 or 1 selects one child. State 2 shows the parent with neither alternative. State 255 hides the parent. Tints 1 and 4 give `0xFF0000FF`, tint 2 gives `0xFF00ABFF` and tint 3 gives `0xFF47F300`. The default controls give `0xFFFFFFFF`. Both children receive the same four words. A tint is a stored color, with no claim about the displayed pixel.

The priority bit at PlayerWork `+0xEC` can select symbol 1 and suppress the number. Otherwise the numeric route checks an availability halfword and a filled count. A positive availability with no filled units can select symbol 0. The [number itself](numbers.md) is a separate signed value.
