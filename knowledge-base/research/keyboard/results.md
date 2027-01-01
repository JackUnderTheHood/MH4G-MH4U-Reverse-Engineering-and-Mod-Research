# Following a game text result

Start at [the original editor study](../appearance/text.md) and AF261. Confirm the game object first. Its keyboard pointer is at `+0x2F18` on JPN and `+0x2FBC` on USA and EUR. Four bytes later is the byte cleared at the start of the poll. The limit is at pointer offset plus eight and the destination begins at plus twelve. These last two are game members. Do not follow the keyboard pointer to reach them.

1. The game calls virtual slot `+0x1C` on the keyboard. KIF001 can skip an update when the controlling manager has a zero word at `+0x50` and a nonzero byte at `+0x57`. Otherwise it resets the current reply, checks the state and offers input to its children. In the waiting state, an absent panel or a zero presence word (KIF002) releases the pending reply. A consumed input bit matters even if every child was called.
2. No keyboard or a polled code of one gives a negative return. Other nonzero codes set the game byte and return zero. Code zero enters the descriptor path. The game gets this data through the shared keyboard pointer. Verify that it still belongs to the open editor.
3. KIF004 reads three byte offsets relative to the pool at `+0x478`. Minus one becomes null. The temporary descriptor spans 24 bytes, including two untouched bytes at offsets 18 and 19. A negative status prevents copying. KIF005 reads the third pointer at descriptor offset 12.
4. The copy count is in UTF-16 units. A short source gets zero padding. An exact fit and a truncated string can lack a terminator. Even a zero count with an absent source can clear the first unit. Reserve writable space and bound any later scan. A missing destination fails. The stock poll accepts text when it finds a unit other than U+0020 or U+3000 before the terminator. A successful helper call alone does not establish that the game accepted a name.

## What the replay covers

[The CPU checks](../../tools/keyboard_probes.py) resolve virtual method pointers from each stock image and check call targets. The Western poll has a shorter address calculation before the shared body. The tests vary state, panel presence and input masks, then run four complete poll controls per region. They compare copied bytes including guard space, the sign of the status and blank versus mixed input. Only bounded, terminated buffers are used for the game scan. Separate direct copies measure full and zero counts.

KIF003 also walks synthetic queues with zero through five children. State 10 removes a child before the virtual release. The two updates, unlink and release are call boundaries. The test checks order and arguments. It does not test lifetime management in a running game.

KIF009 updates the composing text and counts down the reveal timer. A timer of one falls through into KIF008. It compares the unit before the caret on either side of expiry using KIF006. A visible change can invalidate the line through KIF007. An exposed character, an empty prefix and a line feed give controls where this update is unnecessary. The line starts are halfword indices. The first dirty line can only move earlier.

The edit poll hook is inside AF261 at `+0x04`. The controller detour is inside KIF001 at `+0x98`. Recheck the displaced operation at each location independently of the entry grade. See [the candidate path](candidates.md) for the separate JPN strip.
