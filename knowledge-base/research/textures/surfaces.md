# Check the height used for the allocation

The display setup at `J12-12378` receives a configuration pointer in R1. For a width of 256 and a height of 400, both primary descriptors can encode a height of 512. Flag `0x2000` preserves the shorter allocation. At four bytes per pixel with sampling option zero the numbers are as follows.

| Measurement | Value |
| --- | ---: |
| Requested primary storage | 409600 bytes |
| Size implied by rounded dimensions | 524288 bytes |
| Difference at resource +0x48 | 114688 bytes |
| Actual height at +0x4C | 400 |

The setup can subtract the difference from the backing address. Treating that adjusted address as the beginning of a full accessible allocation would overstate the usable range. The test replaces the allocator and translator and compares addresses arithmetically. It never tries to access the hypothetical extra rows.

## Bindings

The test crosses four input shapes with two color options, three sampling options and an optional surface bit. Options zero, one and two give primary size multipliers one, two and four. Half and quarter size refer to **each dimension** of the rounded secondary surface.

Two primary resources and three secondary resources each have a child view in the ordinary case. Option `0x20000` adds a sixth resource with source format nine. It changes index nine in the first and third 16-entry arrays. The depth pointer in the second array stays the same. Indices zero and one stay empty.

The cleanup path uses separate owning slots. In the six-resource case it requests four releases of each primary pointer, plus four single releases. Calling it again issues none. The release method is intercepted here. Repeating an address is expected when separate fields own references.

Use [the earlier projection case](../display/projection.md) and [screen transfer controls](../screens/README.md) when following an actual display configuration. The size tests do not establish anti-aliasing quality, eye selection or final visibility.
