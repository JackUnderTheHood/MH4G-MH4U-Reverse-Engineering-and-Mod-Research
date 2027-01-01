/* EV248 dormant explicit preparation ABI: r0 points to readable tail20:
 * originalSP,owner,renderer,scratch,visitBudget (1..600). No hook installed.
 * Caller pins framework/native chains and readable original frame through C8;
 * full CPU envelope required at a native interception. Address/shape checks
 * reject mismatches only; they do NOT acquire lifetime or mapping guarantees.
 * Fresh outer/main lookup each call; fixed EV234 font key and fixed style.
 * Prepares/publishes only: no arming, capture, native allocation, or rendering.
 */
.syntax unified
.arm
.text
.global hud_fixed123_prepare_248
hud_fixed123_prepare_248:
    mov r12,#0
    b fixed_source_common
/* EV250 explicit capture ABI(tail20). Caller must protect native sources
 * through the whole prepare/capture interval; this does not acquire that lease.
 * No automatic routing. Existing preparation-only symbol remains unarmed.
 */
.global hud_fixed123_capture_250
hud_fixed123_capture_250:
    mov r12,#1
fixed_source_common:
    push {r4-r8,lr}
    sub sp,sp,#80
    str r12,[sp,#76]
    mov r4,r0
    cmp r4,#0
    beq bad
    tst r4,#3
    bne bad
    adds r0,r4,#20
    bcs bad
    ldr r0,[r4,#16]
    cmp r0,#1
    blo bad
    cmp r0,#600
    bhi bad
    ldr r0,state
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq bad
    ldr r5,[r0,#4]
    mov r6,r1
    ldr r0,outer_global
    ldr r7,[r0]
    cmp r7,#0x08000000
    blo bad
    ldr r0,outer_limit
    cmp r7,r0
    bhi bad
    tst r7,#3
    bne bad
    ldr r0,[r7]
    ldr r1,outer_type
    cmp r0,r1
    bne bad
    add r7,r7,#0x2400
    ldr r7,[r7,#24]
    cmp r7,#0x08000000
    blo bad
    ldr r0,main_limit
    cmp r7,r0
    bhi bad
    tst r7,#3
    bne bad
    ldr r0,[r7]
    ldr r1,main_type
    cmp r0,r1
    bne bad
    ldr r0,state
    str r0,[sp]
    str r7,[sp,#4]
    add r0,sp,#44
    str r0,[sp,#8]
    str r5,[sp,#12]
    add r0,sp,#52
    str r0,[sp,#16]
    str r6,[sp,#20]
    ldr r0,[r4,#16]
    str r0,[sp,#24]
    ldm r4,{r0-r3}
    add r8,sp,#28
    stm r8,{r0-r3}
    adr r0,constants
    add r1,sp,#44
    mov r2,#8
copy:
    ldr r3,[r0],#4
    str r3,[r1],#4
    subs r2,r2,#1
    bne copy
    mov r0,sp
    ldr r12,[sp,#76]
    cmp r12,#0
    bne explicit_capture
    bl hud_owner_source_prepare
    b done
explicit_capture:
.ifdef HUD_SHADER_HOLD_254
    bl hud_owner_source_capture_254
.else
    bl hud_owner_source_capture
.endif
    b done
bad:
    mov r0,#0
done:
    add sp,sp,#80
    pop {r4-r8,pc}
state: .word 0x010fd000
outer_global: .word 0x01037c0c
outer_limit: .word 0x0fffdbe4
main_limit: .word 0x0ffffd74
outer_type: .word 0x00e4466c
main_type: .word 0x00e4b2c0
constants:
    .word 0x950920d6,0x3516c3d2
    /* Immutable text source. EV496 moves the physical anchor from y80 to y40
     * after EV495 visibly overlapped the centered village hunter. */
.ifdef HUD_TOP_POSITION_496
.ifdef HUD_REVERSE_Y_498
.ifdef HUD_RED_CROSS_500
.ifdef HUD_X_SIGN_502
    .word 0x43300000,0x430c0000,0,0x41400000
.ifdef HUD_AMMO_SQUARE_504
    .word 0x41400000
.else
    .word 0x41600000
.endif
    .word 0xffffffff
.else
    .word 0x43600000,0x430c0000,0,0x41400000,0x41600000,0xffffffff
.endif
.else
    .word 0x43480000,0x42f00000,0,0x41400000,0x41600000,0xffffffff
.endif
.else
    .word 0x43480000,0x42200000,0,0x41400000,0x41600000,0xffffffff
.endif
.else
    .word 0x43480000,0x42a00000,0,0x41400000,0x41600000,0xffffffff
.endif

/* Explicit preparation-only interception MODEL, never installed/auto-routed.
 * Requires caller-proven writable stack and native confinement. Full CPU save.
 * Uses the same exact AED60C argument ABI as the accepted empty tail entry.
 */
.fpu vfp
.global hud_fixed123_prepare_entry_248
.global hud_fixed123_prepare_fault_248
hud_fixed123_prepare_entry_248:
    push {r0-r12,lr}
    mrs r0,cpsr
    vmrs r1,fpscr
    push {r0,r1}
    vpush {d0-d15}
    tst sp,#7
    bne entry_restore
    add r0,sp,#192
    ldr r1,[sp,#160]
    ldr r2,[sp,#164]
    ldr r3,[sp,#168]
    sub sp,sp,#24
    stm sp,{r0-r3}
    .ifdef HUD_VISITS_600
    mov r0,#600
    .else
    mov r0,#180
    .endif
    str r0,[sp,#16]
    mov r0,sp
    bl hud_fixed123_prepare_248
    add sp,sp,#24
    cmp r0,#1
    bhi entry_fault
entry_restore:
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
    mov r2,r8
    ldr pc,entry_continuation
entry_fault:
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
hud_fixed123_prepare_fault_248:
    b hud_fixed123_prepare_fault_248
entry_continuation: .word 0x00aed610

/* EV250 separate explicit capture CPU entry, dormant and uninstalled. */
.fpu vfp
.global hud_fixed123_capture_entry_250
.global hud_fixed123_capture_fault_250
hud_fixed123_capture_entry_250:
    push {r0-r12,lr}
    mrs r0,cpsr
    vmrs r1,fpscr
    push {r0,r1}
    vpush {d0-d15}
    tst sp,#7
    bne capture_entry_restore
    add r0,sp,#192
    ldr r1,[sp,#160]
    ldr r2,[sp,#164]
    ldr r3,[sp,#168]
    sub sp,sp,#24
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
    cmp r0,#1
    bhi capture_entry_fault
capture_entry_restore:
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
    mov r2,r8
    ldr pc,capture_entry_continuation
capture_entry_fault:
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
hud_fixed123_capture_fault_250:
    b hud_fixed123_capture_fault_250
capture_entry_continuation: .word 0x00aed610
