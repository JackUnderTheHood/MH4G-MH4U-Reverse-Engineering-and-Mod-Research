# Locate the two embedded events

Use `J12-19910` to see how the player acquires two contact records. The replay runs the native Thumb array routine and follows it back to ARM callbacks. It isolates the general actor setup and the final player service. The [derived constructor](../projectiles/README.md) is observed twice.

| Base relative to the player | What is there during setup |
| --- | --- |
| `+0xA29C` | Pointer published to the inline work |
| `+0xA2A0` | Beginning of inline work |
| `+0xA5F8` | First 152-byte event |
| `+0xA690` | Second 152-byte event |
| `+0xA728` | First byte after both event records |
| `+0xA968` | Nested state initialized by `J12-21068` |

Each event starts with serial 65535 and origin 255. The test checks both tags, the word after the work window and the byte following the pair using two different marker fills. A separate ten-element array takes 16-byte steps. Counting those callbacks as event constructors would overstate the number of records.

The nested state includes transform references and a small marker. Its trailing vector ends in 48. The probe gives this number no physical unit.

A different helper, `J12-17034`, consumes a time step in S0. At `R0 + 0x100` each position component gains `velocity * step + 0.5 * acceleration * step * step`. Zero, negative and fractional steps check the sign and factor. A fourth word stays unchanged. Keep this earlier position separate from later contact or terrain corrections.
