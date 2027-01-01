# Separate association, action and movement

The peer route uses a type code. The candidate search uses an index or a sentinel. The post-acceptance route receives a group and member. These values come from different stages. In particular, a monster-to-monster association can exist without confirming a hunter-target switch.

The movement examples are ordinary position and velocity updates. They can provide controls for testing a terrain change. To isolate collision behavior compare the same initial position, movement, scalar and next contact on two surfaces. Keep an unchanged surface as a control. Runtime contact remains outside this offline review.

## HRF012 · Request a type-3 association using a resolved peer

J12-16469 at 0x00935540. If state byte +0x278 already equals 3, return. Otherwise call 0x00919918 with three zero arguments after the owner. On a non-null peer, read peer state +0x1C2 behind +0xE28 and supply it with the constants 3 and 2 to 0x009003F4.

The association type is specific to this peer route. It is unrelated to a damage emitter type. This does not establish a targeting weight.

## HRF013 · The post-acceptance route presents both action keys to slot +0xBC

Inside J12-16021 at 0x0090FBDC. The prologue retains r1 in r7 and r2 in r8. At 0x0090FFEC it passes those keys and the original monster through the current table. It then sets state +0x7E68 to one.

Virtual dispatch is a later stage than OPF006. Neither the group request nor this callback proves the animation reached its final pose.

## HRF014 · Advance position by a scaled movement vector

J12-17049 at 0x0099471C. Multiply three components at +0x140 by the scalar at +0x14 and add them to +0x100, +0x104 and +0x108. The function returns after the three stores.

The units of the multiplier, the owner class and any later ground clamp are separate questions. A position update does not establish collision.

## HRF015 · Run accelerated movement and update the movement vector

J12-17050 at 0x00994760. The entry passes +0x140 and +0x150 to 0x00992BB4 with the scalar from +0x14. On return it adds the three values at +0x150 scaled by that scalar to the three at +0x140.

The separately verified position equation is in HRF020. Time units and collision outcomes remain open.

## HRF016 · Resolve actor parameters with an instance override

J12-16221 at 0x00921D74. The global lookup receives bytes at state +0x1C0 and +0x797E behind owner +0xE28. A non-null state +0x580 wins and returns that pointer plus 0x64. Otherwise a valid lookup supplies the pointer at +0xB4.

The HD project used this as a replay prerequisite. The lookup still runs before the override test. A fixture failure at the boundary does not diagnose the renderer.

## HRF017 · Pack a short request and forward it with selector 0x1B

J12-12903 at 0x0064B7AC. With nonzero r1, construct a stack request holding the pointer at zero, a byte at 4, a halfword at 6 and the incoming stack word at 8. Pass the temporary address in r2. A null pointer bypasses the helper.

An old sample saw an existing emitter without a new return through this path. It cannot rule out earlier creation. Byte 5 is not initialized by the observed stores.

## HRF020 · Position before the velocity update

J12-17034 uses r0 as the instance, r1 as the velocity vector, r2 as the acceleration vector and s0 as the step h. Each of the first three components at +0x100 receives v × h + a × h² / 2. J12-17050 then changes v by a × h. Four synthetic replays at steps 0, 0.5, 1 and 2 compare both outputs. These exact float samples cannot assign units to h or tell where a later collision response places the owner.
