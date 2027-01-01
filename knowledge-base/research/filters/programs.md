# Trace a filter preset to the selected program

J12-02281 initializes a leading word and 32 blend tokens. In all three programs the low twelve bits select 30 distinct slots. Presets 12 and 14 share one, as do 28 and 30. Presets 0 and 15 select 319 and 345 respectively. This identifies two different bindings. It does not prove an image difference.

## Check the index before interpreting a token

The [draw method](gradient.md) takes the low byte at +0x40. Values 33 and 255 select preset one in the test. Values 256 and 257 become zero and one. Exactly 32 does something different. Replacing a separate synthetic word immediately after the initialized tokens with each of two test values changes the selection to match it. Keep preset inputs within **0 through 31**. No observed game scene is claimed to use 32.

## Follow the two lookups

1. The blend token selects a word from the context table at +0x210. The selected pointer appears at +0x160.
2. A separate shader token and variant enter J12-11687. The low twelve bits of the token index eight-byte descriptors through context +0x10. J12-21294 adds the variant to the descriptor's base index and reads a program pointer through the manager.
3. The context receives the program pointer at +0x1A0 and three words from program +0x48 at +0x194. The top two flags in the program word select between context values and built-in defaults. The context marks +0x188 bit zero.

Repeating the same token and variant skips the resolver in all 36 controlled combinations. The variant is the byte at +0x1BD. Replacing the entire +0x1BC word just to change [camera pass bits](sampling.md) would also change that byte. Check cached state before attributing a missing lookup to a missing resource.

The program array, observer and service endpoints in [the probe](../../tools/filter_probes.py) are synthetic. No shader binary, vendor table contents or GPU output is distributed here.
