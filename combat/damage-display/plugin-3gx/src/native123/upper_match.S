.syntax unified
.arm
.text
.global hud_r3_upper_frame_match
hud_r3_upper_frame_match:
    tst r0,#7
    bne frame_bad
    cmp r0,#0x08000000
    blo frame_bad
    adds r2,r0,#0xc8
    bcs frame_bad
    cmp r2,#0x10000000
    bhi frame_bad
    ldr r2,[r0,#0x3c]
    ldr r3,draw_return
    cmp r2,r3
    bne frame_bad
    ldr r2,[r0,#0xc4]
    ldr r3,upper_return
    cmp r2,r3
    bne frame_bad
    ldr r2,[r0,#0xa0]
    cmp r2,#0
    bne frame_bad
    ldr r2,[r0,#0x30]
    cmp r2,r1
    bne frame_bad
    ldr r2,[r0,#0x98]
    cmp r2,r1
    bne frame_bad
    ldr r2,[r0,#0x2c]
    cmp r2,#0
    beq frame_bad
    tst r2,#3
    bne frame_bad
    ldr r3,[r0,#0x94]
    cmp r2,r3
    bne frame_bad
    adds r2,r2,#0x18
    bcs frame_bad
    ldr r3,[r0,#0x1c]
    cmp r2,r3
    bne frame_bad
    ldr r2,[r0,#0x34]
    cmp r2,#0
    beq frame_bad
    ldr r3,[r0,#0x9c]
    cmp r2,r3
    bne frame_bad
    mov r0,#1
    bx lr
frame_bad:
    mov r0,#0
    bx lr
draw_return: .word 0x00ad790c
upper_return: .word 0x00bdbba0
