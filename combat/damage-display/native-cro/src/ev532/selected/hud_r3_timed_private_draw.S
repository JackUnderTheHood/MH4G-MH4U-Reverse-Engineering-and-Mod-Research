.syntax unified
.arm
.text
.global hud_r3_timed_private_draw
.extern hud_r3_display_admit
.extern hud_r3_display_close
.extern hud_private_texture_gate
/* Dormant ordinary ABI: r0=pinned page,r1=epoch,r2=qualified renderer,
 * r3=monotonic now; stack0=duration. Caller serializes ENTIRE interval with
 * closing, and supplies owned initialized private snapshot at page+80(hex).
 * Snapshot seven words follow hud_private_texture_gate contract.
 * Capture[100hex].texture must equal snapshot.texture. No lifetime acquisition.
 * Result1 means gate returned, NOT successful GPU submission/pixels.
 * Diagnostics+60/+64(hex) count gate attempts/returns, NOT draw completion.
 * No explicit free/allocation; AC9948 backing must be qualified for the
 * direct-payload 617454 branch (mode byte+11 not1/2). Other modes can allocate
 * and are NOT admitted by this contract. Real hook needs a CPU envelope.
 * Each admitted call requires a qualified backing context and caller-selected
 * scratch+24 frame slot. Native AC9948 reselects backing and resets cursors.
 * This is not GPU completion or permission to reuse an arbitrary frame slot.
 */
hud_r3_timed_private_draw:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r2,r3
    ldr r3,[sp,#24]
    bl hud_r3_display_admit
    cmp r0,#1
    bne timed_return
    ldr r0,[r4,#104]
    cmp r0,#1
    bne timed_invalid
    add r7,r4,#128
    ldr r0,[r7,#16]
    cmp r0,#0
    beq timed_invalid
    ldr r1,[r4,#260]
    cmp r0,r1
    bne timed_invalid
    ldr r8,[r7,#4]
    ldr r0,[r8,#32]
    cmp r0,#0
    bne timed_invalid
    ldr r0,[r8]
    mov r1,r6
    mov r2,r8
    ldr r12,prepare_backing
    blx r12
    ldr r0,[r4,#96]
    add r0,r0,#1
    str r0,[r4,#96]
    sub sp,sp,#8
    str r7,[sp]
    ldr r0,[r7]
    mov r1,r6
    ldr r2,[r7,#4]
    ldr r3,[r7,#24]
    bl hud_private_texture_gate
    add sp,sp,#8
.ifdef HUD_SHARED_265
    cmp r0,#1
    bhi timed_return
    bne timed_invalid
.endif
    ldr r0,[r4,#100]
    add r0,r0,#1
    str r0,[r4,#100]
    mov r0,#1
timed_return:
    pop {r4-r8,pc}
timed_invalid:
    mov r0,r4
    mov r1,r5
    bl hud_r3_display_close
    mov r0,#0
    b timed_return
prepare_backing: .word 0x00ac9948
