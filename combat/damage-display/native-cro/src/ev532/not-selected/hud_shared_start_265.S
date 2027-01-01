/* EV265: post-shared-transaction ordinary ABI(private,epoch).
 * F40..F60 explicitly subdivided from exclusive native 4KiB private owner.
 * Only cold serialized loader caller; allocate/size use existing facilities.
 * No capture hook, render activation, release or hot retry. Native allocator
 * context lifetime and allocation exclusivity are admission preconditions. */
.syntax unified
.arm
.text
.global hud_shared_start_265
hud_shared_start_265:
    push {r4-r6,lr}
    sub sp,sp,#16
    mov r4,r0
    mov r5,r1
    ldr r0,[r4,#0xf04]
    cmp r0,#3
    bne bad
    ldr r0,[r4,#4]
    cmp r0,r5
    bne bad
    ldr r0,allocator
    ldr r0,[r0]
    cmp r0,#0
    beq bad
    str r0,[sp]
    ldr r0,allocate
    str r0,[sp,#4]
    ldr r0,size
    str r0,[sp,#8]
    add r6,r4,#0xf00
    add r6,r6,#0x40
    mov r0,r6
    mov r1,sp
    mov r2,r5
    bl hud_r3_state_init
    cmp r0,#1
    bne done
    mov r0,r6
    bl hud_owner_session_seed
    b done
bad:
    mov r0,#0
done:
    add sp,sp,#16
    pop {r4-r6,pc}
allocator: .word 0x0109cd18
allocate: .word 0x02007980
size: .word 0x020079e0
