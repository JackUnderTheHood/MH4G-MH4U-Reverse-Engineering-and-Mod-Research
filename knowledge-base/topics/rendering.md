# Native HUD and rendering research

Topic ID `kb.topic.rendering`. [Functions](../indexes/functions.tsv) · [Objects](../indexes/objects.tsv) · [Fields](../indexes/fields.tsv) · [Evidence](../indexes/evidence.tsv)

The original Japanese CRO test showed a fixed gold **123** on a quest map. This confirms the player saw that number in that test. It leaves open what happens when a stream of actual hits needs to be drawn. For the later implementation, see the [CTRPF/3GX results](../../combat/damage-display/plugin-3gx/README.md).

## What each test showed

| Boundary | Grade and scope |
| --- | --- |
| EV532 fixed gold 123 | A for what the player saw on the quest map after a cold start. The elapsed time came from the player. |
| EV535 one-slot animation | A for the offline example. It copies the inputs, rejects duplicate updates, takes a new read-only snapshot and formats one to ten digits. |
| CPU glyph record | A for bounded input/output storage descriptors and specific CPU writes, B for broader interpretation. The native font descriptor, expanded glyph and output record are separate objects. |
| Publication and retirement | B for the current ownership model. One test linked a record to the CPU code that read it. Repeated updates, GPU completion and safe reuse of resources remain U. |
| Native elapsed time | B for the numeric-body role in the bounded fixture, U for actual dispatch, units, update ownership and cross-scene behavior. |

**Evidence**

`EV-KB-DAMAGE-GAP-REVIEW-109`, `EV-KB-DAMAGE-SINGLE-ANIMATION-SYNC-103`, `EV-KB-DAMAGE-INTERFACE-100`, `EV-KB-DAMAGE-PUBLICATION-RETIREMENT-105`, `EV-KB-DAMAGE-CLOCK-BOUNDARY-110`.

Relevant identities include `mh4.fn.presentation.hud.acfef8_record_writer`, `mh4.obj.hud_font_resource`, `mh4.obj.hud_draw_buffer`, `mh4.obj.render.glyph_record`, and `mh4.obj.render.command_queue`.

## EV536 corrections

- **A.** EV532's cold window was on a quest map. The later offline floating-number fixture already supported full one-to-ten-digit formatting, including numbers above 999. Missing native digit-source tuples remain independently unresolved.
- **A.** The implemented animation API uses lower-case pointer-based `sa_update`, `sa_snapshot`, and `sa_retire`. Logical slot age and state can change while snapshots preserve their published version. `delta_us` is a 32-bit unsigned integer. Marking a slot as finished does not tell us when it is safe to release its native resources.
- **A/X.** The Life timer comparison uses the bounded X+0xA28 pointer. The historical X+0x828 claim is corrected. The known Life caller is active-timer gated.
- **A/X.** An indexed comparison body at 0x0062D86C and aligned numeric body at 0x0062D8C0 are separate. The known scheduler call goes to the comparison. This rules out the earlier claim that it calls the numeric update directly. No direct index row for the numeric body was found in the bounded query. Its natural dispatcher remains U.
- **A/U.** CPU record inputs and fixture outputs can be traced separately from native glyph/page identity, channel order, shader multiplication, GPU sampling, blending and actual fade.

**Evidence**

`EV-KB-DAMAGE-GAP-REVIEW-109`, `EV-KB-DAMAGE-CLOCK-BOUNDARY-110`, `EV-KB-DAMAGE-ALPHA-FONT-106`.

## Counterexamples and unresolved work

The same address can hold an unrelated packet later. Match the record to its source and generation before linking events. A snapshot can exist before the game publishes it. A gameplay timer may stop when inactive. Counting draw calls or watching the selector rotate does not tell us how fast the HUD animation clock runs.

The three EV536 checks below were proposed but have not run.

1. Identify what calls the numeric update and which object owns it. A later observation could compare values on the same instance before and after the update.
2. Match one packet the game publishes to the CPU code that reads it. Stop if another packet appears, the generation changes, the link is unclear or the observation window closes.
3. Follow a missing digit through the descriptor, expanded glyph, texture page and format within one drawing operation. Leave the shader and blending questions open.

The research still uses one logical slot. Any further in-game observation needs a separate decision and the correct build.

See [native CRO damage display](../../combat/damage-display/native-cro/README.md), [shared damage-display research](../../combat/damage-display/shared/README.md) and [damage resolution](damage-resolution.md).

**Sources**

The original HUD/render research, September 12 EV536 review, three revised bounded work orders and its earlier archived evidence.
