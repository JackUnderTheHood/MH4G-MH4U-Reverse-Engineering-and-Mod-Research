# Five GP layers through their last live update

The [package check](../../tools/gp_envelope.py) starts with six exact v1.2.8 archive identities. It rechecks the [typed dependency order](../mounts/release.md), list reader, registration, storage and teardown. It reads the fourth row's EAN member with the stock resource reader and verifies all 128 payload bytes in memory. The EAN count is one. The duration at payload `+0x04` is four. The connected model references use typed placeholders. No geometry, plugin draw, hardware or GPU path runs.

The controlled attachment matches parent class 13. With a rate of 60 against 60 and unit scales, every owner update takes one step. For each case the check follows 20 updates, bounds the writes and records the instruction responsible for each watched color store.

## One update at a time

| Row, one-based | Transform ID | Compact slot | Neutral authored word | Hold | Fade | First updated alpha | Removal update |
| ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 1 | 3 | 0 | `80FFFFFF` | 7 | 0 | 128 | 8 |
| 2 | 2 | 1 | `80E5E5E5` | 0 | 10 | 103 | 10 |
| 3 | 0 | 2 | `87BCBCBC` | 0 | 20 | 121 | 20 |
| 4 | 1 | 3 | `80E5E5E5` | 0 | 7 | 94 | 7 |
| 5 | 2 | 1 | `FFFFFFFF` | 10 | 0 | 255 | 11 |

Words are little-endian integers with alpha in the high byte. The third row reaches alpha zero at update 19 while still on the live list. A zero color alone cannot tell a debugger that the node was freed. Shared transform slot one stays active when just one of its rows retires.

1. `J12-22246` prepares the owner. `J12-22250` passes the parent gate and advances its [clock](../cadence/entry.md). The [environment](../lighting/fog.md) supplies independent multiplier and additive values.
2. `J12-22239 +0x368` writes generator `+0x168` before admission. Every step revisits the five defaults, including generators without a remaining live particle.
3. At birth `J12-06296 +0x15C` writes the base at particle `+0x104`. Its stores at `+0x228` and `+0x22C` seed the second and first color banks at `+0xF4` and `+0xF0`.
4. `J12-06300` writes the selected bank, first the second and then the first. The fade route uses `+0x1A4` and the hold route `+0x1C8`. The refreshed base and later owner callback stay unused. Even an equal-value write has a distinct instruction location.

For a fade with remaining units `r` and duration `d`, round `r / d` to single precision, square and round again. Truncate 256 times that gain to an integer. Multiply base alpha by the integer and shift right eight. Row three starts at 135, then reaches 121 and 109 on the first two writes. This path changes alpha independently of the [earlier RGB change](history.md).

## An animation can end a visit early

The fourth row advances by about 0.32 per live visit. At duration four it survives six visits and the next scalar step releases it. Substituting two or 64 gives the same removal update. Substituting one ends the phase on visit four. The node moves to the free chain before the color store, while the recorded visit count remains one. The next owner update drops that count. This is a synthetic length change only.

Across [all groups](../../formats/gp-envelopes.json) the 158 controlled paths make 3,160 owner calls and 8,836 generator steps. The model visitor runs 8,046 times. Six early failures leave 8,040 continuing color writes. The repeated runs check control flow and input dependence. They are not independent captures.
