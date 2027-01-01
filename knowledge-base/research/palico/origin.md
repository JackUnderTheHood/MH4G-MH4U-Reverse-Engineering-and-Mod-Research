# Direct Palico records

Start with `J12-16796`, then verify the [manager and slot](../companions/slots.md). The direct branch passes kind 3, an actor and mode 4 to `J12-19947`. It restores the same tag and actor at `+0x67` and `+0x68`. A value of four by itself cannot distinguish an immediate attack from an [inherited contact](../damage/source-recognition.md).

| Event offset | Direct case | Independent check |
| --- | --- | --- |
| `+0x07` | Byte from actor state `+0x27` | Changes while the actor stays the same |
| `+0x0C`, `+0x10` | Source pointer and kind 3 | Check original actor and effective owner separately |
| `+0x30` | Control word | Basic sampled result `0x708` includes the argument marker `0x100` |
| `+0x34` | Updated event serial | 59,999 wraps to zero |
| `+0x51` | Code 88 writes ten | Independent of the category test |
| `+0x66` to `+0x68` | Mode 4, kind 3, actor pointer | Check local typed slot and owner index |
| `+0x6C` | Result of virtual slot `+0x84` | [Motion halfword](../companions/actor.md), extended to a word |
| `+0x70` to `+0x78` | Three further words | All zero in this direct path |

In the isolated probe the virtual function supplies a controlled answer. A second fixture installs the real derived table, supplies one blank synthetic input and calls the common initializer, serial update, virtual method and argument writer. It changes each of the actor pointer, comparison key, motion and initial serial. The ownership fields survive a change to the motion value.

With option bit `0x10` set the control word also gains `0x8000`. Otherwise bit zero adds `0x20`. The optional affinity and addition switches have their own inputs. The disabled addition path clears two words and a halfword, even for a previously populated test record.

These controls end at event construction. They do not establish contact, remote identity, damage settlement or a rendered number.
