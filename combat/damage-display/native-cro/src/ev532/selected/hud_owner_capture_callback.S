/* Dormant callback({pinned state,expected page,epoch}) for owner_invoke.
 * Caller owns gate and retains the full native manager/font dependency chain.
 * Does not arm, allocate, release, reset, or enter the owner gate itself.
 * Inner capture has a separate one-shot record; failure closes the outer gate.
 * Outer idle/closed is NOT permission to reclaim an unfinished inner capture.
 */
.syntax unified
.arm
.text
.global hud_owner_capture_callback
hud_owner_capture_callback:
    push {r4-r6,lr}
    mov r4,r0
    cmp r4,#0
    beq bad
    tst r4,#3
    bne bad
    ldr r0,[r4]
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq bad
    ldr r5,[r0,#4]
    ldr r2,[r4,#4]
    cmp r5,r2
    bne bad
    ldr r2,[r4,#8]
    cmp r1,r2
    bne bad
    ldr r2,[r5,#16]
    cmp r2,#1
    bne bad
    add r2,r5,#64
    bl hud_r3_capture_once
    pop {r4-r6,pc}
bad:
    mov r0,#0
    pop {r4-r6,pc}
