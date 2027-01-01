# Building a desk from six actual layouts

Compute the desk base as the caller object plus `0x10660`. Relative offsets below start there. `J12-17902` asks the global service for 33 keys. For each key, `J12-17353` resolves a group and sets its priority. The first ordering component is one in these calls. The table gives the second.

| Resource | Source archive family | Groups | First offset | Second component |
| --- | --- | ---: | --- | --- |
| ui408 | core_lobby | 4 | `+0x1CC` | 34 |
| ui409 | core_lobby | 10 | `+0x1DC` | 0 to 9 |
| ui495 | map | 9 | `+0x204` | 0 to 8 |
| ui496 | map | 5 | `+0x228` | 36 |
| ui024 | core_common | 2 | `+0x23C` | 35 |
| ui036 | core_common | 3 | `+0x244` | 12 |

The third ui409 pointer is the offer-list position at `+0x1E4` from the [historical report](../display/menus.md). The two map families occur in both v00a00 and v05a01. The Western paths add `_map` before the archive suffix and prefix the language. A key match alone cannot pick a map.

[The census](../../tools/arena_layouts.py) traverses all 5,013 layouts. It reads each selected member through the native loader, compares the reconstructed bytes, rebases six private copies into distinct ranges, then builds the owners and checks every pointer, identity and ordering field. All 22 combinations populate 33 slots, or 726 bindings in total. Six separate negative controls omit one key from each family in turn. A missing key leaves a null at the expected position.

The [summary](../../formats/arena-layouts.json) records 1,891 links per Japanese assembly and 1,899 per Western assembly. Each Western ui408 adds eight named ordinary sprites at depth three under the first owner, plus a texture slot. The alternate map does not change the counts. Both secondary animation resources are absent in this fixture. The tests do not establish live map choice, current page or visible content.
