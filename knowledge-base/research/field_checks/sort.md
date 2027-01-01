# What reaches the sort key?

For the GP ring, a signed bias can separate two equal CPU depths. First identify which path writes the key. The two branches of J12-12250 studied here can produce an equal key for depths sixteen units apart even with distinct input matrices. Changing the bias alone cannot distinguish those paths.

## Reproduce the contrast

Use the [private inputs and pinned tools](../../../docs/development-environment.md) from the checkout root.

```sh
python -B knowledge-base/tools/sort_blocks.py --config ../private/local.json
python -B -m unittest discover -s tests -p test_sort_blocks.py
python -B knowledge-base/query.py --id WCF106 --details
```

The first command runs 584 bounded calls per image, listed below. The second checks the formulas with synthetic data only. The [probe](../../tools/sort_blocks.py) locates independent spans in each program and checks each direct call to the [aligned view reader](matrix.md). It injects synthetic registers and stack arguments at the local start. It stops immediately after the store, before the following state changes. The original surrounding functions are not executed in full. The register names apply at those internal positions only.

| JPN listing and start within it | Input that selects a path | Last store offset | Calls per image |
| --- | --- | --- | ---: |
| J12-12248 +0x598 | Upper byte below 255, or 255 and old low bits equal 8 | +0x7C8 | 282 |
| Same | Upper byte 255, old low bits equal 6 | +0x838 | 7 |
| Same | Remaining values at 255 | +0x5D4 | 30 |
| J12-12250 +0x57C | Below 255 with sentinel | +0x674 | 107 |
| Same | 255 with old low bits 8 and sentinel | +0xA18 | 75 |
| Same | Either of the last two choices without sentinel | +0x6C4 or +0xA68 | 14 |
| Same | 255 with other low bits and sentinel | +0x768, +0x8A0 or +0x93C | 38 |
| Same | 255 with other low bits without sentinel | Same three stores | 31 |

The upper byte comes from the word reached through stack +0x90. The old low bits are the bottom five of draw +0x1B8. The sentinel check compares stack +0xA4 with the word 32767. It applies to J12-12250. A path that skips the matrix can still write a new key.

## From position to depth

Use R4 as the draw context and R5 as the origin at entry to a local block. Add the three floats at draw +0xE0 to the three at origin +0x30, component by component. Load a pointer from draw +0x420 and clear its low nibble. Read a, b, c and d at +8, +24, +40 and +56 bytes from that aligned address. With the translated position x, y, z, the signed depth is the truncation toward zero of the negative of this sum.

```text
(b * y + c * z) + (a * x + d)
```

Keep the operation order and single-precision rounding. A cancellation test uses x = y = z = 1, a = -1, b = 2^25, c = -2^25 and d = 0. The observed depth is one. A sequential sum can lose the first term. The probe observes the float immediately before conversion and its signed integer bits afterward. Only finite inputs within signed conversion range were studied.

Clamp the integer to 0 through 32767 and subtract it from 32767. Call the result I. In each formula below, store the payload shifted left five bits with the old bottom five bits restored. All word arithmetic wraps at 32 bits.

* **J12-12248.** Add the word at render context +0x70 to I shifted left twelve bits. Interpret the result as signed, clamp to 0 through 0x07FFF000, then combine with stack +0xC using bitwise OR. The render context is reached through stack +0x5C. The control word at the object reached through stack +0x98, offset +4, selects a later lookup. Bits 3 and 4 change the selector retained in R3. Every tested fork still reads the bias. At depth zero, a positive bias can saturate. A large positive word can also wrap across the sign bit before the clamp.
* **J12-12250.** Combine I shifted left twelve with stack +4 using OR. Keep sixteen bits, then add 0x80000. Only four bits of I survive. Neither of the two matrix branches reads the bias word. The unsigned alternative clamps the supplied number at 32767 and uses an inverted shifted value with a lane marker.
* **Control case.** At upper byte 255 and old low bits 6, test bit 15 in the word at R7 +8. J12-12248 keeps bits 8 through 15. The sentinel path in J12-12250 keeps bits 8 through 14 and supplies its own upper marker. Toggling bit 15 separates those rules.

The fixture checks every store outside the stack, both adjacent words, all matrix coefficient reads, a competing matrix and inline decoys. It varies the origin, the draw position and all pointer tags. The [historical comparison](../ring/materials.md) remains a separate observation. We did not identify a live path for a particular layer, reproduce the donor image, submit a list, or observe pixels in this test. A local key cannot establish the reason for a brightness difference.
