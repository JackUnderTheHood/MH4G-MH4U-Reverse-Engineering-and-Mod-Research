# When a monster takes the largest score

J12-15944 has three byte pointers in R1, R2 and R3. Read the incoming class, search mode and argument before the call. On a normal completed search the same locations receive a type, mode 2 and an index. A failed hunter search in the fixture returns the triple 1, 2, 255. Test the index before using the type. See SCF038 to SCF041.

## Score and distance give different answers

Use four hunters with scores 70, 5, 80 and 10 at distances 100, 40, 300 and 150. Put the second reference point at 300 on the same axis. Set all four eligibility bits. Provide valid roster and area results. Keep the other filters off.

| Mode | Tested rule | Example |
| --- | --- | --- |
| 0 | Require at least S+0x294 and compare the remaining scores | Slot 2 has 80 |
| 1 | Compare the measured squared distances | Slot 1 is closest |
| 2 | Leave the supplied triple intact in the tested case | The caller can give an index directly |
| 3 | Compare scores inside a radius around S+0x198 | Argument 1 gives radius 100 and admits slot 0 exactly on the boundary |
| 4 | Compare scores inside a radius around S+0x188 | The second origin coincides with slot 2 |
| 6, 7 | Choose a closer candidate subject to the respective radius | Argument 1 gives slot 1 or 2 depending on origin |

Modes 5 and 8 can load another reference. Those paths need a valid owning object. The other radius paths use the argument byte times 100 and square it. J12-16169 writes squared separation. When its own control equals three, the middle coordinate is ignored. This control is internal and has a separate numbering scheme from the caller's search modes.

## A tie can depend on an earlier, lower score

On the tested primary score loop, a new maximum replaces the saved index. Equal values increase a counter. The returned sample modulo the counter plus one determines replacement. A zero remainder replaces. The counter starts at zero for this scan and survives a later higher maximum.

With scores **5, 5, 8, 8** and a fixed sample of two, the first tie uses divisor two. Slot 2 then takes the lead. The last tie uses divisor three, so slot 2 stays selected. Resetting the counter at the new maximum would instead select slot 3. The replay crosses four score patterns, all 16 eligibility masks, two floors and four controlled samples. It checks the number of random calls as well as the output. That gives 512 cases. The native random distribution remains outside the experiment.

## Three registries

The search has different rules for hunters, two secondary actors and 32 peer slots. The mixed cases compare one eligible member per registry with deliberately unequal scores. Class 4 could return any of the three. The peer-only cases vary species equality, area, action exclusion and an exclusion list behind the requesting actor's record. Each can prevent selection. The secondary branch also has retained state at +0x79AD and +0x79AE. Do not transfer the primary tie formula to those branches.

The [threshold fallback](../selection/thresholds.md) is a different selection. Its first qualifying lane can be passed straight through mode 2. The [descriptor experiment](descriptors.md) tests the connection. Neither search implies sustained ownership, a particular attack, contact or HP loss.
