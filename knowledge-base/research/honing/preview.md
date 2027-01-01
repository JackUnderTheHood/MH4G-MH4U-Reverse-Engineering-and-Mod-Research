# When the preview carries a honing selector forward

`J12-17399` calls the same panel initializer used by the hall. Follow the actor as well as the panel. The preview owner stages 400 bytes, then `J12-21992` takes the character at owner `+0x58` in Japan or `+0x5C` in the Western releases. Seven 28-byte records from character `+0x40` go to work area `+0x32`. The last empty kind becomes six. The character's equipped indices and equipment box are separate.

On an existing preview actor, compare the weapon immediately before and after its reload. The old first word supplies the kind and definition ID. The old word at record `+0x10` supplies the two selector bits.

| Same kind | Same ID | What happens before the weapon request |
| --- | --- | --- |
| Yes | Yes | Restore the old selector if it changed. Retain the other 14 bits of the new halfword. |
| No | Either | Keep the new record. |
| Yes | No | Keep the new record. |

This is a local preservation test. A match does not prove that two box entries with the same kind and ID refer to the same owned item. Use the binding checks in the [appearance studies](../appearance/README.md) for that question.

`honing_probes.py` replaces the reload with a controlled swap. It varies three kinds, two kind outcomes, two ID outcomes and both selectors across all four values. Each of the 192 runs per region checks whether the native store actually executes. The test also checks the queued record. It intercepts the panel and camera services. Separate calls test setup and release with ready byte 0, 1 and 2. The first setup performs five requests. Release makes three requests per handle for four handles.
