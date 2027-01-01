# Pane search, reserved keys and the returned handle

`J12-18926` takes a destination pair in R0, the layout owner in R1 and the address of a key in R2. It searches from the list at owner `+8`. A match is only the first test. If the low byte at node `+0x10` is nonzero, both destination words become zero. A word of 256 passes. A word of one fails.

The search uses a key at node zero, the next sibling at `+0x14` and first child at `+0x20`. The entry `J12-26118` can skip descent when the first child carries the reserved key. The helper `J12-26116` is called only after that check. A direct call starting from the parent of a reserved child can still see a later sibling that the outer traversal never visits.

The [synthetic tree](../../tools/lexicon_probes.py) has an empty-root control and three nested child levels. It also includes a key that exists outside the connected tree. Compare the search result with the two-word handle before tracing the [name request](names.md). A returned node alone cannot establish which text reached a visible frame.
