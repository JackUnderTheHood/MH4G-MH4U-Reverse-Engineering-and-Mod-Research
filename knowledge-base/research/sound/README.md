# Audio requests, banks and queues

Start with the requested ID and the selected voice or bank. Follow queue admission separately from the final playback result.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Follow a sound request by ID](requests.md) | `AUF001` Consume a terminated label from a buffered stream | 26 |
| [From an SNDB group to eligible samples](banks.md) | `AUF006` Find the first sound bank group with the requested key | 31 |
| [Which requests reach a voice](voice.md) | `AUF019` Initialize the common sound voice state | 25 |
| [What happens after a sound call](queue.md) | `AUF013` Prepare a kind-one command and call the sound producer | 31 |
| [Follow the GP cue through the combined release](opening.md) | `AUF115` Guard Point request identity | 5 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/sound.tsv) · [field widths and region offsets](../../fields/sound-values.tsv)

[Offline checks](../../tools/README.md) · [`sound_probes.py`](../../tools/sound_probes.py) · [`voice_probes.py`](../../tools/voice_probes.py) · [`sound_members.py`](../../tools/sound_members.py) · [`sound_matrix.py`](../../tools/sound_matrix.py) · [`cue_policy.py`](../../tools/cue_policy.py) · [`layout_members.py`](../../tools/layout_members.py) · [`resource_survey.py`](../../tools/resource_survey.py) · [`control_policy.py`](../../tools/control_policy.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
