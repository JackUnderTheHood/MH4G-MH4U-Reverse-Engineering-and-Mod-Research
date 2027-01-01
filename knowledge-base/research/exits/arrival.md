# A room can be reached while the destination is still pending

At J12-15889 the actor already has a proposed next room and a goal. A write to the current room at +0x14C establishes a change in state. It gives no timestamp for a visible crossing. The [route calculation](../ecology/routes.md), [residence data](../ecology/residence.md) and [controlled publication](../../tools/exit_probes.py) cover different steps.

## Read the bytes in order

The entry copies three position components from +0x198 to +0x150, then a zero. It saves the old room at +0x200 before writing +0x201 to the current room. An old-room match against the scene context can invoke a separate service. Passing one in R1 later replaces the saved room with 255.

| Condition after publication | Next room +0x201 | Goal +0x202 | Request fields |
| --- | --- | --- | --- |
| Goal is the room just entered or 255 | Entered room in the fixture | 255 | Clear +0x1EE, reset +0x1F1 through +0x1F4 to 0, 0, 0, 255. |
| Goal is another room | Result from J12-16426 | Original goal | +0x1F2 clears. Other request bytes survive in the fixture. |

In the completed case an outstanding explicit request for this room loses its low flag bit and the room becomes 255. The ordinary branch requests target type six with 254. Type nine avoids that request. On a further leg, type nine instead carries the new room and a byte from +0x27C to J12-15864. This use of +0x27C is specific to the descriptor. The historical pressure filter used a different byte at +0x27E. See [the target fields](../scores/descriptors.md).

## A test that distinguishes two possible orders

Take a six-room graph with room one as the new room. Room five is three steps away. Rooms two and three tie as the next hop. Give the actor a stored draw of zero or one and set the incoming draw lane to one. If the room reset came first, both runs would use the same new draw of 176. Instead, the selected neighbor changes from two to three, then both runs store 176. The current hop consumes the prior draw.

J12-16120 reads the refreshed room values. With a specific synthetic room row, +0x36C through +0x378 become 77, 31, minus nine and zero. A pending peer result at +0x7E70 adds 5400 and 3600 to the middle pair before clearing. The entry also clears +0x7A34 before the controlled call to J12-16314, which chooses 2700 or 3600 in these runs. The separate wait at +0x1F8 becomes 1800. Scene thirteen also reloads +0x79A4 in the isolated test. These values remain native counter units.

XGF031 through XGF037 include 96 isolated publications and 48 calls with the real route, room reader, draw and timer functions in each title. External scene services, callbacks and descriptor operations are intercepted. A synthetic graph tests decision order. The [stock graph survey](../ecology/field-graph.md) separately tests routing over actual data.
