.syntax unified
.arm
.text
.global hud_r3_capture_from_state
.extern hud_r3_capture_resolve
.extern hud_r3_capture_once
/* Dormant ordinary-ABI composition; r0=qualified pinned framework state.
 * Private context at resolved page+40 must ALREADY be initialized/admitted.
 * No context seeding, hook replay, CPU envelope, or lifecycle acquisition.
 * Resolver uses no stack. Drop our8 bytes before tail-dispatch to once.
 */
hud_r3_capture_from_state:
    push {r4,lr}
    bl hud_r3_capture_resolve
    cmp r0,#0
    popeq {r4,pc}
    ldr r2,[r0,#4]
    add r2,r2,#64
    pop {r4,lr}
    b hud_r3_capture_once
