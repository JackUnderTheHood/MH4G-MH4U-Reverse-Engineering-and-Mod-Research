# Visits, removals and the last tint

There are two opportunities to lose a particle before the owner color callback. Check them in order.

1. `J12-05820` clears the count at generator `+0xCA`. It checks bit two of `+0x0C` and the live head. Dispatch a motion pass, then dispatch an optional gain pass if any particles remain. An empty head at the end returns zero.
2. `J12-06299` walks the surviving chain and calls [the model update](../particles/colors.md) for each member. A failure moves the slot to the [free list](lists.md). The count still increases once for that visit.
3. If the [owner selector](callback.md) is nonzero, visit the remaining chain again. Pass one selected color and the corresponding fixed value. Mark the color as touched. A separate optional pass can follow when `+0xC4` and the head are nonzero.

## Smallest useful counterexample

Start a model with one live member, both scalar values equal to one and an additive step of −2. The color is copied first. The scalar then fails. The wrapper returns one, the count reads one, the live list is empty and the just-released particle keeps its last color. Changing the override word before the visit does not give the removed particle the new tint. In the surviving control the new tint reaches only the destination.

An empty chain **before** this loop instead leaves a zero count and a zero return. Recover the list pointers before interpreting a captured visit count as a number of visible effects.
