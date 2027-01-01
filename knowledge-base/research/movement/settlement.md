# What the released moving-item callbacks decide

The [linked test](../../tools/movement_policy.py) uses four independently built images, six region/platform profiles and synthetic actors. The 4,739 direct calls in each profile cover both saved-frame callbacks and linked helper functions. Each profile is checked on its own. No emulator, gameplay clock or graphical output is involved.

| Policy or helper | Cases | Boundary |
| --- | ---: | --- |
| Actor identity | 98 | Fourteen class entries and controls for pointer, type and ownership drift |
| Command installation | 6 | Empty, owned and foreign pointers under both requested states. Uses the actual native initializer |
| Initial dose | 3,800 | Five item/timing inputs, doses 0–151, five ownership, palette and call-site contexts. Stop at the original HP entry |
| Motion binding | 240 | Secondary channel, eligible overlay, source clip, terrain phase and current owner |
| Rate | 135 | Primary pose versus secondary frame, short interval fallback and skill rate |
| Gulp request | 96 | Prior cue, gesture, code, argument and ownership. Stop before playback |
| After-item request | 4 | Only the settling owner bypasses the original path |
| Acknowledgement tick | 360 | Pending bar, direct or scheduled identity, stale serial, row limit, kind and current active byte |

## A pending dose is not HP

For items 8 and `0x301` the first share is the integer part of three fifths. For 9 and `0x302` it is three tenths. The remainder stays pending. A different item, dose above 150, wrong caller or wrong owner must pass the original amount onward. Follow [the earlier item history](../qol/03-item-flow.md) and the actual HP writer before stating how much a particular character recovers.

## One visual control, several owners

When the bar acknowledgement clears, the tested code can stop the matching star generator on the owned recovery effect. A stale serial, missing scheduler membership after a lost slot, wrong node identity or excessive row count blocks that change. The [ownership study](ownership.md) covers the fallback. Observing the changed activity byte establishes no final pixel, brightness or duration on hardware.

See MVF066–069 in [the findings](findings.tsv).
