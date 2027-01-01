# Decode the cue before changing its priority

Start with a [loaded request row](../sound/requests.md). J12-20843 returns zero for a missing resource, absent ID or unsupported index. Zero can also be valid data.

| Indices | At the loaded row | Read |
| --- | --- | --- |
| 0–7 | `+0x44` | Nibbles low to high |
| 8–11 | `+0x48` | Unsigned bytes |
| 12–15 | `+0x4C` | Signed halfwords |

Attribute 15 participates in the route-seven actor test. For a predicate result of one, input 1 adds 1,000 to the tested ID and input 2 suppresses it. For result zero, input 3 suppresses it. The direct test uses key 72 with the alternate ID path. Check the relevant table before treating any replacement as usable.

## Comparisons and priority

The comparison bank begins at event service `+0x20`. Selector 1 uses row 1, selector 2 uses row 3, selector 3 uses row 2, and selector 4 uses row 4. Selector 5 uses 1 then 3. Selector 6 uses 1 then 2. A higher stored signed score blocks replacement. A winning float is truncated for storage. The caller compares before truncating.

`CUF008` starts at row `+0x14`. With both attributes 10 and 11 clear, the controlled call returns the base and needs no parameter update. Otherwise the measured finite cases follow these steps.

1. Take the supplied decibel value below 10 or the row input at `+0x24` from 10 onward. Convert to a factor. At or below -96 use zero.
2. Multiply by the listener response and attribute 10. Subtract attribute 11 and truncate the adjustment toward zero.
3. Add to the base and clamp to 0 through 255. The kind-six command uses selector 16.

The priority sweep supplies a listener response of 0.5. The independent [curve test](curves.md) uses the actual two selectors. The row priority, a pending override and the final choice of [a sound voice](../sound/voice.md) are separate steps.

## Creature route

The controlled cases use a direct actor on route 8 and a parent link on route 11. A missing link or species 124 skips size adjustment. Species 28 in scene values 14 and 21 can first request -1 dB. IDs with integer quotient 2 or 7 after division by 100 skip the later size branch. With the tested species pair, size at or below 0.5 requests -1.5 dB and size at or above 2 requests +1.5 dB. The additional signed selector-10 value can change at intermediate sizes. Its use at final output is open.
