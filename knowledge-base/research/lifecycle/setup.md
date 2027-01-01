# From an actor to a ready monster

Follow the pointer at owner `+0xE28` to the current state. Do not use the embedded offset as a replacement for this load. The [destruction path](members.md) has a separate reason to use the embedded layout.

## Place a constructed actor

1. J12-13513 asks the constructor for an actor. A null actor or null state stops further initialization.
2. J12-13794 searches three 12-byte rows. For each active row (bit 0), it compares the key halfword at row `+4` and returns the first matching index. A miss returns -1. The constructor wrapper truncates its key to one byte before the lookup. For example 0x181 can match 0x81 there. A direct search for 0x181 still compares the full value.
3. The array starts at quest `+0xAD64` in JPN and `+0xAD68` in USA and EUR. The word **before** the array holds the independent [bit-30 check](../partners/peers.md). A shared offset would silently mix two roles.
4. J12-16401 stores the low byte of the result, including 255 for a miss. The wrapper copies a three-byte stack argument and two independent scalar registers, selects phase five and sets the spawn marker. J12-16495 uses that phase and mirrors a word from the current state. The caller increments the stage modulo 256.

## Distinguish initial setup and rebuild

J12-16493 first discards invalid retained links and clears the completion marker. Stage zero becomes one, calls phase setup and requests refresh. Stage one needs a nonzero roster byte at `+0x1379`. A non-null optional species entry adds a registration with the current counter, then the counter increments. The rebuild, completion marker and copy of three words into the owner can still occur without that entry. The refresh on this path requires the spawn marker. Stages two and above skip both branches.

J12-16512 seeds selected fields earlier. Species 0x18, 0x53, 0x6E and 0x6F request four layers in this routine. The other tested inputs request two. One word at state `+0x143` clears four bytes, although stage consumers read only one. The independent active byte is at `+0x140`. Twelve sparse record resets leave holes at offsets 6–7 and 20–23 inside each record. The initial one at `+0x7EEC` can change during [family setup](../partners/pairs.md).

## Recheck

Use `place`, `advance` and `initialize` in [the lifecycle probes](../../tools/lifecycle_probes.py). They run the stock entry instructions with artificial actors. Counter wrap, duplicate keys, nonzero fill bytes and disjoint owner and state storage distinguish these paths. Construction, phase work, registration, layer allocation, other dependent initialization and selected virtual calls use test endpoints. Treat the copied word and triples as data until their consumers have been checked.
