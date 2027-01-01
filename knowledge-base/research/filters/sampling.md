# Follow the 2D anti-aliasing and stereo choices

Keep three questions separate. Which view is active, which sample offsets does it use, and which draw commands does the target actually receive?

## Select a viewport

J12-19020 uses rotated coordinates. With the lower surface present the tested upper rectangle spans 240 by 400. On the lower side it starts at row 80 and ends at 400. Selector zero uses the entire available rectangle, one keeps the existing bounds, two and three split the row range, four and five split the columns and six through nine select quadrants. With that surface missing, the tested choices other than one select the entire rectangle.

## Read the active flags

J12-19022 skips an inactive camera (+0x10). With an active primary side and applied ULCD bit six, the tested cases give this table.

| Applied sample bit 24 | Applied FSAA bit ten | Context +0x1BC masked by 0xC0 |
| --- | --- | --- |
| Clear | Clear | 0 |
| Clear | Set | 0x40 |
| Set | Either | 0x80 |

The alternate side or a disabled ULCD produces neither selector. The [display getter](../screens/settings.md) alone is insufficient. The camera test sets the applied word independently of the synthetic slider input.

With the sample bit clear, the first tested projection has offsets (−1/240, −1/400), (0, −1/400) or (−1/960, −1/1600) for modes zero, one and two. The second has zero offsets. Even the first projection with the AA bit **clear** has these offsets on the tested route. A displacement alone does not prove a second AA draw.

## Inspect the resulting records

The [64-case comparison](../../tools/quad_probes.py) passes the prepared context to J12-11665. Camera callbacks and selected resource services are substituted. With bit six in the context, view manager +0xE08 set and target +0x10 bit 17 clear, it observes

~~~text
projection marker 0, marker 1, quad, marker 2, quad
~~~

Without a pass selector and with the view manager gate set, subtype five appears instead. The remaining fixture cases use markers zero and one. The [transfer list](../screens/frames.md) has its own separate use of a subtype-two marker.

For grid or ghosting reports, compare the per-view projection, the two quad inputs, then the submitted upper pointers. A setting that changes one stage need not change all three. Keep the historical [framebuffer painter and resampling observations](../display/projection.md) separate. Screen appearance still requires paired image evidence.
