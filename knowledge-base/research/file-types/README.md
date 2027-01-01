# Native resource readers and file layouts

Find the actual member type and reader first. Treat an extension, a header signature and a successful consumer call as separate facts.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Archive identity, quests and scene data](world.md) | `FTF510` Read a stream for rCollision | 106 |
| [From an archive entry to the right native method](dispatch.md) | `FTF021` Register rChain / rChainCol | 548 |
| [Buffering, copies and return values](streams.md) | `FTF001` Register a type descriptor, its parent and allocation parameters | 27 |
| [Models, materials, shaders and effects](graphics.md) | `FTF523` Read a stream for rEffectAnim | 88 |
| [Text, layout and keyboard resources](text.md) | `FTF527` Read a stream for rLayoutFont | 78 |
| [Sound resource directories and lifetimes](audio.md) | `FTF534` Read a stream for rLtSoundBank | 60 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/file-types.tsv)

[Offline checks](../../tools/README.md) · [`resource_survey.py`](../../tools/resource_survey.py) · [`resource_types.py`](../../tools/resource_types.py) · [`resource_streams.py`](../../tools/resource_streams.py) · [`resource_helpers.py`](../../tools/resource_helpers.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
