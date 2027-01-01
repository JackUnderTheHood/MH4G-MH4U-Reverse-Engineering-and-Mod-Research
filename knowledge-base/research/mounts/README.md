# Effect placement and resource lifetime

Identify the attachment root before following storage and pool use. A release request alone cannot tell you when a frame stopped using the resource.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [How a mounted effect chooses its root](root.md) | `GCF001` Mount a quaternion and position on an effect parent | 7 |
| [Admission and storage before the first particle](storage.md) | `GCF003` Check a live dependency row for errors | 16 |
| [Calculate one model generator's reservation](pool.md) | `GCF024` Generator number | 14 |
| [Replaying the private GP mount in version 1.2.8](release.md) | `GCF040` The private list uses a special mounting route | 4 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/mounts.tsv) · [field widths and region offsets](../../fields/mounts-values.tsv)

[Offline checks](../../tools/README.md) · [`mount_probes.py`](../../tools/mount_probes.py) · [`owner_probes.py`](../../tools/owner_probes.py) · [`generator_probes.py`](../../tools/generator_probes.py) · [`gp_package.py`](../../tools/gp_package.py) · [`effect_lists.py`](../../tools/effect_lists.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
