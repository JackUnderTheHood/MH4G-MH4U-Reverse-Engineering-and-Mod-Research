/* Explicit one-shot callback(context12), owner_invoke only. Does not acquire
 * lifetime of resolver/native inputs. Caller grants capture intent by invoking
 * this callback, not by installing a hook or merely preparing the page.
 * Arm is never cleared for retry; failure is terminal through owner_invoke.
 */
.syntax unified
.arm
.text
.global hud_owner_arm_capture
hud_owner_arm_capture:
    push {r4,lr}
    mov r4,r0
    cmp r4,#0
    beq bad
    tst r4,#3
    bne bad
    ldr r0,[r4]
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq bad
    ldr r0,[r0,#4]
    ldr r2,[r4,#4]
    cmp r0,r2
    bne bad
    ldr r2,[r4,#8]
    cmp r1,r2
    bne bad
    ldr r1,[r0,#8]
    ldr r2,[r0,#16]
    orrs r1,r1,r2
    bne bad
    ldr r1,[r0,#256]
    cmp r1,#0
    bne bad
    mov r1,#1
    str r1,[r0,#16]
    mov r0,r4
    pop {r4,lr}
    b hud_owner_capture_callback
bad:
    mov r0,#0
    pop {r4,pc}
