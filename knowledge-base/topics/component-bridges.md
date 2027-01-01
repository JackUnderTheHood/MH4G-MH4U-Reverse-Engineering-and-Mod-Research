# Which research applies to each mod?

Topic ID `kb.topic.component-bridges`. The knowledge base is component 10. Use this page to find research for the other nine. The last column tells you what to check before applying an older result to another mod.

| Component | Related knowledge | What to check |
| --- | --- | --- |
| [Fast Morph GP](../../weapons/charge-blade/fast-morph-gp/README.md) | [Charge Blade windows and contact](charge-blade.md) | Match the hook to the release and region. |
| [Charged Double Slash GP](../../weapons/charge-blade/charged-double-slash-gp/README.md) | [Charge Blade charge path and cave](charge-blade.md) | Check which patch writes the shared code cave and where it returns to the game. |
| [Valor Charge Blade](../../weapons/charge-blade/valor/README.md) | [Move and action identity](charge-blade.md) | Check Valor's own timing, move transitions and guard rules. |
| [Weapon Honing: Life](../../equipment/honing-life/README.md) | [Life](honing-life.md), [damage resolution](damage-resolution.md) | Which hits qualify, how much they heal and where the timer can be written. |
| [QoL](../../qol/README.md) | [Native infrastructure](native-infrastructure.md) | Who handles the hook, when it runs and which settings the region uses. |
| [Layered equipment](../../equipment/layered-equipment/README.md) | [Actor and weapon-state ownership](native-infrastructure.md) | Match the menu, real item, visible model and saved appearance. |
| [Terrain editor](../../terrain/editor/README.md) | [Evidence and object identity](open-research.md) | Check the file format, geometry and coordinate conversion. |
| [Flattened terrain](../../terrain/flattened-terrain/README.md) | [Evidence and object identity](open-research.md) | Compare the drawn map with collision and movement on the ground. |
| Damage display · [shared](../../combat/damage-display/shared/README.md), [native CRO](../../combat/damage-display/native-cro/README.md), [CTRPF/3GX](../../combat/damage-display/plugin-3gx/README.md) | [Damage resolution](damage-resolution.md), [HUD/rendering](rendering.md) | Check the events, drawing, buffer reuse and gameplay separately for each implementation. |

The archive has the most detail on Life, Charge Blade Guard Points and the native damage display. Monster AI and the game's shared systems have their own research records. Use the current component pages for changes to QoL, Valor, layered equipment, terrain and the 3GX damage display.

A shared function ID helps you find related evidence. A different build may call it with different arguments or keep its data in a different place. Grade each new conclusion using evidence from that build.

For the original source-project IDs and evidence attribution, see the [knowledge-base README](../README.md).
