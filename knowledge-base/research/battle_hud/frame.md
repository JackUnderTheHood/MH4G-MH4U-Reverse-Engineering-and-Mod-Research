# Where Q17 returns to the battle HUD

**The original frame can exit before it asks for HP, the weapon display or the party list.** QF194 locates the callback in the Mod. BHF001 follows the stock entry it wraps. Observe the return and the separate custom gauge request when diagnosing a missing [sharpness gauge](../qol/04-sharpness.md).

| Object | JPN | USA | EUR |
| --- | --- | --- | --- |
| Frame entry | `0x00B6DF4C` | `0x00B84120` | `0x00B84170` |
| Battle HUD data | `0x01062ED4` | `0x0108260C` | `0x0108260C` |
| Source check | `0x00BE368C` | `0x00BFD6F4` | `0x00BFD744` |

First check the scene camera manager. In session modes 1 and 2, a null source at `+0xE0C` ends the frame. Under manager code 100, four suppression bytes, the request at work `+0x980` and the HUD veto at `+0x45` decide whether a special call survives. On the hide route, both available windows receive an off request and order (1, 27). HSF051 explains why that manager code changes location overseas.

On the normal path, record these landmarks in order.

1. Reset `+0x128` and look up the hunter with the session index. Widget 4 has a weapon-dependent exception.
2. Visit the weapon panel, a second panel and then the gauge entry HSF015. Initial icon requests cover entries 0 and 3.
3. Rebuild the [four-row list](roster.md). A hunter receives its actor and row. A companion also receives its slot number.
4. Check layout selector 6. A result of 1 blocks the primary panel. A result of 0 consults the session restriction. Phase state, camera state, the manager and interruption bytes can still send the fallback calls. A separate restriction test can hide five icons.
5. Update the [two timers and three amounts](limits.md) and pass each group its own member list.

The controlled calls in `battle_hud_probes.py` observe the arguments at selected service boundaries. They keep the gate, roster, timer and group code active. The disabled branch and the normal HP request are separate test cases. These calls cannot certify the screen, texture or final pixels.
