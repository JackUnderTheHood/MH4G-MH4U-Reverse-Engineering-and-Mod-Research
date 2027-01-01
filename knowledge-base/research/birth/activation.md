# Activation and the starting HP record

Start with `BIF001` and its [replay](../../tools/birth_probes.py). R0 is the outer owner. Follow `+0xE28` to the current state. R1 selects the mode. The schedule checks 78 direct call positions in each region. There is an instruction difference inside the routine, another near the end, and a return to the earlier spacing. Locate the call itself before moving a breakpoint.

The test intercepts most services, including the early owner flag writer. It supplies the owner bit independently and observes which branches run. The 100 completed calls per build cover seven modes, two placement outcomes, six percentages, a separate quest boundary series and the owner veto. No game session was used.

## Special quest setup

The caller uses two different regional displacements.

| Read from quest manager | Japan | USA and Europe |
| --- | --- | --- |
| Setup block address returned by `J12-13969` | `+0xAD2A` | `+0xAD2C` |
| Full quest code tested by `J12-13836` | `+0xAD4C` | `+0xAD50` |

The block requires code 11023, 11024 or 11038 and bit zero set at state `+0x1B4`. Adjacent codes fail. Adding 65536 to 11023 also fails. The first block byte is an unsigned percentage. Values below 25 are **replaced in the source** by 100. The caller converts the byte to a float and multiplies by the single-precision representation of 0.01. Mode one applies a later cap of one. A 150 input survives in the block even when the HP scale is capped.

| Input | Mode | Block after | Scale | Initial HP with maximum 1200 |
| ---: | ---: | ---: | ---: | ---: |
| 24 | 5 | 100 | 1 | 1200 |
| 25 | 5 | 25 | 0.25 | 300 |
| 150 | 1 | 150 | 1 | 1200 |
| 150 | 5 | 150 | 1.5 | 1800 |

Current HP at `+0x3E8` and its initial copy at `+0x3F4` receive the result. The maximum at `+0x3EC` stays 1200. Read [impact results](../impacts/README.md) for subsequent changes.

The part loop copies **eight** bytes from block offset seven into state `+0x42E` with stride six. It also copies the mask at block offset two to `+0x42C`. The roster update uses a different bound. For slot numbers zero through six, require a bit set in block byte five and clear in byte four. The first roster member supplies the raw species. With bytes 1 and 7 the sends are slots 1 and 2. This test observes the requests up to `J12-13853`.

## Initial state for later AI

The caller clears both sets of masks, scores, thresholds and lane clocks. Six distances start at minus one. A separate draw seeds `+0x520` with a limit of 1000 at `+0x51E`. See [row selection](rows.md) and [the later gauge logic](../routing/gauges.md). Final flag handling calls `J12-19218` on the owner and its mode-one prefix twice for auxiliary records. The narrow prefix and the longer implementation have distinct entries.
