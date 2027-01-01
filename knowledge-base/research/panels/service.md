# Three different levels of HUD storage

The global `LayoutManager` contains a pointer at `+0x100` to a separate [HUD manager](../hudpool/allocation.md). `J12-21520` requests 408 bytes if this object is absent. A warm setup reuses the pointer. It copies ten reserve words and supplies two more counts to **local** pools at the end of the service.

| Role | JPN | USA and EUR | Stride |
| --- | --- | --- | ---: |
| Temporary text handle | `+0x210` | `+0x20C` | 8 |
| Active animation controller | `+0x224` | `+0x220` | 48 |
| Target link inside the separate HUD manager | `+0xF0` | `+0xF0` | 24 |

The change follows the last family of resource pointers. Family indices 0 through 6 start at offsets `104, 138, 188, 1B0, 1B4, 1C0, 1CC` in hex, with 13, 20, 10, 1, 3, 3 and 1 positions. Family 7 starts at `+0x1D0` with two positions in Japan and one in each Western layout. The selector uses an eight-way dispatch and an independent limit per family.

During `J12-21519`, active controllers release their bindings. Seven families are swept. The three words at `+0x1C0` stay populated in all three controls. Keep their ownership open. The [test](../../tools/panel_probes.py) checks actual release arguments, first and last positions, exclusive limits and the upper unsigned input. Nothing here gives permission to drop references left in another bank.
