# The five weapon windows

The weapon dispatcher can call SHF003 at two different places. Both first check the paired permission bytes and four vetoes in WSF003. The tag from WSF004 decides how many controls to request. Marking a control here only asks the receiver to change state.

| Tag | Requested windows out of five, numbered from zero | Value source |
| --- | --- | --- |
| 0 | 0, 2, 3 and optionally 4 | First signed halfword |
| 1 | 4 | Second signed halfword |
| 2 | 0, 2 and 3 | First signed halfword |
| Other, including 255 | None | No placement |

For each present control, the function also requests layer 1 and value 18. The optional last window on the tag-zero path requires a mode-zero ranged kind and class 11 or 12 with bit `0x40` in the following byte. Check the body record at `+0x1C0` through SHF005 and GEF002.

The two signed values come from player work `+0xE4` and `+0xE6`. When window 4 is used the code writes a local coordinate close to `0.8 × percent - 40`. Samples below zero and above 100 rule out saturation at this particular write. The direct index reader has no local bounds check.

Tag zero also requests a numeric row with coordinates 0 and -50. The final argument is three for class four and actions 27 through 33, otherwise two in the tested matrix. Class four action 26 exercises SHF006. It returns true but the caller sets the row selector separately. Changing only this predicate has no demonstrated effect on the row selector. The [numeric row](../weapon_hud/numbers.md) and [timed track](cue.md) use different player fields.
