# Reproduce a room graph

Use the same private inputs as the [command survey](../programs/commands.md) with [enemy_routes.py](../../tools/enemy_routes.py). Its default mode checks the [summary](../../formats/enemy-routes.json) against the [rows by parameter key](../../formats/enemy-routes.tsv). Supplying both `--titles` and `--config` reads each revision and exercises the native hop routine. The [synthetic tests](../../../tests/test_enemy_routes.py) also cover malformed records and signed comparisons.

## Resolve a decompressed EMD

All offsets are little-endian and relative to the beginning of that member. The published record starts at +8. Subtract eight when using a field displacement on that record. Keep the bytes separate from the relocated native copy.

| File byte | Published record | Optional scene list |
| --- | --- | --- |
| +0x38 | +0x30 | 70 files have route graphs. |
| +0x3C | +0x34 | 50 files supply room admission lists. |
| +0x44 | +0x3C | 74 files have [residence rows](residence.md). |

Scene records have stride eight. The scene is at +0 and a four-byte reference is at +4. Scene 255 ends the list. A graph contains one row reference per room index up to the scene bound. A zero reference leaves a source absent. Each populated row holds one signed byte per goal. The admission list is a separate sequence of room bytes ending in 255. Across 188 such scene lists there are 986 room entries.

## Interpret the counts

The three titles have equal member bytes for the measured keys. Each version supplies 276 scene graphs, 1,444 populated rows and 15,505 cells. Of the cells, 7,522 contain minus one, 1,444 contain zero and 3,204 contain one. The remaining 3,335 are longer routes. The native reader check covers 3,573 reference slots including nulls.

- 421 reachable directed cells differ from the reverse value. Treat each direction independently.
- Among longer routes, 2,454 have a single minimum, 858 have two competing minima and 23 have three. Testing every position adds 904 calls to the one-per-cell sweep.
- In 19 cases the best neighbor's signed value differs from the source value minus one. In 13 of those cases that best value is minus one. Rejecting negative neighbor values in a tool changes the native choice. An earlier admission check or a later fallback can still change the outcome.

## Compare to the older field atlas

IF155 describes a narrower use of these files. Filter to its large selectors and scenes 1 through 5, 15, 17 and 18. This leaves 69 parameter keys, 1,410 source rows and 3,170 direct cells. Require recorded residence rooms at both ends and keep only sources with at least one such exit. The result matches each archived room, ordered exit list and three timing values. There are 1,375 sources and 3,092 directed edges. In scene 2, room 7, selectors 36 and 37 have no admitted direct exit.

These counts explain the different totals without changing the old [Duel study](../monsters/aggro-experiments.md). The older study answers which direct routes its policy could use. The wider sweep tests the [stock selector](routes.md) with private graph values. Neither count establishes that two actors actually occupied either room. See ECF047–062.
