# Which monster state record is prepared

`J12-15880` takes the owner in R0, selector in R1 and argument in R2. Require the session byte at `+0x5D` and a spawn key other than 65535. Calls that fail either test return before a local record is prepared. The selector table contains eleven entries. Zero and eight return. Values outside the table return too.

The [offline checks](../../tools/signals_probes.py) intercept the service that would receive a completed local record. They use synthetic memory only. They establish the caller's writes and branches up to that boundary. They do not test a receiving system, delivery or the effect on another actor.

## Bodies measured from their inner header

Every body starts with the key at current state `+0x1C4`, then bytes from `+0x7989` and `+0x1C2`. The first payload byte follows those four bytes. See [outer headers](headers.md) before counting the total.

| Selector | Body bytes | Additional information |
| ---: | ---: | --- |
| 1 | 148 | [Long form](large.md) with two target descriptions |
| 2 | 108 | [Compact form](smaller.md) with species-dependent amounts |
| 3 | 6 | Byte at `+0x7E19` and zero |
| 4 | 10 | Unsigned conversion of 100 times the scale at `+0x1BC`, narrowed to 16 bits, then the low argument byte and three bytes at `+0x414` |
| 5 | 8 | Argument byte, zero and a halfword chosen below |
| 6 | 6 | Argument and zero. Reset `+0x7E54` and increment byte `+0x7992`, wrapping at 256 |
| 7 | 6 | Argument and previous seat. Reset the same scalar without incrementing the byte |
| 9 | 20 | Position in X, Z, Y order followed by the word at `+0x1AC` |
| 10 | 32 | Raw species 98 only. Read four twelve-byte work rows from the pointer at owner `+0x8D88` plus 80. Emit four words, then four halfwords, then four bytes |

Selector five accepts arguments one through four. They select a cooldown byte, the sign-extended request byte at `+0x7987`, a timer divided by 60 before unsigned conversion, or the combined halfword at `+0x7AB8`. For the last one, [blast accounting](../ailments/thresholds.md) uses separate slot and marker bytes. A wide read alone cannot justify combining them into one gameplay value.
