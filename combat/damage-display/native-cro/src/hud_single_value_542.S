.syntax unified
.cpu mpcore
.arm
.text
.global hud_single_value_prepare_542
/* Private H+3F80 input record, written only by admitted paused manual GDB.
 * No native/event pointer is dereferenced. One immutable scalar per cold H.
 * r0=owned H, r1=epoch. Input+84 amount,+88 kind(1 contribution,2 probe),
 * +8C sequence,+90 epoch,+94 victim token,+98 source token,+9C class,
 * +A0 magic. Output+B0 length,+B4 attempt/result(0 fresh,1 failed,2 ready),
 * +C0 UTF16[11],+D8 latched amount,+DC latched kind. All offsets from H+3F00.
 * Formatting and capture run in the HUD route, not the damage hot path.
 */
hud_single_value_prepare_542:
    push {r4-r8,lr}
    mov r4,r0
    mov r8,r1
    add r4,r4,#0x3f00
    ldr r0,[r4,#0xb4]
    cmp r0,#2
    beq ready
    cmp r0,#0
    bne bad
    ldr r0,[r4,#0xa0]
    ldr r1,input_magic
    cmp r0,r1
    bne bad
    ldr r0,[r4,#0x90]
    cmp r0,r8
    bne bad
    cmp r8,#0
    beq bad
    ldr r5,[r4,#0x84]
    cmp r5,#0
    beq bad
    ldr r6,[r4,#0x88]
    cmp r6,#1
    beq contribution
    cmp r6,#2
    bne bad
    ldr r0,[r4,#0x8c]
    ldr r1,[r4,#0x94]
    orr r0,r0,r1
    ldr r1,[r4,#0x98]
    orr r0,r0,r1
    ldr r1,[r4,#0x9c]
    orrs r0,r0,r1
    bne bad
    b output_check
contribution:
    cmp r5,#0x80000000
    bhs bad
    ldr r0,[r4,#0x8c]
    cmp r0,#0
    beq bad
    ldr r0,[r4,#0x94]
    cmp r0,#0
    beq bad
    ldr r0,[r4,#0x98]
    cmp r0,#0
    beq bad
    ldr r0,[r4,#0x9c]
    cmp r0,#1
    bne bad
output_check:
    add r0,r4,#0xb0
    add r1,r4,#0xe0
zero_check:
    ldr r2,[r0],#4
    cmp r2,#0
    bne bad
    cmp r0,r1
    blo zero_check
    mov r0,#1
    str r0,[r4,#0xb4]
    str r5,[r4,#0xd8]
    str r6,[r4,#0xdc]
    /* Unsigned division by10 via exact multiply-high; no runtime division. */
    ldr r7,divisor
    mov r0,r5
    mov r6,#0
count_digits:
    umull r1,r2,r0,r7
    mov r0,r2,lsr #3
    add r6,r6,#1
    cmp r0,#0
    bne count_digits
    cmp r6,#10
    bhi bad
    str r6,[r4,#0xb0]
    add r3,r4,#0xc0
    add r3,r3,r6,lsl #1
    mov r0,#0
    strh r0,[r3]
format_digits:
    umull r0,r1,r5,r7
    mov r1,r1,lsr #3
    add r2,r1,r1,lsl #2
    sub r0,r5,r2,lsl #1
    add r0,r0,#0x30
    strh r0,[r3,#-2]!
    mov r5,r1
    subs r6,r6,#1
    bne format_digits
    mov r0,#2
    str r0,[r4,#0xb4]
ready:
    mov r0,#1
    pop {r4-r8,pc}
bad:
    mov r0,#0
    pop {r4-r8,pc}
input_magic: .word 0x32345645
divisor: .word 0xcccccccd
