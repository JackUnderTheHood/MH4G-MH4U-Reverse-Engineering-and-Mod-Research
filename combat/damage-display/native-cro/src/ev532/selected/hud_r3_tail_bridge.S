.syntax unified
.arm
.text
.global hud_r3_tail_bridge
/* Dormant ordinary ABI: originalSP, owner, renderer, scratch; stack0 is
 * caller-owned readable immutable qualification record40. Caller pins and
 * serializes record/page/objects through return, including close. NOT a lease.
 * record: magic, owner, renderer, scratch, page, epoch, duration, tick pointer,
 * originalSP, reserved(0). No discovery, allocation, screen classification or
 * arming here. The enclosing caller must establish these, not infer them
 * from identity equality. Return dispatcher result unchanged, including2.
 */
hud_r3_tail_bridge:
    push {r4-r8,lr}
    ldr r4,[sp,#24]
    cmp r4,#0
    beq bridge_bad
    tst r4,#3
    bne bridge_bad
    ldr r5,[r4]
    ldr r6,bridge_magic
    cmp r5,r6
    bne bridge_bad
    ldr r5,[r4,#32]
    cmp r5,r0
    bne bridge_bad
    tst r0,#7
    bne bridge_bad
    ldr r5,[r4,#4]
    cmp r5,r1
    bne bridge_bad
    ldr r5,[r4,#8]
    cmp r5,r2
    bne bridge_bad
    ldr r5,[r4,#12]
    cmp r5,r3
    bne bridge_bad
    ldr r5,[r4,#36]
    cmp r5,#0
    bne bridge_bad
    ldr r0,[r4,#16]
    cmp r0,#0
    beq bridge_bad
    movs r5,r0,lsl #20
    bne bridge_bad
    ldr r1,[r4,#20]
    cmp r1,#0
    beq bridge_bad
    ldr r6,[r4,#24]
    cmp r6,#1
    blo bridge_bad
    cmp r6,#600
    bhi bridge_bad
    ldr r5,[r4,#28]
    cmp r5,#0
    beq bridge_bad
    tst r5,#3
    bne bridge_bad
    ldr r3,[r5]
    sub sp,sp,#8
    str r6,[sp]
    bl hud_r3_display_dispatch
    add sp,sp,#8
    pop {r4-r8,pc}
bridge_bad:
    mov r0,#0
    pop {r4-r8,pc}
bridge_magic: .word 0x33425248
