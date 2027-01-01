# Distinguish the roster sweep from deactivation

The cleanup code uses three different identities. A roster position identifies the current actor, a saved key identifies a stored row and a signed lookup key identifies a node. Reuse can change the actor at the same position.

## Sweep and remove

J12-13546 checks positions 0 through 31. Empty, inactive and stage-two-or-later entries are skipped. The [handover gate](handover.md) can also defer work. If the second check still passes, the sweep asks for a spawn record. It then **reads the slot again**. A nonzero stage on this current actor enables virtual slot `+0xD4`. Flag cleanup, handle cleanup and the request to remove the actor follow.

The [replay](../../tools/lifecycle_probes.py) replaces one actor during the spawn-record call. Only the replacement loses its three handles on that path. This tests the reload. It does not say that a real spawn-record call always substitutes a new actor.

## Three handles and two kinds of list

J12-16226 checks state `+0x7A48` and the two auxiliary handles at `+0x1BB0` and `+0x2A78`. A whole word of minus one bypasses the lookup. Otherwise the **signed low halfword** is used and the word is invalidated even after a miss. J12-11429 walks the first matching signed key. J12-11442 repairs both neighbors, checks two tagged pointers, clears them and decrements the count only on an active unlink. Duplicate keys can therefore select different nodes on successive calls.

In a separate list, J12-22075 takes bits 3 through 9 of a member word. All 128 patterns were tested. Only 127 skips the group-manager tail. J12-12552 detaches the indexed member and sets its group to 127. The two link offsets differ from the signed-key list. Lock, secondary membership and service calls are test endpoints.

## Deactivate

J12-16492 first processes the embedded resource, an optional reference and the two auxiliaries. Then it clears the active byte. Bit zero at `+0x1B4` allows a manager call after that store. Finally an unheld owner tag one or two becomes three. J12-02708 has the same transition on another object but always calls a virtual slot as well. Identical early instructions alone cannot identify these two endpoints.

Activity, a low tag, the held bit, the lifecycle stage and roster membership are separate observations. No one of them identifies a kill, capture, retreat or rendered disappearance.
