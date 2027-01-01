# Why two characters can cost one span or several

[Layout](../letters/lines.md) produces linked nodes. J12-18923 takes caller state, context, span and first node in R0 through R3. For a type zero node it checks the pending order, material, source tags and next ordinal. A difference can close a span before the new record. It calls J12-18968 for changed sources, then J12-18953 with the leaf **body**. The caller's halfword at `+0x40` counts processed leaves. The span's word at `+0x20` counts records still waiting for an append.

## A controlled example

Use three input keys A, A and B. They select page zero, zero and one. Give each destination a consecutive ordinal and each node the same layer selector one.

| Change just this input | Record counts in successive packets |
| --- | --- |
| Plain chain | 2, 1 |
| Skip the second destination ordinal | 1, 1, 1 |
| Layer zero with original leaf flags | 1, 1, 1 |
| Four shifted copies at layer one | 1, 4, 1, 4, 1, 4 |

In the last case the first leaf per character and the following four have different order fields. The tag comparison can also split a chain. The low three bits of the layer after decrement provide the top three bits of the material word. With the original synthetic leading words, only layer one matches without another rewrite. Treat these counts as examples for this setup. An actual HUD can initialize different data.

## Which texture does the next leaf reference?

J12-18968 handles two tags at leaf `+4` and `+8`. It saves them at span `+0x14` and `+0x18`.

* With bit 31 set, bits 24 through 30 select the [font slot](../letters/spacing.md). The low 24 bits select a page. An index outside the page directory selects the inline page. Read its texture pointer at page `+8`.
* Otherwise the low 24 bits index the ordinary array at span `+4`, with count at `+8`. A present resource supplies its texture from `+0xD0`.
* A missing object or null texture falls back to the respective device slot at `+0x338` or `+0x340`. In the controlled comparisons a changed selection updates the corresponding context cache at `+0x8EC` or `+0x8F0`, stamps the selected texture and marks program state dirty. A repeated selection preserves a deliberately changed stamp.

A changed stamp says nothing about a matching reference count. Recheck [resource ownership](../renderer/hud-ownership.md) before retaining a page.

## Attempted and emitted spans

J12-18924 takes the start at span `+0x1C` and count at `+0x20`. A nonempty group requests [binding preparation](bindings.md). If context `+0x4C` has neither bit four nor bit six, an accepted append takes 32 bytes and adds one list entry. Its count and starting ordinal are at packet `+0x14` and `+0x18`. A suppressed group in the control still advances the start and clears the count. J12-11709 clears bit four first or otherwise bit three, except when disabled by bit six.

DPF020–DPF042 and DPF060 cover the two independent tests. The isolated test substitutes preparation. The linked native test uses real preparation with synthetic program and texture objects. Both stop before the backend.
