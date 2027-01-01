# Which number would the item bar submit?

Two Q12 hooks can both mention infinity. The item-bar call and the separate HUD comparison are distinct instructions with different arguments. The following table identifies the native item-bar call to RGF001.

| Region | Bar entry | Call at `+0x83C` | Property reader |
| --- | --- | --- | --- |
| JPN | `0x00B78084` | `0x00B788C0` | `0x005CEBB0` |
| USA | `0x00B8E258` | `0x00B8EA94` | `0x005E5ACC` |
| EUR | `0x00B8E2A8` | `0x00B8EAE4` | `0x005E5AF4` |

Start with work `+0x584` and resolve the selected row. The stock call site is QF468. An empty ID and the stock marker `0x790` both skip that call. In the tested marker state with transition byte three, `0x790` requests label 86 on the name handle. For an ordinary item with the unlimited bit `0x40`, the quantity control instead requests label 88. Check the handle as well as the number.

For a finite item, follow the [grid quantity helpers](../item_grid/selection.md). IGF012 returns the first matching quantity. IGF011 returns the remaining capacity on its own scan. Both receive the expanded range option. The stock bar suppresses the number for a zero count, a room result of -1 or the fully occupied single-unit case. A larger full stack selects the alternate color. The test supplies a distinct color word to tell the paths apart.

For example, select ID 8 in row 15 with quantity nine. Give the same ID a quantity of three in row 8. The desktop replay observes decimal text 3 at the UTF-16 receiver. Setting the earlier quantity to zero instead suppresses the number. The selected row is unchanged throughout.

Use [the selected marker](../tool_awards/selection.md) and QF469 before attributing a row to a custom spare. The other site QF471 is a halfword load inside a different update. Neither entry proves that the custom row belongs to the current quest. The stock replay measures calls and text. It cannot confirm the final glyphs.
