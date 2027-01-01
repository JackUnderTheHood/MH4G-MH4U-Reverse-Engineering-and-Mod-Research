.syntax unified
.arm
.text
.global hud_capture_lock_scope
/* OFFLINE candidate, ordinary ABI, not live capture admission.
 * r0=live resource manager, r1=qualified callback, r2=callback context.
 * Caller guarantees manager/locks/code/context lifetime. Callback runs only
 * with fresh depth1 holds: +2040 first, +4 second. Callback receives context
 * in r0; returns1 only if its OWN capture contract succeeded. No callback here
 * is supplied/authorized to capture native metadata yet.
 * Reject recursion and foreign occupancy; balance only our own acquisitions.
 * No explicit retry/sleep. Native try-lock's STREX retry is not wait-free.
 * Locks do not establish exclusion from writers that do not use these locks.
 */
hud_capture_lock_scope:
    push {r4-r8,lr}
    mov r4,#0
    cmp r0,#0
    beq scope_return
    tst r0,#3
    bne scope_return
    cmp r1,#0
    beq scope_return
    tst r1,#3
    bne scope_return
    mov r7,r1
    mov r8,r2
    add r5,r0,#0x2040
    add r6,r0,#4
    mov r0,r5
    ldr r12,scope_try
    blx r12
    cmp r0,#1
    bne scope_return
    ldr r0,[r5,#8]
    cmp r0,#1
    bne scope_release_first
    mov r0,r6
    ldr r12,scope_try
    blx r12
    cmp r0,#1
    bne scope_release_first
    ldr r0,[r6,#8]
    cmp r0,#1
    bne scope_release_both
    mov r0,r8
    blx r7
    cmp r0,#1
    moveq r4,#1
scope_release_both:
    mov r0,r6
    ldr r12,scope_unlock
    blx r12
scope_release_first:
    mov r0,r5
    ldr r12,scope_unlock
    blx r12
scope_return:
    mov r0,r4
    pop {r4-r8,pc}
scope_try: .word 0x0046b1d0
scope_unlock: .word 0x0010c0c8
