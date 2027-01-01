# A signed decimal in the weapon panel

| Landmark | JPN | USA | EUR |
| --- | --- | --- | --- |
| Wystone and weapon dispatcher | `0x00B79368` | `0x00B8F53C` | `0x00B8F58C` |
| Row producer | `0x00B6AE38` | `0x00B8100C` | `0x00B8105C` |
| Row member update | `0x00B7EC9C` | `0x00B94EC8` | `0x00B94F18` |
| Number control | `0x00B8B09C` | `0x00BA12CC` | `0x00BA131C` |
| Text request | `0x00ACDD50` | `0x00AE4E9C` | `0x00AE4EF0` |

The four body kinds 4, 5, 6 and 15 can all reach the row producer. **Only 4 and 15 enter the tested numeric layer.** Mode 255 requests a hide. Other modes must pass the [action and inventory checks](eligibility.md). The routine requests order (1, 20), then tests membership bit `0x400`. The combined controls execute the native list insertion and removal. They intercept the later placement, ordering and text endpoints.

The source is one signed halfword at work `+0x52A`. Its neighbors stay at 6 and 8 while the test varies the value from −32768 to 32767 at selected points. The format `%02d` sets a minimum width. It turns 7 into `07` and leaves 127 as three digits. The [conversion path](strings.md) delivers a terminated UTF-16 buffer. DF160 was a static lead. This establishes the consumer independently of the earlier manual test at another call site. It does not assign an exact gameplay unit to that field or identify it with damage.

Mode 1 reads the profile at JPN `+0x249` and USA or EUR `+0x245`. Each test sets a different decoy at the other location. The selected value updates bits 14–17. This branch stores (−138, −153) directly. The other tested placement uses an initial (−45, −2) with no stones and (−45, −3) with stones. No device layout or pixel is inferred.

Run `weapon_hud_probes.py` through the [entry checks](../../tools/README.md). The 48 combined cases per region vary kind, count, loaded state and mask eligibility. The mask producer is supplied. An absent control or a null actor returns before the text request.
