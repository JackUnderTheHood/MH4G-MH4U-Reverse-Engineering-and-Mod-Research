# Two ways the active timer can end

The [original Q11 report](../qol/03-item-flow.md) distinguishes normal activation, expiry and immediate reuse. WPF003 adds a separate path during status reset. Before changing a hook, determine which path wrote the cooldown.

| Type | Active denominator | Reset cooldown and reuse denominator |
| --- | ---: | ---: |
| 0 | 0 | 0 |
| 1 | 6,600 | 5,400 |
| 2 | 4,800 | 5,400 |
| 3 | 4,200 | 6,600 |
| 4 | 3,900 | 7,800 |
| 5 | 4,800 | 3,600 |

Use the raw units here. RGF034 and WPF009 test the two getters. The reset contains its own selection. For each slot, positive active time replaces the cooldown with the selected amount. A nonpositive active time leaves the prior cooldown intact. Both active times are cleared. The two types, levels and neighboring test value at `+0x2D8` survive this pass. The wider initialization in WPF001 also clears that neighbor. Its other meaning is still open.

A type-4 slot with active time 1 and old cooldown 3 therefore leaves with 7,800. Repeating with active time zero leaves 3. A type-5 slot on the same actor is independent. A change to the active duration or the ordinary expiry path alone need not alter this reset.

The routine also clears the status word before calling [the status publisher](../controls/status.md), resets the [two banks of 29 slots](status.md) and invokes a virtual callback at slot `+0x140` with the original reset mode. The probe controls the callback and publisher. It checks the state before any further behavior either could implement. WPF004 invalidates the selected spawn with a full word 65535 and sets one flag on each occupied member of seven records. All 128 link combinations are tested.

Mode one clears body `+0x36C` and `+0x36E` except for kind 14. Kind 9 preserves two work values. Kind 13 takes a separate appearance path. WPF005 tests records at body `+0x70`, `+0xE0`, `+0x8C`, `+0xA8` and `+0xC4` in that order. Each positive material result leads to a different receiver. All 32 decisions are tested with controlled endpoints.

For kind 14 the reset branches to WPF006. On direct entry, kinds 7 and 11 also qualify. The signed counter at body `+0x36C` requests variant 1 from 30 through 45, variant 0 from 46, and sets bit 3 from 72. The bit clears on other paths. WPF007 applies only a changed variant on an enabled, linked object. The counter, cached selection and animation position are different fields.
