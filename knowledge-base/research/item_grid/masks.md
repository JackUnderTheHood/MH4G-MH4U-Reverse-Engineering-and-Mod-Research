# Address a cell and check both masks

A cell occupies four bytes. From the regional manager base take the item bank, add 32 times the row and four times the column, then read the item ID and offered quantity. The index for the bit sets is eight times the row plus the column.

| Field from the same manager | JPN | USA and EUR |
| --- | --- | --- |
| Cell bank | `+0xD75E` | `+0xDF66` |
| Column, row | `+0xD7FF`, `+0xD800` | `+0xE007`, `+0xE008` |
| Refresh byte | `+0xD801` | `+0xE009` |
| Timers | `+0xD804`, `+0xD808`, `+0xD80C` | `+0xE00C`, `+0xE010`, `+0xE014` |
| First mask | `+0xD810` | `+0xE018` |
| Second mask | `+0xD818` | `+0xE020` |
| Response halfword | `+0xD834` | `+0xE03C` |

Use word `index >> 5` and bit `index & 31`. The first mask blocks a cell when set. The second enables the cell when set. A selected cell can proceed only with the first bit clear and the second set. The item must also be present. A valid pointer alone proves neither condition.

IGF005 through IGF010 check the explicit and selected versions in all 40 positions, including 31, 32 and 39. Each control changes both masks separately and checks an adjacent bit. The pointer calculations use signed coordinates. Stay inside the 8 × 5 domain.

The panel moves by `0x808`. The phase byte moves by two, the manager code and override word by four, and the cancel state stays at `+0xAD20`. A common regional displacement would give wrong answers. The independent inputs and the old phase checks agree on these offsets.
