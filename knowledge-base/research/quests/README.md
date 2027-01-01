# Quest state, introduction and terrain routing

Identify the active manager and region. Compare the field a native reader uses with the one selected by the released terrain callback.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [The quest manager, its counter and its result record](state.md) | `QNF001` Bind the current quest and its manager-owned member | 30 |
| [From a quest member to an intro request](intro.md) | `QNF010` Initialize quest intro choices and request resources | 32 |
| [Flattened Terrain v1.2.8 reads the wrong manager field in MH4U](terrain-policy.md) | `QNF073` A single profile offset is not the native quest ID in all three programs | 5 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/quests.tsv)

[Offline checks](../../tools/README.md) · [`quest_probes.py`](../../tools/quest_probes.py) · [`quest_members.py`](../../tools/quest_members.py) · [`terrain_policy.py`](../../tools/terrain_policy.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
