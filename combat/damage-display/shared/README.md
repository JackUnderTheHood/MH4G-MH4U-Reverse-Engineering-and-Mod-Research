# Shared damage research and offline methods

**A hit worth 62 can take only 18 HP from a monster with 18 HP left.** That is what the team observed in EV541. The game calculated an intermediate value of −44 and set the monster's HP to zero. The attack contributed 62. The observed loss was 18.

This difference matters when you compare the [native HUD](../native-cro/README.md) and the [3GX plugin](../plugin-3gx/README.md). Both can use the same reasoning, but each has its own event records and drawing code. EV541 describes a single HP helper call. It cannot establish final HP for every attack or target.

## Contents and use

| Path | Purpose |
| --- | --- |
| `tools/event_model.py` | Match an attack to an observed HP change using the EV534 rules. Format any unsigned 32-bit value. |
| `tools/verify_sources.py` | Compare source files with the recorded checksums. |
| `reference/prototype.hpp` | The original portable C++ animation prototype, explicitly derived from the EV535 timing model. |
| `reference/damage_timeline.hpp` | An earlier C++ test that tracks copied hits up to 32767. P7 keeps different event and drawing state. |

## Try the number formatter

From the repository root, run this example in Python. It checks that the formatter can handle more than three digits, including the largest unsigned 32-bit value.

```python
import sys
sys.path.insert(0, "combat/damage-display/shared/tools")
from event_model import format_uint32

assert format_uint32(1234) == "1234"
assert format_uint32(0xFFFFFFFF) == "4294967295"
```

The [tests](../../../tests/test_damage_offline.py) also cover event matching. The model keeps the attack's contribution and the observed loss in separate fields. The caller must first establish that the attack caused that specific HP change. The model then checks the target, observation period (epoch), sequence numbers and repeated reads of the game state. It cannot prove causality on its own.

## How to interpret the evidence

- **Two hits can show the same number.** Track a sequence number within each epoch and count gaps. EV534 paired observations with explicit evidence. P7 matches contacts and sources independently. Keep the event queue limit separate from the number of drawing slots.
- **Contact tells you where a hit landed.** A blood effect can help identify a position or a body part. It cannot establish the damage, hit count or whether two records describe the same event. If the link is uncertain, keep it unknown.
- **Keep capture short.** Copy only the values you need. Format the number, project it onto the screen and prepare the scene later. Check that any copied buffer stays valid while you use it. Verify the original instructions, calling convention, stack alignment and registers for the chosen build.
- **Drawing has several steps.** A CPU submission, movement of a renderer cursor, GPU completion and a visible number each require separate evidence. The timer and the draw loop can advance at different rates. A number fading away does not prove that its backing memory is safe to reuse.
- **Record the build and platform.** A replay can pass even if nothing appears on screen. Keep emulator observations and real hardware tests separate.

The [early 3GX reader](../plugin-3gx/copied-event-reference) expected an unchanging copy of the native event buffer. The [offline parser](../native-cro/tools/copied_arena.py) reads that format. The team never verified a reliable way to obtain a live copy. The released P7 plugin captures its own events.

## Historical research references

The following identifiers and project-relative records support the summary and can be inspected in the original research workspaces if available.

| Project | Record |
| --- | --- |
| Native CRO | `reports/hunter_damage_hp_observation_541.md`, `reports/hud_single_value_package_542.md`, `reports/hud_damage_pipeline_offline_534.md`, `design/single_animation_535.md` |
| 3GX | `docs/service_integration.md`, `reports/damage_display_p7_final_20261213.md`, `outputs/damage_display_p7_final/merge/MERGE.md` |

You can repeat the source checks and the artificial examples from this repository. The original game recordings remain separate.
