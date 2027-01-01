.syntax unified
.arm
.text
.global hud_r3_font_view
/* Detached metadata view, NOT a registered/native font resource.
 * r0=committed retained capture112, r1=fresh owned zero160 destination.
 * Caller pins disjoint readable source/writable destination; no retain/free.
 * metadata0..40, records40..100, page100..136, commit156. Used solely by
 * admitted shaping reads, never a global font replacement or destructor input.
 */
hud_r3_font_view:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    cmp r4,#0
    cmpne r5,#0
    beq view_bad
    orr r0,r4,r5
    tst r0,#3
    bne view_bad
    adds r0,r4,#112
    bcs view_bad
    adds r1,r5,#160
    bcs view_bad
    cmp r0,r5
    bls view_disjoint
    cmp r1,r4
    bhi view_bad
view_disjoint:
    ldr r0,[r4]
    cmp r0,#1
    bne view_bad
    ldr r0,[r4,#4]
    cmp r0,#0
    beq view_bad
    ldr r1,[r4,#84]
    cmp r0,r1
    bne view_bad
    mov r6,#0
    mov r7,#0x31
view_records:
    add r0,r4,r6
    ldr r1,[r0,#16]
    cmp r1,r7
    bne view_bad
    ldr r1,[r0,#20]
    tst r1,#255
    bne view_bad
    add r6,r6,#20
    add r7,r7,#1
    cmp r7,#0x34
    blo view_records
    mov r6,#0
view_zero:
    ldr r0,[r5,r6]
    cmp r0,#0
    bne view_bad
    add r6,r6,#4
    cmp r6,#160
    blo view_zero
    ldr r0,view_magic
    str r0,[r5]
    mov r0,#3
    str r0,[r5,#4]
    str r0,[r5,#8]
    mov r0,#1
    str r0,[r5,#12]
    str r0,[r5,#16]
    ldr r0,[r4,#8]
    str r0,[r5,#20]
    ldr r0,[r4,#12]
    str r0,[r5,#24]
    add r0,r5,#40
    str r0,[r5,#28]
    add r1,r5,#100
    str r1,[r5,#32]
    add r1,r4,#16
    mov r2,#24
view_copy:
    ldr r3,[r1],#4
    str r3,[r0],#4
    subs r2,r2,#1
    bne view_copy
    /* Strip helper/resource pointers even if a source was malformed. */
    mov r0,#0
    str r0,[r5,#100]
    str r0,[r5,#104]
    mov r0,#1
    str r0,[r5,#156]
    pop {r4-r8,pc}
view_bad:
    mov r0,#0
    pop {r4-r8,pc}
view_magic: .word 0x0064666c

.global hud_r3_private_digit_lookup
/* r0=owned retained compact view160, r1=ASCII1/2/3. Read-only leaf.
 * Returns exact private record or0; NOT native font+68 fallback semantics.
 * No global manager/font access; caller checks rejection before glyph use.
 */
hud_r3_private_digit_lookup:
    cmp r0,#0
    beq digit_bad
    tst r0,#3
    bne digit_bad
    sub r1,r1,#0x31
    cmp r1,#2
    bhi digit_bad
    ldr r2,[r0,#156]
    cmp r2,#1
    bne digit_bad
    ldr r2,[r0,#8]
    cmp r2,#3
    bne digit_bad
    ldr r2,[r0,#12]
    cmp r2,#1
    bne digit_bad
    add r2,r0,#40
    ldr r3,[r0,#28]
    cmp r2,r3
    bne digit_bad
    add r3,r1,r1,lsl #2
    add r0,r2,r3,lsl #2
    ldr r2,[r0]
    add r1,r1,#0x31
    cmp r2,r1
    bne digit_bad
    ldr r2,[r0,#4]
    tst r2,#255
    bxeq lr
digit_bad:
    mov r0,#0
    bx lr
