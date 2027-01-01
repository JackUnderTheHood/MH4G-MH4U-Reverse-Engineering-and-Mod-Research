# From sharpness to a running animation

The stock weapon panel asks two different questions about the **same tier**. Which track should advance? Which small icon should be enabled? Treating the icon as the full level makes five different tiers look identical.

| Entry | JPN | USA | EUR |
| --- | --- | --- | --- |
| Update sharpness, LYF008 | `0x00B53F7C` | `0x00B6B25C` | `0x00B6B2AC` |
| Select icons, SHF001 | `0x00B86E74` | `0x00B9D0A0` | `0x00B9D0F0` |

Start at [quest setup](../wystone_init/setup.md). Follow the work pointer at actor `+0xA29C`. Compare QF204, the signed current value at `+0x294`, with QF205, its cap at `+0x296`. In explicit mode the replay supplies an ordered list of seven synthetic upper bounds. A value equal to a bound stays in that band. Moving one unit above it selects the next band, subject to the cap. The code writes the tier at `+0x293` when it changes.

A drop issues category one, message 39 and calls a warning path. A rise issues message 40. A positive delta that reaches the cap also issues message 41, even when already at the cap. The test checks these calls **in order**. Compare QF490, QF493 and QF491 if changing the Q17 feedback. The controlled warning and message receivers stop short of a live reaction.

WSF001 updates the [Wystone parents](../weapon_hud/stones.md) first. On the tested branch it then uses the tier as an index into seven track pointers. A missing bit `0x10000` at track `+0x2C` starts the track at zero with rate one, seeks and steps by zero. The regular step follows in both states. With a tick of 0.75, a new clock ends at 0 and 0.75 for the current and pending positions. An existing clock with pending position 8 and rate two ends at 8 and 9.5. See PAF022, TMF003 and TMF001. An out-of-range tier is unsafe. The null choice is followed by a track read.

| Tier | Small selector | Node index |
| --- | --- | --- |
| 0 | 2 | 13 |
| 1 | 1 | 12 |
| 2 through 6 | 0 | 11 |

SHF001 sets bit 7 on exactly the matching child. Supplying an unmatched selector directly clears all three. The layout request uses a horizontal position of -41, -61 or -75 with zero, one or two stones. A missing layout does not cancel the three child updates. Kind nine also calls the numeric row at 103, 83 or 69 with a final argument that distinguishes tier zero. Do not confuse these three numbers with the position of the other weapon rows.

SHF002 passes the updated work block straight to WSF001 in 540 trials per program. It crosses nine starting amounts, five changes, two weapon kinds, two starting track states and three Wystone counts. Keep the tier, clock and child checks separate when diagnosing a discrepancy. QF492 is a separate custom HUD site. The replay uses stock programs, synthetic tracks and bounded endpoints. It does not establish what the custom bar looks like.
