# Child setup, time and repeated contact

The child at selector `0x18` has a different table from its [parent](dispatch.md). In `J12-22472` the two low bits at request `+0x19` become separate bytes at child `+0x2F9` and `+0x2FA`. For subtypes one and two, clearing the first option lowers the current Y by 300 while leaving the reference position intact. Seven subtypes and all four option pairs were checked both directly and through the factory.

`J12-22411` copies the 16 bytes at source `+0x26C` to a caller-supplied destination. In this constructor the destination is child `+0x26C`. This small helper was previously unpaired in the regional index. Its direct caller and a full comparison of all four copied words allow a separate check against the western reference.

## Read the right count

1. `J12-22469` starts with a cleared repeat counter, rotation and wait. It passes the child to `J12-22468`. The request uses its subtype. Later options can be changed by the actor and the low child flag.
2. In `J12-22470` a used contact can increment a counter. A continuing repeat can set a wait of eight units and reset the used selection. An age above the bound stops the update. Equality alone does not.
3. `J12-17036` adds a step to elapsed time. `J12-17044` spends that step on a countdown and returns true when it reaches zero. The caller checks for a positive wait first. An already zero wait does not request the refresh.
4. `J12-22471` can advance subtypes two through four. Five advances only with the high child flag clear. The method repacks the flags, then reaches `J12-17054` whether or not a request was made.

The [child comparisons](../../tools/ordnance_probes.py) use a synthetic indexed service. They distinguish the bit at `+0x198`, the value at `+0x1E8` and the additional option at `+0x1AC`. Actor flags intersecting `0x00300000` can add bit zero to the latter word. Keep the historical zero-mask observation limited to its original inputs. These counters are not counts of confirmed hits.
