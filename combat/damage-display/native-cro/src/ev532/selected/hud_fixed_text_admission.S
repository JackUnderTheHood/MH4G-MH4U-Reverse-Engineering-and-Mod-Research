.syntax unified
.arm
.text
.global hud_fixed_text_admission
/* Same arguments/stack as AC9B44. Fresh fixed123 only.
 * Caller owns/readability-validates all ranges and excludes concurrent use;
 * valid native font, nonaliased pool tables/payloads and outer ABI envelope
 * are REQUIRED. This is capacity admission, not a general pointer validator.
 * No allocation, cleanup, publication or new RX placement is provided here.
 */
hud_fixed_text_admission:
    push {r0-r8, lr}
    cmp r2, #3
    bne reject
    cmp r0, #0
    beq reject
    tst r0, #3
    bne reject
    cmp r1, #0
    beq reject
    tst r1, #1
    bne reject
    ldrh r2, [r1]
    cmp r2, #0x31
    bne reject
    ldrh r2, [r1, #2]
    cmp r2, #0x32
    bne reject
    ldrh r2, [r1, #4]
    cmp r2, #0x33
    bne reject
    ldrh r2, [r1, #6]
    cmp r2, #0
    bne reject
    ldm r0, {r4, r5}
    cmp r4, #0
    beq reject
    cmp r5, #0
    beq reject
    orr r2, r4, r5
    tst r2, #3
    bne reject
    ldr r6, [r5, #8]
    ldr r7, [r5, #20]
    cmp r6, #0
    beq reject
    cmp r7, #0
    beq reject
    orr r2, r6, r7
    tst r2, #3
    bne reject
    ldr r2, [r6, #0x70]
    cmp r2, #0
    bne reject
    ldr r2, [r7, #0x20]
    cmp r2, #0
    bne reject
    ldr r8, [r4, #20]
    cmp r8, #0
    beq reject
    tst r8, #3
    bne reject
    ldr r0, [r8]
    mov r3, #36
    mov r2, #2 /* zero, or the two text-pair descriptors already consumed */
    bl pool_check
    cmp r0, #1
    bne reject
    ldr r0, [r8, #4]
    mov r3, #128
    mov r2, #0
    bl pool_check
    cmp r0, #1
    bne reject
    pop {r0-r8, lr}
    ldr pc, native_setup
reject:
    pop {r0-r8, lr}
    mov r0, #0
    bx lr
pool_check:
    cmp r0, #0
    beq pool_bad
    tst r0, #3
    bne pool_bad
    ldr r1, [r0, #4]
    cmp r1, r3
    bne pool_bad
    ldr r1, [r0, #12]
    cmp r1, #0
    beq cursor_ok
    cmp r1, r2
    bne pool_bad
cursor_ok:
    mov r2, r1
    ldr r1, [r0, #8]
    cmp r1, #3
    blo pool_bad
    cmp r1, #64
    bhi pool_bad
    subs r1, r1, r2
    blo pool_bad
    cmp r1, #3
    blo pool_bad
    ldr r1, [r0, #16]
    cmp r1, #0
    beq pool_bad
    tst r1, #3
    bne pool_bad
    mov r0, #1
    bx lr
pool_bad:
    mov r0, #0
    bx lr
native_setup: .word 0x00AC9B44
