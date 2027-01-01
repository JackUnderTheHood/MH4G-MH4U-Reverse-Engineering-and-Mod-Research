.syntax unified
.arm
.text
.global hud_r3_display_admit
.global hud_r3_display_close
.extern hud_trial_window_begin
.extern hud_trial_window_tick
.extern hud_trial_window_close
.extern hud_request_close
/* OFFLINE policy only. No draw, free, wait, resolver or hook.
 * r0=pinned readable/writable private page,r1=epoch.
 * admit: r2=monotonic now,r3=duration on first call. Result1 permits one
 * submission; caller serializes admit/close/submission in ONE render domain.
 * A return1 is NOT a lease against concurrently executing close/unload.
 * close also works when framework readiness is lost: caller retains qualified
 * page/epoch independently, never re-resolves through a faulted framework.
 * Window is page+50(hex),16 bytes, cold zero init, separate from capture ctx.
 * Close retains all references/pages; result1 NEVER means reclaimable.
 */
hud_r3_display_admit:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    bl policy_validate
    cmp r0,#1
    bne admit_bad
    ldr r0,[r4,#8]
    cmp r0,#9
    bne admit_bad
    ldr r0,[r4,#12]
    cmp r0,#0x31
    bne admit_bad
    ldr r0,[r4,#16]
    cmp r0,#1
    bne admit_close
    ldr r0,[r4,#256]
    cmp r0,#1
    bne admit_close
    ldr r0,[r4,#80]
    cmp r0,#0
    bne admit_tick
    add r0,r4,#80
    mov r1,r6
    mov r2,r7
    bl hud_trial_window_begin
    cmp r0,#1
    bne admit_close
admit_tick:
    add r0,r4,#80
    mov r1,r6
    bl hud_trial_window_tick
    cmp r0,#1
    beq admit_return
    ldr r0,[r4,#80]
    cmp r0,#2
    beq admit_close
admit_bad:
    mov r0,#0
admit_return:
    pop {r4-r8,pc}
admit_close:
    mov r0,r4
    mov r1,r5
    bl hud_r3_display_close
    b admit_bad

hud_r3_display_close:
    push {r4-r6,lr}
    mov r4,r0
    mov r5,r1
    bl policy_validate
    cmp r0,#1
    bne close_return
    mov r0,r4
    mov r1,r5
    bl hud_request_close
    mov r6,r0
    add r0,r4,#80
    bl hud_trial_window_close
    mov r0,r6
close_return:
    pop {r4-r6,pc}

/* r4=qualified page,r5=epoch; leaf resultbool, clobbersr0-r2,flags. */
policy_validate:
    cmp r5,#0
    beq policy_bad
    ldr r0,[r4]
    ldr r1,magic
    cmp r0,r1
    bne policy_bad
    ldr r0,[r4,#4]
    cmp r0,r5
    bne policy_bad
    add r0,r4,#0x4000
    ldr r0,[r0,#-4]
    ldr r1,guard
    cmp r0,r1
    bne policy_bad
    mov r0,#1
    bx lr
policy_bad:
    mov r0,#0
    bx lr
magic: .word 0x31435448
guard: .word 0x33524448
