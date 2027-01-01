# Separate pointer reuse from payload selection

The [historical consumer investigation](../renderer/consumer-packets.md) describes several captured packets. The controls here replay isolated inputs on three regional images.

## Three roots

`J12-21244` caches its input pointer at consumer `+0xC98`. On a miss, it uses three distinct roots at packet offsets 8, 12 and 16. Bit eight of the word at offset four selects the third root's `+0x34` or `+0x54` block. The selected first word can change the middle output values. The table byte displacement is `(flags >> 10) & 0x3FC` with a decimal shift count.

The output reserves 34 words and skips positions 9 and 19. The sweep uses two bases, four low-bit cases, eight table positions and two extra flag combinations. An in-place change followed by the same pointer produces no writes on this path.

## Compact vectors

`J12-21255` compares the entire packet pointer first. If it changes, its descriptor and individual dependencies can still match the cache. The vector control uses slot seven. It varies displacement, vector count and the low nibble of the selected pointer.

| Source | Controlled result |
| --- | --- |
| Low nibble zero | Start at the requested word displacement. A count of four transposes a four-by-four group. The other tested counts preserve linear word order. |
| Nonzero nibble | Clear the low nibble, ignore the tested word displacement and cap vectors at six times the tag. Transfer blocks of at most 128 words. |

Both cases reserve a final unwritten word in each block. Compare with counts just below, at and above 32 vectors. The probe also checks requests of 127 vectors and the maximum nine-bit displacement. The tag case does not give permission to dereference a misaligned host pointer.

## What reuse suppresses

A repeated packet pointer produces no writes. A distinct packet with the same child pointers and unchanged dependencies can still append two words in these controls. The optional raw prelude adds a different amount. A byte count, a pointer identity and a change to the same memory represent different experiments.
