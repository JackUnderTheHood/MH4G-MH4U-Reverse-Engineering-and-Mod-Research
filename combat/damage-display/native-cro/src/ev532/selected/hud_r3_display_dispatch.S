.syntax unified
.arm
.text
.global hud_r3_display_dispatch
/* Dormant ordinary ABI: page,epoch,renderer,now; stack duration.
 * Same pinned/serialized/readable/nonaliasing contracts as component helpers.
 * Return0 no successful completed transaction (a batch may already exist),
 * 1 private batch returned AND state restored,
 * 2 RESTORE FAILURE: caller must quarantine, not assume safe continuation.
 * Returning native calls only; cannot recover from exception/nonreturn.
 * Not wired to the empty live-tail dispatcher; no stack admission implied.
 */
hud_r3_display_dispatch:
    push {r4-r10,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    ldr r8,[sp,#32]
    mov r1,r6
    mov r2,r5
    bl hud_r3_render_save
    cmp r0,#1
    bne dispatch_nosave
.ifdef HUD_PRESENT_PAIR_508
    b hud_present_pre_508
.else
.ifdef HUD_PRESENT_RING_506
    b hud_present_ring_506
.else
    sub sp,sp,#8
.endif
.endif
.global hud_r3_display_dispatch_after_ring_506
hud_r3_display_dispatch_after_ring_506:
    str r8,[sp]
    mov r0,r4
    mov r1,r5
    mov r2,r6
    mov r3,r7
    ldr r9,[r4,#108]
    cmp r9,#0
    bne dispatch_repeat
    ldr r9,[r4,#112]
    cmp r9,#0
    bne dispatch_close_saved
    bl hud_r3_timed_private_draw
    mov r10,r0
    cmp r0,#1
    bne dispatch_restore
    mov r0,r4
    mov r1,r5
    mov r2,r6
    bl hud_r3_first_finish
    mov r10,r0
    b dispatch_restore
dispatch_repeat:
    bl hud_r3_immutable_draw
    mov r10,r0
    b dispatch_restore
dispatch_close_saved:
    mov r0,r4
    mov r1,r5
    bl hud_r3_display_close
    mov r10,#0
dispatch_restore:
.ifdef HUD_PRESENT_PAIR_508
    b hud_present_post_508
.else
    add sp,sp,#8
.endif
.global hud_r3_display_dispatch_after_pair_508
hud_r3_display_dispatch_after_pair_508:
.ifdef HUD_SHARED_265
    /* Never let broad snapshot restoration erase a 441 conflict. Retain
     * snapshot active and all allocations; envelope enters fault hold. */
    cmp r10,#2
    beq dispatch_restore_failed
.endif
    mov r0,r4
    mov r1,r6
    mov r2,r5
    bl hud_r3_render_restore
    cmp r0,#1
    bne dispatch_restore_failed
    mov r0,r10
    pop {r4-r10,pc}
dispatch_restore_failed:
    mov r0,r4
    mov r1,r5
    bl hud_r3_display_close
    mov r0,#2
    pop {r4-r10,pc}
dispatch_nosave:
    /* Invalid page is rejected by close's own identity checks. Caller still
     * guarantees mapped pinned storage even for rejected identity. */
    mov r0,r4
    mov r1,r5
    bl hud_r3_display_close
    /* Never mistake a still-active snapshot for a harmless skipped draw.
     * Read is within caller-guaranteed pinned page, not a lifetime probe. */
    ldr r0,[r4,#0x600]
    cmp r0,#0
    movne r0,#2
    pop {r4-r10,pc}
