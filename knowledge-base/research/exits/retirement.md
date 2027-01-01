# When does a monster actually leave the roster?

Look for a slot clear and a matching change to the manager count. A marker, a completed action and a waiting spawn record each answer a different question. [The older observations](../monsters/small-monsters.md) can now be followed through the [stock ARM tests](../../tools/exit_probes.py). XGF001 through XGF030 cover the path.

## Enter at the right instruction

| Historical range | First entry | Second entry in the same range |
| --- | --- | --- |
| J12-15845 | Set state +0x557 to one. | +0x10 writes two to +0x7984 when the species qualifies. |
| J12-15834 | Scale and adjust a component. | +0xFC dispatches according to +0x798A. |

Do not redirect the start of either range to change retirement behavior. All three titles have these separate entries. Of selector numbers 0 through 123, the marker writer skips 81, 84, 85, 86, 87, 104 and 123. The same seven numbers return early in J12-16163 even with the marker forced. The list alone cannot classify a species as large, small or auxiliary.

In the first entry of J12-15834, J12-15823 supplies the product of two floats at +0x1B8 and +0x1BC. J12-16005 divides that product by a species value. The first result fills three components at owner +0x60. The second multiplies a damped term before adding it to owner +0xD14. At a step of one and an initial magnitude of exactly 100, five is removed. At 128 the reduction is ten percent. State four and a separate flag suppress damping in the tests. The output is insufficient to determine a hitbox or world axis.

## Follow the actual calls

1. In mode zero, the dispatcher reads +0x7984 through J12-16117. Two selects reason one in J12-16163. The other tested values set +0x1C6 and return. Mode three selects reason zero. Mode five selects reason two.
2. For reason one, J12-13545 searches up to 128 records of 128 bytes. It accepts the first active row with the actor key. The probes cover the first and last rows, an earlier different key and a duplicate later key. On a hit the row takes the previous room, an HP sample and additional state. Two publication bytes clear. Watch the key at +0x18 and the actor key at state +0x1C4 together.
3. On the ordinary branch, even marker one can put a matching record into state four. The dispatcher has the stricter requirement above. J12-13493 can run after that update. Both paths preserve states three and four. The tests preserve an existing 7.5 delay there. Elsewhere a signed 4800 at the parameter source becomes the **float** 4800 at record +0x1C. See [the earlier signed controls](../regions/cpu.md).
4. J12-13586 can call a method at +0xD4 and always makes two cleanup calls on this path. It falls through into J12-13587. With index below 32 and a populated slot, the latter calls the current occupant through +0x40, clears the slot at manager +0x18 plus four times the index and decrements manager +0x98.

A useful negative control supplies an old actor while the same index already points to a different actor. The method receives the replacement. This demonstrates why an external observer must reacquire the slot before acting. It does not establish that native play supplies stale arguments.

## What survived the experiment?

Forty controlled dispatches per title kept HP at 125. With a matching ordinary record, marker two and mode zero, removal and a stored wait both occurred. With a missing record and a simulated quest lookup returning null, removal still occurred. Mode five marked a matched record at +0x0E with three. The test keeps the action and cleanup services under control. It cannot establish quest rewards, death attribution, a capture result or the timing of repopulation.

The [plugin policy](retreat.md) may shorten a specific wait after a surviving actor retires. Keep that decision separate from the stock behavior above.
