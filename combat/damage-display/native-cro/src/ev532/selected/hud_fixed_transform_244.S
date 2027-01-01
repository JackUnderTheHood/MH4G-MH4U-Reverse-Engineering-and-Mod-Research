.syntax unified
.arm
.text
.global hud_fixed_transform_244
/* Dormant ordinary ABI: r0=owned writable64, r1=owned readable40 input,
 * r2=capacity (exactly64). Caller supplies mapped disjoint stable storage;
 * checks below do not establish ownership, lifetime, or publication safety.
 * Destination must be private and unpublished; never rewrite submitted data.
 * Supports finite normal/zero xyz, unit scales, white, +zero angle, aux1,
 * private ordinal0/lowbit1 only. No native calls, globals, VFP or allocation.
 * Result1 writes64 bytes; result0 writes no destination bytes. Stack24.
 * Output is native angle0 form, not a verified screen-space transform.
 */
hud_fixed_transform_244:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    cmp r2,#64
    bne bad
    cmp r4,#0
    beq bad
    tst r4,#15
    bne bad
    cmp r5,#0
    beq bad
    tst r5,#3
    bne bad
    adds r6,r4,#64
    bcs bad
    adds r7,r5,#40
    bcs bad
    cmp r6,r5
    bls disjoint
    cmp r7,r4
    bhi bad
disjoint:
    mov r8,#0x3f800000
    ldr r0,[r5,#16]
    cmp r0,r8
    bne bad
    ldr r0,[r5,#20]
    cmp r0,r8
    bne bad
    ldr r0,[r5,#24]
    cmn r0,#1
    bne bad
    ldr r0,[r5,#28]
    cmp r0,#0
    bne bad
    ldr r0,[r5,#32]
    cmp r0,r8
    bne bad
    ldr r0,[r5,#36]
    cmp r0,#1
    bne bad
    mov r6,#0
xyz_check:
    ldr r0,[r5,r6]
    mov r1,r0,lsl #1
    mov r2,r1,lsr #24
    cmp r2,#255
    beq bad
    cmp r2,#0
    bne xyz_next
    cmp r1,#0
    bne bad
xyz_next:
    add r6,r6,#4
    cmp r6,#12
    blo xyz_check
    mov r0,#0
    str r8,[r4]
    str r0,[r4,#4]
    str r0,[r4,#8]
    ldr r1,[r5]
    str r1,[r4,#12]
    mov r1,#0x80000000
    str r1,[r4,#16]
    str r8,[r4,#20]
    str r0,[r4,#24]
    ldr r1,[r5,#4]
    str r1,[r4,#28]
    str r8,[r4,#32]
    str r8,[r4,#36]
    ldr r1,[r5,#8]
    str r1,[r4,#40]
    str r8,[r4,#44]
    str r8,[r4,#48]
.ifdef HUD_GOLD_496
    ldr r1,=0x3f580000
    str r1,[r4,#52]
    mov r1,#0
    str r1,[r4,#56]
.else
    str r8,[r4,#52]
    str r8,[r4,#56]
.endif
    str r8,[r4,#60]
    mov r0,#1
    pop {r4-r8,pc}
bad:
    mov r0,#0
    pop {r4-r8,pc}
