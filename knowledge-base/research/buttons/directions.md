# Roll direction, raw sectors and fresh edges

A working B edge reaches `J12-19605`. It sets the logical roll request even when direction strength is below 50. The helper calls [the oriented sector check](../controls/directions.md) with inclusive 16-bit endpoints. Stop at the first match. The masks below belong to body `+0x3D8`.

| Weapon kind | Sectors in order, inclusive | Output masks in the same order |
| --- | --- | --- |
| 3 or 9 | `EAAB–4000`, `4000–9555`, `9555–EAAB` | `20000`, `40000`, `10000` |
| 5 or 6 | `E000–2000`, `6000–A000`, `A000–E000`, `2000–6000` | `20000`, `40000`, `10000`, `8000` |
| Other tested kinds 0 and 14 | `C000–238E`, `5C72–C000`, `238E–5C72` | `20000`, `40000`, `8000` |

All table values except the weapon kinds are hexadecimal. A range crossing zero wraps. With kind five and angle `0x2000` the first sector wins even though the last one also includes that value. Strength 49 produces no sector. At 50 the first sector sets `0x20000`. The comparison checks both neighbors of every boundary without camera rotation. The separate orientation study covers adjusted bearings.

## Two similar direction checks

`J12-19483` asks a virtual method at byte `+0x98` for permission and compares a raw stick angle with an inclusive circular range. `J12-19484` first needs the appropriate edge mask at body `+0x3BC`, `0x3C00` for stick zero or `0x003C` for stick one. The permission test is controlled here. Neither helper independently performs the 50 threshold of the oriented predicate.

`J12-19650` handles two pairs of direction buttons and can also use the second stick. The button matrix tests both press and hold values with the stick fallback disabled. `J12-19654` has a different modifier gate and two other pairs. For an action that requires a directional input, keep the original [Q18 checks](../qol/06-actions-monster-departure.md) distinct from these stock roll decisions.
