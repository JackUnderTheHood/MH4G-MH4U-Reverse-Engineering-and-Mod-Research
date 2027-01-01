# A matched material can still receive no parameter

The list at model `+0xF4` holds pointers. Its count is at `+0xF8`. Channel ID bits 22–29 and parameter count bits 0–8 share the word at material `+0x18`.

1. `J12-19225` matches the channel and forwards `s0` and `s1` to `J12-12413`.
2. `J12-24044` searches the 12-byte rows at material `+0x30`. A row must have type 1 in its low nibble. Its high 12 bits must equal the low 12 bits of the requested key. The first hit wins. Clear the low four bits of the pointer at row `+4`.
3. For key `0x109`, the writer copies the two floats into the target at `+0x0C` and `+0x1C`. A miss skips both writes.

With a matching channel and an empty list the first call still returns one. In a replacement test, check both target words and a no-match control. Keep CPU mutation, shader use and the image as separate observations.

## Part attachment

`J12-16576` updates the part reference even without an owner. States 1 and 2 also set bit 24 of the owner word at `+0x238` and pass the part to `J12-16553`. That helper checks ownership and sets bit 16 of part `+0x98` along a parent chain. A byte value of 255 ends it. Validate the chain before use. The test covers three related parts and an owner mismatch. It does not infer the final pose.
