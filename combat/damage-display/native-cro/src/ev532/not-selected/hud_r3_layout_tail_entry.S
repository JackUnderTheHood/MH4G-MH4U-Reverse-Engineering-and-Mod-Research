.syntax unified
.arm
.fpu vfp
.text
.global hud_r3_layout_tail_entry
.global hud_r3_layout_tail_dispatch
.global hud_r3_layout_tail_fault_hold
/* DORMANT exact AED60C replacement model, NOT installed or admitted.
 * Valid VFP and writable stack/headroom for192-byte save REQUIRED before
 * entry. Alignment check does not validate stack bounds. RX must be pinned.
 * Dispatcher is deliberately empty until resource/render/close admission.
 * Callback args original SP, original owner(r6), renderer(r7), scratch(r8).
 * Callback must return with balanced SP; cannot destroy original objects.
 * Result0/1 only permits native continuation; >=2 unsigned fails stopped.
 * Fault hold is a dormant experimental cold-restart boundary, NOT recovery,
 * thread suspension, a renderer restore, or permission to resume through it.
 */
hud_r3_layout_tail_entry:
    push {r0-r12,lr}
    mrs r0,cpsr
    vmrs r1,fpscr
    push {r0,r1}
    vpush {d0-d15}
    tst sp,#7
    bne tail_restore
    add r0,sp,#192
    ldr r1,[sp,#160]
    ldr r2,[sp,#164]
    ldr r3,[sp,#168]
    bl hud_r3_layout_tail_dispatch
    cmp r0,#1
    bhi tail_fault_restore
tail_restore:
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
    mov r2,r8
    ldr pc,tail_continue
tail_continue: .word 0x00aed610
tail_fault_restore:
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
hud_r3_layout_tail_fault_hold:
    /* No free, retry, game call or native continuation. Do not install this
     * experiment without explicit fault/restart instructions. */
    b hud_r3_layout_tail_fault_hold
hud_r3_layout_tail_dispatch:
.ifdef HUD_OWNED_TAIL
.ifdef HUD_ROUTE_276
    b hud_fixed123_route_276
.else
    b hud_owned_tail_bridge
.endif
.else
.ifdef HUD_OWNER_DEFERRED
    b hud_owner_tail_probe
.else
.ifdef HUD_R3_TAIL_STARTUP
    b hud_r3_tail_startup
.else
.ifdef HUD_R3_TAIL_SESSION
    b hud_r3_tail_session
.else
    mov r0,#0
    bx lr
.endif
.endif
.endif
.endif
