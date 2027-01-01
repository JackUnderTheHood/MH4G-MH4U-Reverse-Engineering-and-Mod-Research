.syntax unified
.arm
.fpu vfp
.text
.global hud_capture_123_preserved
.extern hud_capture_lock_scope
/* OFFLINE caller envelope, NOT a hook installer or frame admission predicate.
 * r0=qualified manager,r1=qualified callback,r2=private callback context.
 * Requires original SP aligned8, readable/writable stack headroom, FPU enabled,
 * independently owned live storage/code and qualified serialized invocation.
 * Callback commit/result remains in private storage, never in returned r0.
 * Saves GPR0..12,LR,NZCV/FPSCR,D0..15; native displaced instruction belongs
 * to the eventual entry adapter and is NOT replayed by this helper.
 */
hud_capture_123_preserved:
    push {r0-r12,lr}
    mrs r0,cpsr
    vmrs r1,fpscr
    push {r0,r1}
    vpush {d0-d15}
    ldr r0,[sp,#136]
    ldr r1,[sp,#140]
    ldr r2,[sp,#144]
    bl hud_capture_lock_scope
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
    bx lr
