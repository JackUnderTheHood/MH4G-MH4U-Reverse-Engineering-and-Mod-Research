# Locate the model coordinate source

Start with an EFL row of kind five. The generator's second descriptor is a model descriptor. Its pointer lives at generator `+0x30`. Keep a live generator pointer separate from a file position.

| Model descriptor | Meaning in this path |
| --- | --- |
| `+0x134` low half | Offset to primary coordinate inputs |
| `+0x136` halfword | Offset to extra input rows |
| `+0x138` low half | Relative name for an animation dependency |
| `+0x138` bits 24–27 | Additional coordinate count at allocation |
| `+0x138` bits 28–29 | Two options copied to the particle |

The [mount and allocation study](../mounts/README.md) explains how a nonzero primary source increases the slot stride. Begin with the aligned base size at `+0xCC`. Check the extra count before following either offset. The effective MH4G and MH4U population has no extra bank. Synthetic controls show that the producer can allocate and initialize from all four count bits, while the updater reads only two. Validate counts before writing new assets.

## Compare the clock and sample

A point header can select the generator clock, a linked context, a parent with a fallback, a shared system word or the particle time. The random input uses a different mechanism. Increment the generator's second counter at `+0x48`, keep the full incremented value and read a float using its low twelve bits. A change in one axis can consume a different number of samples and change a later axis.

The controls choose distinct times on all candidate owners. They also compare seeds on both sides of table wrap and at unsigned overflow. The [stock replay](descriptors.md) uses a fixed starting counter per occurrence and reads the original regional table. It does not reconstruct live particle timing.
