# Checking all effective layout members

Read the effective base and update archives once per region. The [directory reader](../../tools/layout_members.py) checks names and keys. The [capacity test](../../tools/layout_chain.py) derives a separate byte image and tree before comparing the native loader, constructor, builder and release. It keeps only [regional totals](../../formats/layout-capacity.json). Supply the private inputs described in [the environment guide](../../../docs/development-environment.md).

```sh
python -B knowledge-base/tools/layout_chain.py --config LOCAL.json --titles TITLE_ROOT
```

| Observation | JPN | USA | EUR |
| --- | ---: | ---: | ---: |
| Layouts | 477 | 2,268 | 2,268 |
| Source nodes | 46,567 | 227,957 | 227,974 |
| Owners | 2,433 | 12,043 | 12,043 |
| Text records | 5,976 | 28,865 | 28,873 |
| Empty text | 4 | 11 | 19 |
| Unnamed sprites | 2,107 | 10,535 | 10,535 |
| Transform slots | 13,799 | 66,794 | 66,802 |
| Runtime links | 50,110 | 244,779 | 244,804 |
| UTF-16 units | 35,372 | 246,367 | 246,288 |
| Requested child slots | 41,563 | 284,068 | 283,989 |

A zero name position occurs on a tag 0 with a zero key. The text reference can also be null. In the other 63,680 text records both counts equal the UTF-16 length before the terminating zero. Equal counts alone cannot tell which is read. The [synthetic comparison](expansion.md) varies them independently.

The word at header `+0x10` includes **both tags 1 and 3**. The earlier [tag 1 check](../file-types/text.md) succeeded only when the layout had no labels. This confirms the [writer rule](../resources/layouts.md) across all regions. One owner is not a link. Each text contributes a second link. This predicts every capacity with no spare slots and immediate character expansion disabled.

Changed signature and revision controls release the rejected data. The positive run checks each relocated byte, owner, primary payload, parent, child, next and previous link, both extended lanes and the final teardown. The largest observed build took 230,874 guest steps within a 500,000 step limit. Peak modeled bank storage reached 350,096 bytes including fixture padding. The reader, texture lookup and allocator use modeled service boundaries. Real texture residency, image quality and device memory use remain open.
