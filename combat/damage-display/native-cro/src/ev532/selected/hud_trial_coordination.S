/* EV-IMPL-HUD-COORDINATION-067. OFFLINE ONLY, no installed address.
 * Caller supplies permanently owned, aligned 64-byte control, initialized once
 * before publication: magic=0x31435448, generation!=0, state=0, outcome=0.
 * No init/reset/free API: storage remains live for the cold session.
 * ABI: r0=control, r1=generation; finish also r2=outcome (nonzero).
 * Returns r0=1 success, 0 denied/contended. r0-r3,r12,NZCV volatile.
 * State bits: attempted1, active2, finishing4, complete8, closed16.
 * Close only revokes admission; it NEVER authorizes storage reclamation.
 * No native allocator lifetime protection is supplied by this component.
 */
.syntax unified
.cpu mpcore
.arm
.text
.macro validate
    tst r0, #3
    bne denied
    cmp r1, #0
    beq denied
    ldr r3, [r0]
    ldr r12, =0x31435448
    cmp r3, r12
    bne denied
    ldr r3, [r0, #4]
    cmp r3, r1
    bne denied
    add r0, r0, #8
.endm
.macro barrier
    mcr p15, 0, r12, c7, c10, 5
.endm
.global hud_try_enter
hud_try_enter:
    validate
    mov r1, #8
1:  ldrex r3, [r0]
    cmp r3, #0
    bne exclusive_denied
    mov r3, #3
    strex r12, r3, [r0]
    cmp r12, #0
    beq acquired
    subs r1, r1, #1
    bne 1b
    b denied
acquired:
    barrier
    mov r0, #1
    bx lr

.global hud_finish
hud_finish:
    cmp r2, #0
    beq denied
    validate
    mov r1, #8
2:  ldrex r3, [r0]
    bic r12, r3, #16
    cmp r12, #3
    bne exclusive_denied
    bic r3, r3, #2
    orr r3, r3, #4
    strex r12, r3, [r0]
    cmp r12, #0
    beq finishing
    subs r1, r1, #1
    bne 2b
    b denied
finishing:
    barrier
    str r2, [r0, #4]
    barrier
    mov r1, #8
3:  ldrex r3, [r0]
    bic r3, r3, #4
    orr r3, r3, #8
    strex r12, r3, [r0]
    cmp r12, #0
    beq acquired
    subs r1, r1, #1
    bne 3b
    /* Keep finishing pinned if publication cannot complete. No retry/reset. */
    b denied

.global hud_request_close
hud_request_close:
    validate
    mov r1, #8
4:  ldrex r3, [r0]
    orr r3, r3, #16
    strex r12, r3, [r0]
    cmp r12, #0
    beq closed
    subs r1, r1, #1
    bne 4b
    b denied
closed:
    barrier
    tst r3, #6
    bne denied
    mov r0, #1
    bx lr
exclusive_denied:
    clrex
denied:
    mov r0, #0
    bx lr
.ltorg
