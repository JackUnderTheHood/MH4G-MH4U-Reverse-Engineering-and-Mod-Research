# What a HUD layout manager reserves

The manager is a 408-byte object. `J12-19191` installs a stream descriptor at `+0x30` and eight pool headers from `+0x64` through `+0x103`. The seven pointers starting at `+0x104` let an owner reach the pools below it. A separate directory at `+0x154` maps active indices to owners.

Use the [field table](findings.tsv) to distinguish the ten **requested** counts at `+0x12C` from the ten **effective** counts at `+0x160`. `J12-19177` starts by retiring the old contents. If the optional object at `+0x128` exists, its word at `+0x64` points to the relocated LYT. The builder adds six of its counts before fixing the node budget.

| Pool header | Stride | Capacity source |
| --- | ---: | --- |
| `+0x64` | 80 | Owner reserve plus tag 2 |
| `+0x78` | 36 | Extra links plus ordinary, extended, group, label and rectangle capacities |
| `+0x8C` | 104 | Ordinary reserve plus tag 0 |
| `+0xA0` | 136 | Extended reserve plus tag 5 |
| `+0xB4` | 48 | Group reserve plus tags 1 and 3 |
| `+0xC8` | 128 | Text reserve plus tag 3 |
| `+0xDC` | 48 | Rectangle reserve plus tag 4 |
| `+0xF0` | 24 | Auxiliary reserve |

Each pool reserves `count * (rounded_stride + 4)` bytes. A table of four-byte addresses immediately follows the items. The cursor starts at zero. Taking an item advances it. On return, the pointer goes into the preceding slot, so slot order can change after the first release. A separate block holds the owner directory, shared references and per-owner references. Its size in bytes is `4 * (owners + shared + owners * per_owner)`. The last count also passes through an eight-bit field.

The [probes](../../tools/hudpool_probes.py) model successful allocation, including the default service and an installed override. No allocation here proves a free-memory budget in an installed plugin. See [stream sizing](buffers.md) for the paired allocations that sit outside the pool bodies.
