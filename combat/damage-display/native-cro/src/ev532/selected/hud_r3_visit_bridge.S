.syntax unified
.arm
.text
.global hud_r3_visit_bridge
/* Ordinary tail bridge ABI, fifth argument=owned record48. First40 bytes
 * match hud_r3_tail_bridge, but tick pointer MUST equal record+40. +40 is
 * zero-initialized visit count; +44 latches last outcome. Serialized owner
 * calls only; no lifetime acquisition, publication or live hook here.
 * Duration1..600 counts qualified invocations, NOT frames or seconds.
 * Visit1 starts the window; duration+1 closes it. No wrap or hot reset.
 */
hud_r3_visit_bridge:
    push {r4-r8,lr}
    ldr r4,[sp,#24]
    cmp r4,#0
    beq bad
    tst r4,#3
    bne bad
    ldr r5,[r4]
    ldr r6,magic
    cmp r5,r6
    bne bad
    ldr r5,[r4,#32]
    cmp r5,r0
    bne bad
    tst r0,#7
    bne bad
    ldr r5,[r4,#4]
    cmp r5,r1
    bne bad
    ldr r5,[r4,#8]
    cmp r5,r2
    bne bad
    ldr r5,[r4,#12]
    cmp r5,r3
    bne bad
    ldr r5,[r4,#36]
    cmp r5,#0
    bne bad
    ldr r5,[r4,#16]
    cmp r5,#0
    beq bad
    movs r5,r5,lsl #20
    bne bad
    ldr r5,[r4,#20]
    cmp r5,#0
    beq bad
    ldr r5,[r4,#28]
    add r6,r4,#40
    cmp r5,r6
    bne bad
    ldr r6,[r4,#24]
    cmp r6,#1
    blo bad
    cmp r6,#600
    bhi bad
    ldr r5,[r4,#44]
    cmp r5,#1
    movhi r0,r5
    bhi done
    add r6,r6,#1
    ldr r5,[r4,#40]
    cmp r5,r6
    bhs bad
    add r5,r5,#1
    str r5,[r4,#40]
    sub sp,sp,#8
    str r4,[sp]
    bl hud_r3_tail_bridge
    add sp,sp,#8
    str r0,[r4,#44]
done:
    pop {r4-r8,pc}
bad:
    mov r0,#0
    pop {r4-r8,pc}
magic: .word 0x33425248
