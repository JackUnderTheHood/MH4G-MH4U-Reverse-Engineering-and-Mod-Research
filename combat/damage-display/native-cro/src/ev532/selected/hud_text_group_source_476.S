.syntax unified
.arm
.text
.global hud_text_group_source_476
/* Internal pre-publication source resolver. r0=owned H+3480, preserved.
 * Caller has checked/pinned H and owns/excludes the whole page. Return r1
 * points to prepared text's first40B or is zero (transform rejects unwritten).
 * Completion fields are prerequisites, not ownership/lifetime proof.
 * Clobbers r1-r3/flags only; no memory writes or native calls.
 */
hud_text_group_source_476:
    sub r1,r0,#0x3400
    sub r1,r1,#0x80
    add r1,r1,#0x2000
    ldr r2,[r1]
    cmp r2,#2
    bne unavailable
    ldr r2,[r1,#4]
    cmp r2,#1
    bne unavailable
    ldr r2,[r1,#8]
    add r3,r1,#0x500
    cmp r2,r3
    bne unavailable
    add r1,r1,#0x800
    add r1,r1,#0x20
    bx lr
unavailable:
    mov r1,#0
    bx lr
