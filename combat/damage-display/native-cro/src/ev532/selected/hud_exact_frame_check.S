/* EV-CAND-HUD-FRAME-CHECK-033. Unlinked leaf; NOT a native-call gate.
 * r0=original SP, r1=original receiver r4, r2=original selector r5.
 * Returns r0=1 for frame match, else0. Clobbers r0-r3,r12,NZCV only.
 * Caller supplies exact-site provenance and preserves original registers/flags.
 * No stores, stack use, VFP, native calls or lifetime lease.
 * Range filters are not mapped-memory guarantees.
 */
.syntax unified
.arm
.section .text
.balign 4
.global hud_exact_frame_check
.type hud_exact_frame_check, %function
hud_exact_frame_check:
    cmp r2, #0
    bne .Ldeny
    ldr r12, =0x01037C0C
    ldr r2, [r12]
    ldr r12, =0x08000020
    cmp r2, r12
    blo .Ldeny
    ldr r12, =0x0FFFDBE4
    cmp r2, r12
    bhi .Ldeny
    tst r2, #7
    bne .Ldeny
    sub r3, r2, #32
    cmp r0, r3
    bne .Ldeny
    ldr r3, [r2]
    ldr r12, =0x00E4466C
    cmp r3, r12
    bne .Ldeny
    ldr r12, =0x2418
    ldr r2, [r2, r12]
    cmp r2, r1
    bne .Ldeny
    cmp r1, #0x08000000
    blo .Ldeny
    cmp r1, #0x10000000
    bhs .Ldeny
    tst r1, #3
    bne .Ldeny
    ldr r3, [r1]
    ldr r12, =0x00E4B2C0
    cmp r3, r12
    bne .Ldeny
    ldr r2, [r0, #12]
    ldr r12, =0x00105AEC
    cmp r2, r12
    bne .Ldeny
    ldr r2, [r0, #28]
    ldr r12, =0x00104704
    cmp r2, r12
    bne .Ldeny
    mov r0, #1
    bx lr
.Ldeny:
    mov r0, #0
    bx lr
.size hud_exact_frame_check, .-hud_exact_frame_check
.ltorg
