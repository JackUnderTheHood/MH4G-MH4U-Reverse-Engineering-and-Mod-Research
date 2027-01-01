# What the sound service lifetime test covers

The entry comparison treats shutdown and initialization independently.

## Shutdown

`AQF017` starts with 24 primary slots and eight secondary slots. Both purge calls execute. It visits all 24 primary voice cleanup endpoints and submits the two manager handles in the observed order. Arrays reach the disposal boundary as these pairs of element size and count.

| Bytes | Count |
| ---: | ---: |
| 120 | 4 |
| 212 | 2 |
| 24 | 4 |
| 936 | 8 |
| 976 | 24 |

With 32 held sources and four manager links the replay sees 36 release requests. With null links it sees none. Both runs end with the guest owner global cleared. The guest memory guard covers only the synthetic manager and the global slot. Heap calls, service shutdown, array disposal and final release are intercepted. No real allocation lifetime follows.

## Partial initialization

J12-20945 stays at mapping grade B. In each region two starting layouts reach the existing 500,000-instruction ceiling at entry `+0x578`. The prefix empties both rings, visits the two pools using the expected strides, writes seven unity values and begins the table loops. The later random fill and ordinary return were not observed. This is a bounded block observation (`AQF018`). It contributes no successful entry replay.

Recheck with independently reviewed coverage of the remaining loop, its random source, buffer extent and return. Do not credit a run that merely stopped at the expected bound as a successful initialization.
