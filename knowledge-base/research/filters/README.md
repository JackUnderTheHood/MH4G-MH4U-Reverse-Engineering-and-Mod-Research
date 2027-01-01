# Display filters and sampling

Compare the selected program, state and camera for the same pass. Read the sampling constraints before concluding that the pixels changed.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Trace a filter preset to the selected program](programs.md) | `FAF050` Initialize the scene blend preset table | 14 |
| [Check the draw state that survives a screen pass](commands.md) | `FAF025` Reserve vertices and append a draw record | 13 |
| [Reconstruct the camera before comparing stereo images](cameras.md) | `FAF001` Invert an affine three-row matrix | 12 |
| [Measure the scene filter before adjusting ring brightness](gradient.md) | `FAF040` Select the scene filter gradient from the horizontal view | 10 |
| [Follow the 2D anti-aliasing and stereo choices](sampling.md) | `FAF014` Prepare a camera slot and select its screen pass | 11 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/filters.tsv) · [field widths and region offsets](../../fields/filters-values.tsv)

[Offline checks](../../tools/README.md) · [`frustum_probes.py`](../../tools/frustum_probes.py) · [`stereo_probes.py`](../../tools/stereo_probes.py) · [`quad_probes.py`](../../tools/quad_probes.py) · [`filter_probes.py`](../../tools/filter_probes.py) · [`property_probes.py`](../../tools/property_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
