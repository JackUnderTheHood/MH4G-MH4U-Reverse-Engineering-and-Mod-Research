/* Private fresh pool initializer. No allocation, publication or free.
 * r0=zero 20-byte header, r1=backing, r2=stride, r3=count,
 * [sp]=backing bytes. Caller owns/validates writable ranges and non-aliasing.
 * Strictly bounded to 64 elements and four-byte stride, backing aligned16.
 * Returns1 success,0 rejects without writes. Never use native free on an
 * interior framework backing pointer created this way.
 */
.syntax unified
.cpu mpcore
.arm
.text
.global hud_private_pool_init
hud_private_pool_init:
    push {r4-r8,lr}
    mov r4,r0
    cmp r0,#0
    beq reject
    tst r0,#3
    bne reject
    cmp r1,#0
    beq reject
    tst r1,#15
    bne reject
    cmp r2,#0
    beq reject
    tst r2,#3
    bne reject
    cmp r3,#0
    beq reject
    cmp r3,#64
    bhi reject
    adds r5,r2,#4
    bcs reject
    umull r6,r7,r5,r3
    cmp r7,#0
    bne reject
    ldr r8,[sp,#24]
    cmp r6,r8
    bhi reject
    adds r8,r1,r6
    bcs reject
    adds r5,r4,#20
    bcs reject
    cmp r5,r1
    bls disjoint
    cmp r8,r4
    bhi reject
disjoint:
    ldm r4,{r0,r5-r8}
    orr r0,r0,r5
    orr r0,r0,r6
    orr r0,r0,r7
    orrs r0,r0,r8
    bne reject
    mul r5,r2,r3
    add r5,r1,r5
    mov r6,#0
    mov r7,r1
fill:
    str r7,[r5,r6,lsl #2]
    add r7,r7,r2
    add r6,r6,#1
    cmp r6,r3
    blo fill
    str r2,[r4,#4]
    str r3,[r4,#8]
    str r5,[r4,#16]
    str r1,[r4]
    mov r0,#1
    pop {r4-r8,pc}
reject:
    mov r0,#0
    pop {r4-r8,pc}
