/* Dormant callback through owner_invoke only. Pinned trusted context36:
 * state,page,epoch,gate,originalSP,owner,renderer,scratch,last-native-result.
 * All input words immutable during the call; result is owner-only writable.
 * Native skip/window-start0 is not failure while the display stays open.
 * Closed display closes this owner; restore failure remains fault2.
 * No lifetime acquisition, rearm, free or live hook.
 */
.syntax unified
.arm
.text
.global hud_owner_draw_callback
hud_owner_draw_callback:
    push {r4-r6,lr}
    mov r4,r0
    cmp r4,#0
    beq fault
    tst r4,#3
    bne fault
    ldr r0,[r4]
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq fault
    ldr r5,[r0,#4]
    ldr r2,[r4,#4]
    cmp r5,r2
    bne fault
    ldr r2,[r4,#8]
    cmp r1,r2
    bne fault
.ifdef HUD_SHADER_HOLD_254
    mov r0,r5
    bl hud_shader_hold_current_254
    cmp r0,#1
    bne fault
.endif
    add r0,r4,#16
    ldm r0,{r0-r3}
.ifdef HUD_OWNED_STARTUP
    add r6,r5,#0x3000
    ldr r6,[r6]
    bl hud_r3_tail_startup
    /* tail_startup maps both startup success and a cleaned failure to0.
     * Do not confuse a newly attempted failed startup with a normal skip.
     * Existing-session expiry remains normal closure, not fault hold. */
    cmp r6,#0
    bne owned_start_classified
    add r1,r5,#0x3000
    ldr r2,[r1]
    cmp r2,#0
    beq owned_start_classified
    ldr r2,[r1,#4]
    cmp r2,#1
    movne r0,#2
    ldr r2,[r5,#8]
    tst r2,#16
    movne r0,#2
owned_start_classified:
.else
    bl hud_r3_tail_session
.endif
    str r0,[r4,#32]
    cmp r0,#1
    bhi fault
    ldr r0,[r5,#8]
    tst r0,#16
    beq success
    ldr r0,[r4,#12]
    ldr r1,[r4,#8]
    bl hud_owner_close
    ldr r0,[r4,#12]
    ldr r0,[r0,#8]
    tst r0,#2
    beq fault
success:
    mov r0,#1
    pop {r4-r6,pc}
fault:
    mov r0,#2
    pop {r4-r6,pc}
