# Where the request goes after decoding

The working held word, working edge word, resolved buttons and three command words answer different questions. The decoder can set several outputs for one button. The [snapshot](snapshot.md) can then remove part of that result.

| Input condition | Selected observation |
| --- | --- |
| Working edge `0x40` | The [roll helper](directions.md) sets primary mask `0x10` independently of the delayed resolved flag |
| Held `0x40` | Auxiliary mask two. Without the hold this particular pair selects four |
| Session option 17 equals one and edge `0x8000` | The decoder adds bit zero to the edge and request masks to the command words |
| Edge `0x20` | The actor predicate can select one of two primary masks. Work `+0xE8` bit zero can suppress this choice |
| Edge `0x200` with held eight | Duration through 18 can suppress primary bit one. A separate set of masks still appears |
| Work `+0x59D` nonzero | Additional requests, including bit 29 in the command bank when the weapon kind is one |

`J12-19533` looks up a command number as a bit in a word bank starting at body `+0x3E4`. The probe tests every index from zero to 95 against a bit in each of three words. This does not license unbounded reads.

## A later action can still refuse it

`J12-19743` reads the active table at work `+0x100` and the corresponding cache at `+0x10A`. The tested table stride is 22 bytes. Family 255 ends the list. A matching family and action returns the truth of the **corresponding row byte**. A positive work scalar at `+0x140` rejects the table. The combination of row `+6` mask `0x8000` and `+0x0E` mask `0x4000` can reject a row while the scalar at work `+0x144` is positive. Reusing a stale cache can activate the wrong row after a table change. Review [the command overlay](../valor/dispatch.md).

The later latch at work `+0xE8` mask 16 depends on the weapon predicate, exclusions and two further blocker bytes. The action exception at `J12-19347` distinguishes class zero codes 145, 146 and 147. For 145 and 146 with option two, a method result of 526 and a successful timing check are required. Tests supply the motion and crossing answers. They verify the branch only.
