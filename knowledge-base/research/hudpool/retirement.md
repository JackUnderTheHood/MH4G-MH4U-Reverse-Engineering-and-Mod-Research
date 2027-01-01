# Acknowledging work and retiring links

A pending item and its primary link point back to one another. An update marks two lanes. Test both possible orders, 0 then 1 and 1 then 0. Clearing the first bit retains the pending link. Clearing the last one breaks the pair, repairs both list directions and returns the pending link to the common pool.

`J12-18922` can refresh a leaf or group first. `J12-18943` clears pending work without dispatching the writers. A text link does not itself submit the tested leaf or group writer. These are two work lanes. Their presence alone cannot identify a display or eye.

For replacement, `J12-18932` walks backwards from the last sibling and handles descendants before parents. The callback in the literal at entry `+0x10C` leads to `J12-18940`. It swaps node and owner, then enters `J12-18934` at `+0x54`, past the normal unlink phase. Treating that interior jump as another standalone remover would unlink a node twice. The direct controls also return a detached text pair and check each bank cursor.

`J12-18929` handles owner resources. Whole-bank retirement at `J12-19178` frees the paired streams and all pool backing. **Do not assume idempotence.** With two configured owners the directory becomes null while its count stays two. A second bare retirement reached a null directory read in a Japanese CPU control. The maintained three-region test checks the stale count and performs fresh initialization before a further release. Rebuilding a live bank already calls retirement internally. This sequence gives no evidence of a fault in an ordinary running game.
