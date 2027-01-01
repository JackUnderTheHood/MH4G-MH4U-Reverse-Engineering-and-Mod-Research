# Direct targets and alternate ranges

Use the language, group key and node key together when checking a [layout](../hudpool/stock.md). Search the source archive first, then the rest of that language's layouts. Count the number of candidates across archives. The same group can appear in more than one map.

| Observation | JPN | USA | EUR |
| --- | ---: | ---: | ---: |
| Lists | 163 | 727 | 727 |
| Occupied slots | 743 | 3,487 | 3,487 |
| Empty slots | 123 | 615 | 615 |
| Direct descriptors | 11,917 | 39,174 | 39,294 |
| Only outside the archive | 104 | 520 | 520 |
| Multiple possible archives | 4,027 | 20,045 | 20,045 |
| Keys | 36,328 | 140,230 | 140,474 |
| Tracks ending before the duration | 1,790 | 8,940 | 8,940 |
| Named range rows | 7,109 | 29,238 | 29,238 |
| Different from one or more direct targets | 1,990 | 9,974 | 9,950 |
| No matching named node for range | 50 | 274 | 250 |

Every **direct** pair occurs with one consistent layout type. Each target was presented to the native binding function using a flat synthetic owner and node list. The test checks the source descriptor, target address, total and release. It does not recreate a running scene. The archive and range rows above can overlap.

A **range** can apply existing tracks to another named target. Preserve its endpoints even if they overlap another range. For a miss, compare the current owner's group, the actual loaded directories, substitutions and the program selection before asserting an unused asset. The [report](../../formats/layout-animation.json) leaves those cases unresolved.

After matching the keyboard directory and the two regional dictionary labels, 726 of 727 Western lists agree in counts of programs, tracks, keys and ranges. Only the dictionary selection in `Full.arc` differs. It has six programs and 78 ranges in both builds. The US member has 162 tracks and 330 keys. The European member has 282 and 574. This comparison cannot establish byte identity.

```sh
python -B knowledge-base/tools/panel_links.py --config LOCAL.json --titles TITLE_ROOT
python -B knowledge-base/tools/arena_layouts.py --config LOCAL.json --titles TITLE_ROOT
```
