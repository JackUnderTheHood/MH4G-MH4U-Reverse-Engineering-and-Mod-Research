# Full bags and item requests

J12-20169 receives the player, item ID, source and flags in R0–R3. Stack arguments carry the amount and a spill option. Its request record is mutable. Recover the record from this entry on each build. Never treat it as a serialized save object.

1. An occupied request or a conflicting source under a positive source guard returns −1. Other unsupported destinations can write the mode byte before returning −1.
2. System mode one selects the actor pouch. Mode two passes the current character to the saved-pouch helper. See [the two layouts](bags.md).
3. Normal additions can request different message codes depending on flag bits. A full ordinary pouch can stage the player, quantity, key and both bank addresses. Page width is eight. A 32-row bank with the extra eight gives five pages. A 24-row bank gives four.
4. A carried key, such as 0x30F, bypasses that ordinary choice. The outcome can still be 5, with no busy byte and no selection setup. J12-11716 supplies the same predicate used by [gathering](../qol/02-gathering.md).
5. When optional box handling is requested, the actor route clears that option. The saved-pouch trials feed controlled remainders to the insertion call. Values unequal to the requested one yield 6 in those trials. This does not simulate an actual box write.

For a regression, compare a full bank of unrelated keys, one capped row, an ordinary empty slot and the carried case. Record the returned code **and** the busy byte, destination, selected item, page count, helper calls and modified rows. The [bounded replay](../../tools/inventory_probes.py) stops before any screen or save operation.
