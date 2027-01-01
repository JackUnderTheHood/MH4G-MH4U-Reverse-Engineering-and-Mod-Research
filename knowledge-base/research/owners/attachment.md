# Parent, logical attachment and orientation

## Keep the coordinates separate

A packet travels through more than one coordinate space. The two controls below move a vector without changing any EFL payload.

| Packet fields | Owner destination |
| --- | --- |
| +0x59 is exactly one and +0x58 differs from three | +0x28 vector to +0x160 |
| Any other tested combination | +0x28 vector to +0x40 |
| +0x48 axis factors | +0x60 in either case |

With the concrete request table, its first virtual function supplies the switch. ORF012 through ORF015 record the related fields. The attachment stage then passes the parent through virtual +0x58 and stores the logical index at +0x34. The special value 255 is normalized by the caller. The setter itself accepts 255 and 256 distinctly. A remapped model joint or a later matrix can still change where the effect appears.

## Test the order before changing the axes

J12-14245 takes radians. The comparison uses an independently computed quaternion for each of 45 three-axis combinations per mode. Multiply the factors in the order below, store the scalar last and flip all four signs if the scalar is negative. The absolute component tolerance is 0.000005.

| Selector | 0 | 1 | 2 | 3 | 4 | 5 | 6 control |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Factor order | ZYX | YZX | ZXY | XZY | YXZ | XYZ | identity |

Test X, Y and Z together. A single-axis test cannot distinguish these orders. The result ends at the stored quaternion. For the GP ring also follow the [orientation evidence](../ring/orientation.md) and compare the same phase and view before changing slope behavior.

## Separate activation from refresh

J12-21484 receives a class in R3. The typed path passes class 1. For classes 1 and 3, bit zero of R2 can set the group override 0x40000 through J12-22244. Otherwise a clear bit one can add 0x4000. Bit 0x80 adds 0x200 to +0xF0 for classes 0 through 3. The tests start each combination with a known word.

| R2 bits for classes 1 and 3 | Bits at +0x274, in the same order |
| --- | --- |
| 4, 8, 0x10, 0x20 | 4, 0x20, 0x100, 1 |
| 0x2000, 0x4000, 0x8000 | 0x10000, 0x8000, 0x20000 |
| 0x400 before 0x800 | 0x1000 before 0x2000 |

With neither priority bit, class 3 also supplies 0x1000. Class 4 is the no-change control.

J12-19139 flows directly into J12-19140. Override 0x40000 forces bit seven on every member. Otherwise a nonzero mask 0x72 at member +0x10C suffices. The other enabling path needs mask 0x08 at offset +4 of the source descriptor, and either the owner parent or +0x1D0. Independent controls vary these inputs and check unrelated bits. No brightness value follows directly from this bit.
