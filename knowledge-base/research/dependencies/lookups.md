# What a missing dependency looks like

The first word of a live row records dependency problems and some successful texture classes. The second word can suppress a row through the manager or the owner. These tests happen at different times.

| Live offset | Resource | Failed lookup mask |
| --- | --- | --- |
| +8, +0xC, +0x10 | Three texture slots | 1, 2, 4 respectively |
| +0x14 | Effect animation, EAN | 8 |
| +0x18 | Model | 0x10 |
| +0x1C and +0x20 | Primary and secondary strips | 0x20 and 0x40 |
| +0x24 and +0x28 | Two child lists | 0x80 and 0x100 |

An empty required name has its own branch. In the exercised helpers an empty animation sets 0x1000, model 0x2000 and secondary strip 0x4000. An empty first texture sets 0x10000. A failed named first texture also receives 0x10000. Optional branches may skip the helper for an empty name. Always determine which call actually ran.

## Six texture attempts

J12-02467 tries `rTexture`, `rRenderTargetTexture` and `rLtProceduralTexture` with mode 128. Only after three failures does it try those classes again with mode one. A render-target success adds bit 24 plus the slot index. A procedural success adds bit 28 plus the slot index. J12-02466 only rejects on the low twenty bits, so these success markers alone pass.

The [service controls](../../tools/dependency_probes.py) exercise success on every attempt in each slot, complete failure, empty names and release order. A reference slot records the result of a lookup. One reference can require six service calls.

## Follow the class before reading a string

Use the second directory word for the class block. For kind 5 the model name starts at +0x50 and an optional animation uses the relative halfword at +0x138. For kind 7 the animation and texture are at +0xA0 and +0xE0. For kind 25 inspect +0x60 and +0xA0. In the common texture forms the three names start at +0x70, +0xB0 and +0xF0. The animation starts at +0x130. Kinds 0 and 20 call the animation helper even when its first byte is zero.

The primary strip uses a relative halfword at shared descriptor +0xB8. The secondary branch uses the high half of the word at secondary descriptor +4 to find a block with two relative halfwords at +0x1C. If that block is present the tested path sets mask 8 in the **second** live word. Mask 8 in the **first** word means an animation lookup failed. The distinction matters when diagnosing the [GP dependency order](../mounts/release.md).
