# From reserved sound commands to the worker

Test both ring cursors before and after publication, then follow pause masks, listener transforms and the shutdown paths.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which sound commands can a worker read?](queues.md) | `AQF001` Queue kind two in the primary sound ring | 12 |
| [Hold, resume and consume sound commands](worker.md) | `AQF008` Run the gated sound worker pass | 14 |
| [Which position and gains reach the output service?](output.md) | `AQF014` Prepare per-output sound gain blocks | 22 |
| [What the sound service lifetime test covers](lifetime.md) | `AQF017` Shut down the audio manager and unbind its global slot | 8 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/audio_publish.tsv) · [field widths and region offsets](../../fields/audio_publish-values.tsv)

[Offline checks](../../tools/README.md) · [`audio_publish_probes.py`](../../tools/audio_publish_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
