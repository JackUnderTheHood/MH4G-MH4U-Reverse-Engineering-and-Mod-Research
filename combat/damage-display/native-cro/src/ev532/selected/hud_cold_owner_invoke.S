/* OFFLINE ordinary ABI: gate, epoch, trusted callback, trusted context.
 * Gate/code/context and every callback resource must remain pinned externally.
 * callback(context) returns exactly1 on success; any other result closes gate.
 * prepare uses one-shot preparation; invoke serializes later callbacks.
 * Returns0 denied/closed,1 completed while open,2 fault (keep pinned).
 * No fixed storage, guest hook, arming store, allocation or free here.
 * Close is admission revocation, not cancellation of an admitted callback.
 */
.syntax unified
.arm
.text
.global hud_owner_prepare_call
hud_owner_prepare_call:
    mov r12,#1
    b common
.global hud_owner_invoke
hud_owner_invoke:
    mov r12,#0
common:
    cmp r2,#0
    beq denied
    tst r2,#3
    bne denied
    push {r4-r10,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    mov r8,r12
    cmp r8,#1
    bne visit_enter
    bl hud_owner_prepare_enter
    b entered
visit_enter:
    bl hud_owner_enter
entered:
    cmp r0,#0
    beq denied_saved
    mov r9,r0
    mov r0,r7
    blx r6
    mov r10,r0
    mov r0,r4
    mov r1,r5
    mov r2,r9
    cmp r8,#1
    bne visit_finish
    mov r3,r10
    bl hud_owner_prepare_finish
    b finished
visit_finish:
    cmp r10,#1
    beq leave
    bl hud_owner_close
    /* A failed close is not a successful completion: retain busy on failure
     * if the closed bit was not committed. No unsafe optimistic leave. */
    ldr r0,[r4,#8]
    tst r0,#2
    beq fault
leave:
    mov r0,r4
    mov r1,r5
    mov r2,r9
    bl hud_owner_leave
finished:
    cmp r0,#1
    bne fault
    cmp r10,#1
    bne fault
    ldr r0,[r4,#8]
    tst r0,#2
    bne denied_saved
    mov r0,#1
    pop {r4-r10,pc}
fault:
    mov r0,#2
    pop {r4-r10,pc}
denied_saved:
    mov r0,#0
    pop {r4-r10,pc}
denied:
    mov r0,#0
    bx lr
