# Discharge effects around the timed request

Follow the [shared handler](choice.md) before interpreting the service calls. Several adjacent events use different indices, attachment points and timing.

| Tested condition | Result |
| --- | --- |
| Mode 2, setup | A service request for 62 and sound 72 |
| Mode 2, crossing 108 | The two carrier requests and a positional sound |
| Mode 2, crossing 109 | Actor attachment, category 16 index 24. On success the relative offset is `(30,0,250)`. |
| Mode 2, crossing 111 | Category 16 index 23 at body `+0x5BF8`. The weapon byte chooses mask 8 or 4. |
| Mode 3, crossing 109 | Separate index 24 path with another option and placement |
| Code `0x45`, phase two, crossing 48 | Blade attachment, category 16 index 6 and sound 76 |

The last action reaches a separate handler. In one control its completion request returns to the caller and the cue can still run. Whether the transition service changes live state first needs independent evidence. The repeated tests establish the service arguments and write locations. They do not establish which sounds play, when the emitter is visible or which effect caused a hit.
