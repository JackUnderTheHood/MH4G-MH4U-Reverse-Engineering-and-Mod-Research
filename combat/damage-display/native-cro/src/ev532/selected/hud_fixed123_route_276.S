/* Dormant unified tail dispatch. Same native lifetime preconditions as EV268.
 * Gate checks select a route only; atomic owner callbacks arbitrate actual entry.
 * Cold capture never draws in the same visit. No retry/reset/free/activation. */
.syntax unified
.arm
.text
.global hud_fixed123_route_276
hud_fixed123_route_276:
    push {r0-r4,lr}
    ldr r0,state
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq skip
    ldr r4,[r0,#4]
 .ifdef HUD_MANUAL_517
    /* Owned page control; default zero. No capture or draw while disabled.
     * Operator may set1 only once on a fresh gate. Stop is terminal for trial.
     * Does not reset owner, visits, holds or fault state. */
    add r2,r4,#0x3f00
    ldr r0,[r2,#0x80]
    cmp r0,#1
    bne skip
 .endif
    add r2,r4,#0x180
    ldr r0,[r2]
    ldr r3,magic
    cmp r0,r3
    bne skip
    ldr r0,[r2,#4]
    cmp r0,r1
    bne skip
    ldr r0,[r2,#8]
    cmp r0,#0
    beq capture
    and r0,r0,#15
    cmp r0,#12
    bne skip
    /* Capture page idle+attempted=9; reject partial/busy/closed page state.
     * Existing draw bridge validates later session and owned dependencies. */
    ldr r0,[r4,#8]
    cmp r0,#9
    bne skip
    ldm sp,{r0-r3}
    bl hud_owned_tail_bridge
    b done
capture:
    sub sp,sp,#24
    add r0,sp,#24
    ldm r0,{r0-r3}
    stm sp,{r0-r3}
    .ifdef HUD_VISITS_600
    mov r0,#600
    .else
    mov r0,#180
    .endif
    str r0,[sp,#16]
    mov r0,sp
    bl hud_fixed123_capture_250
    add sp,sp,#24
    b done
skip:
    mov r0,#0
done:
    add sp,sp,#16
    pop {r4,pc}
state: .word 0x010fd000
magic: .word 0x31474f48
