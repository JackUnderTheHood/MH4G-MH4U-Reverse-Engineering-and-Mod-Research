/* Ordinary callback(context32), through prepare_call only.
 * First28 bytes match prepare_workspace; +28 is the SAME pinned owner gate.
 * Caller owns/pins page, gate and inputs. No arm, retain, allocate or render.
 * Publication occurs under preparing/busy, readiness is committed by caller.
 * Close during preparation may finish writes, but cannot admit a tail visit.
 */
.syntax unified
.cpu mpcore
.arm
.text
.global hud_owner_prepare_publish
hud_owner_prepare_publish:
    push {r4-r8,lr}
    mov r4,r0
    cmp r4,#0
    beq bad
    tst r4,#3
    bne bad
    adds r0,r4,#32
    bcs bad
    ldr r5,[r4,#12]
    adds r1,r5,#0x4000
    bcs bad
    cmp r4,r1
    bhs gate_check
    cmp r0,r5
    bhi bad
gate_check:
    ldr r6,[r4,#28]
    cmp r6,#0
    beq bad
    tst r6,#3
    bne bad
    adds r0,r6,#12
    bcs bad
    /* Only the reserved inline gate at180 may overlap the page. It lies
     * outside workspace initialization and capture output. */
    add r2,r5,#0x180
    cmp r6,r2
    beq identity
    cmp r6,r1
    bhs identity
    cmp r0,r5
    bhi bad
identity:
    ldr r7,[r4,#24]
    cmp r7,#0
    beq bad
    ldr r0,[r6]
    ldr r1,gate_magic
    cmp r0,r1
    bne bad
    ldr r0,[r6,#4]
    cmp r0,r7
    bne bad
    ldr r0,[r6,#8]
    cmp r0,#0x15
    bne bad
    mov r0,r4
    bl hud_owner_prepare_workspace
    cmp r0,#1
    bne bad
    ldr r0,[r6,#8]
    cmp r0,#0x15
    bne bad
    add r8,r5,#0x3400
    ldm r8,{r0-r2}
    orr r0,r0,r1
    orrs r0,r0,r2
    bne bad
    str r6,[r8,#4]
    str r7,[r8,#8]
    mcr p15,0,r0,c7,c10,5
    ldr r0,publication_magic
    str r0,[r8]
    mov r0,#1
    pop {r4-r8,pc}
bad:
    mov r0,#0
    pop {r4-r8,pc}
gate_magic: .word 0x31474f48
publication_magic: .word 0x3142544f
