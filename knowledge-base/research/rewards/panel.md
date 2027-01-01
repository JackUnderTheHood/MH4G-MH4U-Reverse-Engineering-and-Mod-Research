# Five actions on two native layers

The result menu combines a three-row and a two-row group. A fifth visible action does not imply a fifth freely selectable cursor position. With items left, Q21 uses four choices. On an empty page the game can take the existing Finish path. The [linked checks](checks.md) start at the supported menu stage and exercise both pages.

## What each native operation owns

| Entry | Operation | Control |
| --- | --- | --- |
| J12-20087 | Move the signed cursor and request cue 5 on change | Both pad words, both directions together, edge rows and wrap off/on |
| J12-11164 | Forward one of two label providers | The fifth branch of the six-way dispatcher resolves five similar prefixes |
| J12-18863 | Mirror one tint word to the model and its linked child | Existing cache versus deferred refresh |
| J12-25621 | Change group bit zero and dirty the group | Preserve the other bits |
| J12-18921 | Insert or unlink a layer in the visible list | Every permutation of four layers, including a tie and repeated calls |
| J12-04672 | Route a result cue through the active child | Missing pointer suppresses the audio delegate |

J12-18921 reads membership from bit ten at `+0x44` and priority from the upper 14 bits of the same word. A new layer goes before existing equal priorities. The owner holds the first layer at `+0x20` and the last at `+0x1C`. Check both ends, each neighbor and the removed layer's cleared links. These CPU data structures cannot resolve a GPU draw-order question on their own.

## Why the timer moves once

The callback changes a child of the timer group, not the outer Y value renewed by the native UI. It moves the child up by 36 and positions the tail 54 above the main Y coordinate. The background dimension changes from 77 to 113. The reset case verifies ownership, the expected geometry and a counterexample in which another change to 59 survives reset. Never reinterpret a background dimension at `+0x24` as the visibility word of a group with a different model type.

RWF009–014 and RWF030–042 provide [entry and field records](findings.tsv). Text shaping, menu language and the final sound delegates have separate test boundaries.
