# Arena title transport

`J12-17421` supplies a group key, a node key and an optional address for a UTF-16 string. `J12-21553` performs a typed lookup and reserves an eight-byte handle. The service stores both the owner and node and updates the node's auxiliary word. Missing groups, missing leaves and a full local pool all skip the update. A successful lookup reaches the [direct text path](../typeset/inputs.md) and returns the borrowed slot.

`J12-18957` sets or clears the style word's bit 28 and bit zero of the linked group basis together. In this wrapper a successful lookup enables both. The copy helper `J12-21081` reserves the final two bytes for a zero. The wrapper gives it 128 bytes, so at most **63 UTF-16 units** reach this request. Byte count including the terminator, accepted steps and transmitted units are different measurements.

The synthetic test splits the capacity just before a surrogate pair would fit, then gives it enough space. The pair remains intact. The source is assumed valid. This does not make the helper a Unicode validator or establish a general limit on quest names. The earlier [glyph experiment](../display/menus.md) addresses a different question about the resulting text.
