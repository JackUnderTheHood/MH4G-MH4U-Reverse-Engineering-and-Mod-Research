# Camera geometry, allocation boundaries and field sharpness

A wide display needs compatible scene projection and HUD placement. Raising internal rendering resolution, stretching the output and replacing textures each address a different sampling or coordinate limitation.

## Perspective

The stock upper 400 × 240 has aspect 5:3. Centered on 1920 × 1080 it occupies 1800 × 1080, leaving 60 pixels per side. At 2560 × 1440 and 3840 × 2160 the corresponding stock active widths are 2400 and 3600. The fivefold native internal target 2000 × 1200 covers the height of a 1080p presentation. This does not specify what an individual GPU can sustain.

For a perspective lens with unchanged vertical field of view, horizontal FOV equals twice the arctangent of aspect times the tangent of half the vertical FOV. Moving from 5:3 to 16:9 increases horizontal extent at a fixed depth by 16/15. Multiplying the horizontal projection coefficient by 15/16 gives the required change; the vertical coefficient stays fixed.

JPN camera management slots begin at manager +0x18, each 0x1A8 bytes. The camera pointer is at +0x4, subscene at +0xC, active at +0x10, mode at +0x15 and display at +0x16. The camera region contains +0x24 through +0x30, with the derived aspect at +0x38. The lens adapter reads far, near, aspect and vertical degrees at +0x30, +0x34, +0x38 and +0x3C. It converts the angle before entering the [perspective builder](../preview/lens.md) at 0x00B5A2C4 with near, far, vertical radians and aspect. The plane paths maintain a viewport-plane set at slot +0x38, view at +0x98 and projection at +0xD8.

One controlled JPN experiment fixed eye, look direction and near and far plane and varied FOV through 35°, 45° and 60°. Under the single aspect adjustment only the horizontal projection coefficient changed. At depth 10 and 45° vertical FOV, the horizontal half-width increased from 6.904 to 7.364. A sample at x≈7.125 changed from rejected to accepted. All 117 sample groups agreed between constructed viewport, draw planes, sphere and box classifiers. A separate earlier late-write control demonstrated that merely changing an already-consumed matrix can disagree with culling.

The later regional lens hook runs after the getter and before the plane builders. It checks slot, class, owner, projection shape and mode and rejects already widened cases. Forty-five main/free/motion-camera and FOV combinations were compared across the three regions, with native 5:3, lower display and invalid-owner controls. This evidence concerns generated matrices and classifier acceptance. (HS002, HS011, HS012)

## Native transfer constraints

The JPN render manager constructor is at 0x00BE1A58. Scene allocation passes to 0x0061C7A8. The three display stores begin at object +0x6C2C, +0x6CC8 and +0x6D64. They allocate two sets with rotated dimensions 240×400, 240×400 and 240×320. The default three-byte output sizes are 288,000, 288,000 and 230,400 bytes.

The render producer at 0x00BDB9E4 invokes the camera pass and queues a surface transfer via 0x005CD37C. The consumer at 0x00BE0784 reaches the origin calculation at 0x00CDD7E0 and graphics request construction through 0x00D61F5C and 0x00D6A9E8. A complete scanout, swap and presentation was outside the experiment.

The first 400-row color allocation requests 256 × 400 × 4 bytes, even though its nominal height rounds to 512. An origin bias of 114,688 bytes is canceled by the 112-row offset. For hypothetical widths 424 and 432, holding the 112 constant overran the modeled end. At 520, it began before the allocation. Matching alternate offsets only satisfied the individual span calculation. A true guest width expansion would also need to address both stereo and lower views, auxiliary buffers, fixed-size clears and clipping. The chosen wide solution keeps guest surface sizes unchanged. (HS002, HS004)

## Host output and HUD

The wide mode increases horizontal scene coverage while compensating native UI geometry to maintain its aspect under the final host transform. An example title UI pass spans 375 logical columns in the 400-column surface. The host's stretch mode then fills a 16:9 output. Azahar determines that last transformation. Input positions require the inverse of the relevant viewport, ancestor transforms, host scaling and centering. A pixel in a letterbox or outside the actual presentation region is invalid. Inner scene touch coordinates remain subject to their native owner and clamp.

A 16:9 view on 1920 × 1080 has a 5× stock internal target reduced to 0.96× horizontally and 0.90× vertically. Directly stretching the stock 5:3 lens to that view would expand geometry horizontally by 6.67% relative to vertical. The local host-sizing tests exercised over 25,000 model sizes, including odd or invalid dimensions. They did not alter an emulator profile. (HS011, HS030)

## The field-softness investigation

The test10 recording showed a phase-locked resampling pattern across unrelated world areas and stationary UI, after quest entry. In 14 camp samples the normalized center-frequency statistic was 0.15315 along x and 0.17260 along y. Nearby frequency bins were 0.02530 and 0.01790. Six room samples had much lower values of 0.00670 and 0.01285 at the center frequencies. These are measurements of lattice periodicity, not percentages of sharpness.

A recurring target legend used the framework's CPU rectangle painter on the upper framebuffer. The pinned Azahar cache path supplied a plausible explanation: CPU invalidation of a scaled surface could reconcile high-resolution content with the native-size buffer. This causal chain was never traced on the player's running host. A separate check compared the linked painter pattern to the supplied recording. All 63 binary interior cells of the ZL cue matched over 883 consecutive source samples, while shifted and wrong-key controls did not. This identifies a pattern in the recording. It does not independently identify the loaded binary.

The next build removed that recurring painter and represented the legend inside the existing native panel submission. Across the 21-event sequences in 12 cases the earlier link issued 3,384 rectangle-painter calls; the candidate issued zero. A raster fixture found 95 distinct CPU-written pixels for one ZL or R3 callback and 136 for the paired left/right callback in the earlier link. The candidate issued zero writes for those routes. A separate 7×3 rectangle positive control still wrote 21 pixels in both builds. The borrowed native sprite fields and original texture bindings were restored after drawing. The high nibble of the descriptor can be set by material binding, so a full-word equality guard incorrectly rejected subsequent draws.

The player later reported that field sharpness returned on test11. This is a useful intervention outcome. Exact backend cache invalidation, renderer state, real frame timing and long-run performance were never measured. A distinct remaining blurred icon could have a different source, including atlas sampling. (HS018–HS020)
