/* Caller owns exclusive, mapped 32-byte zero descriptor for the cold session.
 * r0 descriptor; r1 trusted {context, allocate(ctx,bytes,align), size(ctx,ptr)};
 * r2 nonzero epoch. Callback code/table/context must remain live and nonalias.
 * Allocator must return exclusive mapped storage disjoint from every live owner.
 * This component checks descriptor/table overlap, not the full ownership graph.
 * Desc: phase, retained pointer, reported bytes, epoch, attempts, fault, reserved*2.
 * Never retry, reset, free or publish a partial page. Serial caller required.
 * Returns1 ready for same epoch,0 otherwise. Not a native allocator lease.
 */
.syntax unified
.cpu mpcore
.arm
.text
.global hud_r3_state_init
hud_r3_state_init:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    cmp r4,#0
    beq reject
    tst r4,#3
    bne reject
    cmp r6,#0
    beq reject
    ldr r0,[r4]
    cmp r0,#0
    bne existing
    cmp r5,#0
    beq reject
    tst r5,#3
    bne reject
    ldr r0,[r5,#4]
    cmp r0,#0
    beq reject
    ldr r0,[r5,#8]
    cmp r0,#0
    beq reject
    mov r7,#4
check_zero:
    ldr r0,[r4,r7]
    cmp r0,#0
    bne reject
    add r7,r7,#4
    cmp r7,#32
    blo check_zero
    mov r0,#1
    str r0,[r4]
    str r0,[r4,#16]
    str r6,[r4,#12]
    ldr r0,[r5]
    mov r1,#0x4000
    mov r2,#0x1000
    ldr r12,[r5,#4]
    blx r12
    mov r7,r0
    str r7,[r4,#4]
    cmp r7,#0x08000000
    blo failure
    ldr r0,=0x0fffc000
    cmp r7,r0
    bhi failure
    movs r0,r7,lsl #20
    bne failure
    add r8,r7,#0x4000
    cmp r4,r8
    bhs check_table
    adds r0,r4,#32
    bcs failure
    cmp r0,r7
    bhi failure
check_table:
    cmp r5,r8
    bhs check_size
    adds r0,r5,#12
    bcs failure
    cmp r0,r7
    bhi failure
check_size:
    ldr r0,[r5]
    mov r1,r7
    ldr r12,[r5,#8]
    blx r12
    str r0,[r4,#8]
    cmp r0,#0x4000
    blo failure
    mov r0,r7
    mov r1,#0
clear:
    str r1,[r0],#4
    cmp r0,r8
    blo clear
    ldr r0,=0x31435448
    str r0,[r7]
    str r6,[r7,#4]
    ldr r0,=0x33524448
    str r0,[r8,#-4]
    mov r0,#2
    str r0,[r4]
    b ready
existing:
    cmp r0,#2
    bne reject
    ldr r0,[r4,#12]
    cmp r0,r6
    bne reject
ready:
    mov r0,#1
    pop {r4-r8,pc}
failure:
    mvn r0,#0
    str r0,[r4,#20]
    str r0,[r4]
reject:
    mov r0,#0
    pop {r4-r8,pc}
.ltorg
