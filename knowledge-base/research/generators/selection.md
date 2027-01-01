# How a request becomes a generator list

Start from the [owner setup](../owners/construction.md). J12-19126 checks for an EFL and a nonzero row count before J12-19138. Once inside, the owner can still lose every row. The original list in the file, the live resource array and the generator chain have different strides and different lifetimes.

## Ordinary selection

For row `i`, evaluate the concrete owner predicate at virtual +0xDC.

1. Read the word at live row +4. The array starts at the pointer at EFL +0x70 and the stride is 56 bytes. Reject an intersection with the manager word at +0x130 or the owner byte at +0x116.
2. The EFL payload pointer is at +0x68. Advance 16 bytes per directory entry. Shift its first word right by eight for the relative descriptor offset. A zero offset fails even with a nonzero transform ID in the low byte.
3. Compare the two descriptor mask words with the two owner mask words at +0x1C8 and +0x1CC. Each pair needs at least one matching bit. One matching pair cannot substitute for the other.
4. Only an accepted row reaches [the class switch](classes.md). Link the constructed node before calling its virtual +0x18. That call receives the generator, owner, source row and number of previous successes in R0 through R3.

The [predicate probes](../../tools/generator_probes.py) exercise 256 runtime-bit combinations, 512 paired-mask cases and three zero offsets per program. They use an in-range row every time. File validity and index limits must be checked earlier.

## Aggregate selection

A nonzero low nibble at EFL +0x7C can select a different route. Owner mask 0x20000 suppresses it. A related owner at +0x1D0 changes the pointer source and keeps the ordinary class selection. Otherwise bit 0x80000 is set. The builder counts eligible rows first. If one or more qualify, it requests just one 448-byte instance and calls the initializer with both indices zero. An empty selection fails.

This branch is exercised with synthetic options. Do not project its behavior onto a named effect without checking that effect's header. Follow [the compact transform stage](transforms.md) next.
