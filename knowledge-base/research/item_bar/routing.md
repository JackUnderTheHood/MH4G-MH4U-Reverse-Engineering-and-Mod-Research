# From a panel rule to a moving item strip

Look up IBF001 inside the [main frame](../battle_hud/frame.md). Its two arguments are the actor and the selected-item marker at HUD `+0x1AA`. That marker is prepared [earlier in the same update](../frame_dispatch/entry.md). The item **itself** comes from a separate index in actor work.

## Which controls receive a hide request?

IBF003 scans 18 descriptors at stride three. Byte zero names a panel input. Byte two selects its group. The last **nonzero** response wins. Group six checks inputs seven and eight. For example, results three then one keep one, while results three then zero keep three. Do not stop at the first matching descriptor.

For group six responses one, two or three, IBF002 reads a local work bit and the animation phase at HUD `+0x1AB`. A set bit zero at work `+0xE8` on an available local actor, or a nonzero phase, admits the strip. Other responses use IBF004. With a zero actor argument, it reads the default HUD actor. A session value other than one at index 12 or a set work bit admits this path. IBF002 returns one to suppress the widgets.

The display asks twice, once for the item controls and once for the quantity. The quantity also needs [its own decision](quantity.md). A prepared label can exist even when the final control is hidden.

## Which track runs?

| Marker phase | Work `+0x588` | Track | Seek position |
| --- | --- | --- | --- |
| 0 | Either | 8 | 0 |
| Positive | Nonzero | 6 | Phase |
| Positive | Zero | 7 | 10 minus phase |

The controlled tracks test 0, 1, 9 and 10. A full phase of ten also updates the four corner colors on each arrow node. Bit 15 at body `+0x3CC` takes priority over bit 14. The bit helper uses the low five bits of the requested index. Test a pair such as 15 and 47 to expose this behavior.

For actual inventory selection, see [the adjacent cells](neighbors.md).
