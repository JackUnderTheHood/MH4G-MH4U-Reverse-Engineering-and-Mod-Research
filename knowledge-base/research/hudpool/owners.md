# Registering and replacing a HUD owner

Treat a key, slot and address as separate values. The caller gives `J12-19180` a manager, a relative slot and the address of two identity words. `J12-19188` returns a pointer only for a position below the configured count. With two slots the controls cover 0, 1, 2 and unsigned minus one. A managed ID from a different layer is insufficient to select a valid slot.

On replacement the manager retires the old links, detaches the owner, returns the slot and then initializes the replacement. The probes start with a real pair, verify an out-of-range attempt leaves it intact and check that the valid replacement publishes the new identity with no children. An unchanged address does not preserve the old identity.

The owner keeps a primary chain at byte 8 and a pending list at bytes 12 and 16. The word at 20 points into the manager's seven-pointer table. Priority packs five and eight bits above the low 19 bits. The per-owner reference count occupies a single byte. A supplied 256 becomes zero and 513 becomes one. Keep authored values within the representation.

`J12-18927` takes two links, one text payload and one transform. `J12-18915` appends the pair and marks both lanes. These tests have spare capacity in all three banks. A caller needs to account for each dependency before creating a text pair. See the [earlier owner audit](../renderer/hud-ownership.md) for why copying references alone cannot establish their lifetime.
