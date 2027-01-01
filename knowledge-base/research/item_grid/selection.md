# The 40-cell item selector behind an old number candidate

DF158 recorded a JPN numeric path at `0x006889CC`. The caller context resolves it to a **five-row, eight-column item refresh**. It displays the quantity in the selected cell and the amount already held. Use the [selected ammo route](../ammo_hud/count.md) for the older manually relayed damage value. The two have different owners.

| Operation | JPN | USA | EUR |
| --- | --- | --- | --- |
| Input and transfer | `0x0068868C` | `0x0069F2C4` | `0x0069F2F8` |
| Dirty refresh | `0x006889CC` | `0x0069F5E8` | `0x0069F61C` |
| Current cell | `0x006897A0` | `0x006A0280` | `0x006A02B4` |

The refresh occupies different amounts of code between the neighboring indexed starts. A direct comparison of the Japanese prefix fails. The probe searches each image for callers of the local hunter lookup in combination with other known calls at the appropriate offsets. It also checks repeated calls to the same item, quantity, mask and conversion helpers. The [region comparison](../../regional/README.md) supplies the external reference check independently of that search.

On the input side the local actor must exist. Phase predicate 5 can exclude the request. Three positive-timer tests can hold the selection without consuming a move. With both action bits set, `0x20` takes priority over `0x10`. In the code-101 case a local state of 3 can advance to 4 and request the alternate operation. Compare HSF051 and HSF052 for the two different regional moves.

With no action, the controller visits row then column. The column combines pad words `+0x348` and `+0x35C`. Mask 4 wins over 8. At the left edge the wrapped destination is column 7. Row movement follows RWF009. A diagonal can produce two movement cues and a single pending refresh byte. A binding request does not establish audible sound.

The exact player-facing name of this menu needs a verified context or existing capture. Its grid layout, [capacity tests](quantity.md) and [transfer behavior](transfer.md) are independently reproducible without that label.
