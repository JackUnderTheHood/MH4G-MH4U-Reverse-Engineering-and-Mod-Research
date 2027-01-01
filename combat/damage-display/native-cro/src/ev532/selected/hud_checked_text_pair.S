/* Fresh private text pair only. Caller proves readable/writable ownership,
 * disjoint pools and native globals. No fonts/rendering/heap allocation.
 * r0=private unit, r1=identity pair; returns first descriptor or0.
 * Reject unless the selected fresh pool entries and payload bytes are coherent.
 */
.syntax unified
.cpu mpcore
.arm
.fpu vfp
.text
.global hud_checked_text_pair
hud_checked_text_pair:
    push {r4-r6,lr}
    mov r4,r0
    mov r5,r1
    cmp r0,#0
    beq rejected
    tst r0,#3
    bne rejected
    cmp r1,#0
    beq rejected
    tst r1,#3
    bne rejected
    ldr r0,[r4,#8]
    cmp r0,#0
    bne rejected
    ldr r6,[r4,#20]
    cmp r6,#0
    beq rejected
    tst r6,#3
    bne rejected
    ldr r0,[r6]
    mov r1,#36
    mov r2,#2
    bl check_pool
    cmp r0,#1
    bne rejected
    ldr r0,[r6,#16]
    mov r1,#128
    mov r2,#1
    bl check_pool
    cmp r0,#1
    bne rejected
    ldr r0,[r6,#12]
    mov r1,#48
    mov r2,#1
    bl check_pool
    cmp r0,#1
    bne rejected
    mov r0,r4
    mov r1,r5
    ldr r12,=0x00acdf98
    blx r12
    pop {r4-r6,pc}
rejected:
    mov r0,#0
    pop {r4-r6,pc}
check_pool:
    push {r4-r8,lr}
    cmp r0,#0
    beq pool_bad
    tst r0,#3
    bne pool_bad
    ldr r3,[r0,#4]
    cmp r3,r1
    bne pool_bad
    ldr r3,[r0,#12]
    cmp r3,#0
    bne pool_bad
    ldr r3,[r0,#8]
    cmp r3,r2
    blo pool_bad
    cmp r3,#64
    bhi pool_bad
    ldr r4,[r0]
    cmp r4,#0
    beq pool_bad
    tst r4,#3
    bne pool_bad
    mul r5,r1,r3
    adds r5,r4,r5
    bcs pool_bad
    ldr r6,[r0,#16]
    cmp r5,r6
    bne pool_bad
    mov r7,#0
    mov r8,r4
check_entries:
    ldr r0,[r6,r7,lsl #2]
    cmp r0,r8
    bne pool_bad
    add r8,r8,r1
    add r7,r7,#1
    cmp r7,r2
    blo check_entries
    mul r5,r1,r2
    mov r7,#0
check_zero:
    ldr r0,[r4,r7]
    cmp r0,#0
    bne pool_bad
    add r7,r7,#4
    cmp r7,r5
    blo check_zero
    mov r0,#1
    pop {r4-r8,pc}
pool_bad:
    mov r0,#0
    pop {r4-r8,pc}
.ltorg
