# Recover the actor behind a roster slot

Follow the [earlier life cycle](../monsters/objects-lifecycle.md) and the [controlled factory run](../../tools/family_probes.py). The new experiment starts from the Japanese factory and common constructor. It recovers a unique executable span for each in each program, checks the local switch and follows the actual constructor calls. The regional comparison table is not an input.

## From selector to owner

At J12-13585, R0 supplies the manager, R1 the raw selector, R2 the argument record and R3 the key. The first free slot among 32 becomes the candidate. If R3 is 65535, the key is 60000 plus the slot. The tests vary the number of occupied slots and alternate between a generated key and an explicit one.

- Each of the 124 selectable values is exercised with a successful allocator and a null allocator. The test records the requested byte count and alignment. It checks the returned owner, first available slot, count and guard data. Separate calls cover an already full roster and raw selectors 124 and 255.
- Every successful path reaches a derived constructor and then the common initializer J12-16538. The controlled base services return their input address. The shared part sets the state pointer, active byte, primary and secondary bytes, roster slot and key. It clears the references at +0x57C, +0x580 and +0x584.
- Derived construction replaces the initial table pointer. A separate call to the derived entry checks the same result for each selector. Three common calls isolate the first, middle and last test positions. The combined launch count per region is 378, including 251 from the factory.

## Read the state safely

Use the manager's current slot at +0x18 plus four times the index. The count at +0x98 cannot tell whether an individual slot still holds its former actor. Read the state pointer from owner +0xE28. It initially equals owner +0xE30 here. Reuse, deletion, callbacks and a different class require a new check. The initial key also cannot distinguish every lifetime.

The tests use synthetic addresses, a secondary lookup value of six and a zero default vector. They do not initialize the full game world. A returned object does not demonstrate a visible spawn or a working action. See FCF001–012 and [the method index](methods.md).
