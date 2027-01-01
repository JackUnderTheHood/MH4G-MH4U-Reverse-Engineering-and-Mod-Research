/* EV267 ordinary ABI(page, renderer, callback, context).
 * Exclusive16KiB page subdivision:3540..3550 header,3550..35F0 Common160,
 * 35F0..3620 Layer48. Initial readable scalar sources and renderer/descriptor
 * lifetime + writer exclusion are caller preconditions, NOT acquired here.
 * Fixed123 only: first draw freezes these scalars; never recopies/frees/rearms.
 * Returns0 reject/failure,1 callback success with restore,2 conflict quarantine.
 * Callback2 forbids any outer restore. No GPU retirement claim. */
.syntax unified
.arm
.text
.global hud_raw_scope_267
hud_raw_scope_267:
    push {r4-r10,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    add r8,r4,#0x3500
    add r8,r8,#0x40
    ldr r9,[r5,#0x824]
    ldr r10,[r5,#0x83c]
    ldr r0,[r8]
    cmp r0,#0
    bne existing
    mov r0,r8
    add r1,r8,#224
pristine:
    ldr r2,[r0],#4
    cmp r2,#0
    bne reject
    cmp r0,r1
    blo pristine
    /* Descriptor-derived scalar extents. These are corruption gates. */
    ldr r0,[r5,#8]
    cmp r0,#0
    beq reject
    tst r0,#3
    bne reject
    ldr r1,[r0,#1556]
    cmp r1,#0
    beq reject
    tst r1,#3
    bne reject
    ldr r2,[r1,#8]
    cmp r2,#1
    bne reject
    ldr r2,[r1,#20]
    ldr r3,common_extent
    cmp r2,r3
    bne reject
    ldr r1,[r0,#1580]
    cmp r1,#0
    beq reject
    tst r1,#3
    bne reject
    ldr r2,[r1,#8]
    cmp r2,#1
    bne reject
    ldr r2,[r1,#20]
    ldr r3,layer_extent
    cmp r2,r3
    bne reject
    mov r0,r9
    mov r1,#160
    bl source_check
    cmp r0,#1
    bne reject
    mov r0,r10
    mov r1,#48
    bl source_check
    cmp r0,#1
    bne reject
    /* Copy data, not a reference graph. Consumer proof is selected raw/control
     * instructions only; all other bindings retain their separate contracts. */
    add r0,r8,#16
    mov r1,r9
    mov r2,#160
    bl copy
    mov r1,r10
    mov r2,#48
    bl copy
    ldr r0,[r4,#4]
    str r0,[r8,#4]
    ldr r0,magic
    str r0,[r8]
    b bind
existing:
    ldr r1,magic
    cmp r0,r1
    bne reject
    ldr r0,[r8,#4]
    ldr r1,[r4,#4]
    cmp r0,r1
    bne reject
    ldr r0,[r8,#8]
    ldr r1,[r8,#12]
    orrs r0,r0,r1
    bne reject
bind:
    add r0,r8,#16
    str r0,[r5,#0x824]
    add r0,r8,#176
    str r0,[r5,#0x83c]
    mov r0,r7
    blx r6
    cmp r0,#2
    beq conflict
    mov r7,r0
    ldr r0,[r5,#0x824]
    add r1,r8,#16
    cmp r0,r1
    bne conflict
    ldr r0,[r5,#0x83c]
    add r1,r8,#176
    cmp r0,r1
    bne conflict
    /* Check BOTH slots before restoring either. */
    str r9,[r5,#0x824]
    str r10,[r5,#0x83c]
    cmp r7,#1
    moveq r0,#1
    movne r0,#0
    pop {r4-r10,pc}
conflict:
    mov r0,#2
    pop {r4-r10,pc}
reject:
    mov r0,#0
    pop {r4-r10,pc}
source_check:
    cmp r0,#0
    beq source_bad
    tst r0,#15
    bne source_bad
    adds r1,r0,r1
    bcs source_bad
    add r2,r4,#0x4000
    cmp r0,r2
    bhs source_good
    cmp r1,r4
    bhi source_bad
source_good:
    mov r0,#1
    bx lr
source_bad:
    mov r0,#0
    bx lr
copy:
    ldr r3,[r1],#4
    str r3,[r0],#4
    subs r2,r2,#4
    bne copy
    bx lr
magic: .word 0x37365250
common_extent: .word 0x00040028
layer_extent: .word 0x0003000c
