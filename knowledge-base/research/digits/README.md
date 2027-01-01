# Damage numbers in the plugin

Trace the label and its queue position through the selected screen projection. The last stage here is a software operation on controlled buffers.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [What a damage number stores](labels.md) | `DRF020` Contribution | 27 |
| [How numbers occupy the command builder](batches.md) | `DRF060` Expand a live frame into glyphs | 24 |
| [From the upper HUD callback to a logical position](projection.md) | `DRF001` Separate the caller check from camera copying | 12 |
| [When the plugin draws into a CPU buffer](software.md) | `DRF080` Compare two synthetic software surfaces | 10 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/digits.tsv) · [field widths and region offsets](../../fields/digits-values.tsv)

[Offline checks](../../tools/README.md) · [`digit_policy.py`](../../tools/digit_policy.py) · [`packet_policy.py`](../../tools/packet_policy.py) · [`soft_policy.py`](../../tools/soft_policy.py) · [`damage_policy.py`](../../tools/damage_policy.py) · [`linked_model.py`](../../tools/linked_model.py) · [`matrix_probes.py`](../../tools/matrix_probes.py) · [`seal_probes.py`](../../tools/seal_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
