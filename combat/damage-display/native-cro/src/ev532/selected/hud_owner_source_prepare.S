/* EV233 OFFLINE ordinary ABI(request44). NOT a hook or lifetime lease.
 * {state, main, key8, page, style24, epoch, budget, originalSP, owner,
 *  renderer, scratch}. All inputs pinned/readable,
 * disjoint from active stack/page, native teardown excluded by CALLER.
 * Explicit invocation expresses preparation intent only; never arms capture.
 * Build qualification64 on this invocation's stack, then actual prepare/publish.
 * No saved source pointer is evidence of survival on a later draw visit.
 * Full CPU envelope/live stack admission required before future hook use.
 */
.syntax unified
.arm
.text
.global hud_owner_source_prepare
hud_owner_source_prepare:
    push {r4-r10,lr}
    sub sp,sp,#96
    mov r4,r0
    cmp r4,#0
    beq bad
    tst r4,#3
    bne bad
    ldr r5,[r4,#12]
    ldr r6,[r4,#20]
    ldr r7,[r4,#36]
    ldr r8,[r4,#40]
    cmp r7,#0
    cmpne r8,#0
    beq bad
    orr r0,r7,r8
    tst r0,#3
    bne bad
    ldr r0,[r4,#24]
    cmp r0,#1
    blo bad
    cmp r0,#600
    bhi bad
    ldr r0,[r7,#4]
    ldr r1,shape
    cmp r0,r1
    bne bad
    ldr r0,[r8,#36]
    cmp r0,#1
    bhi bad
    ldr r0,[r4,#28]
    mov r1,r7
    bl hud_r3_upper_frame_match
    cmp r0,#1
    bne bad
    /* Request is immutable through this call. Frame check reads only the
     * current borrowed frame; it does not identify a thread or own renderer. */
    ldr r0,[r4,#28]
    ldr r1,[r4,#32]
    str r0,[sp,#32]
    str r1,[sp,#36]
    str r7,[sp,#40]
    str r8,[sp,#44]
    str r6,[sp,#48]
    ldr r0,[r4,#24]
    str r0,[sp,#52]
    add r0,r7,#0x12c
    add r1,sp,#56
    mov r2,#8
copy_views:
    ldr r3,[r0],#4
    str r3,[r1],#4
    subs r2,r2,#1
    bne copy_views
    ldr r0,[r8,#36]
    str r0,[sp,#88]
    ldr r0,shape
    str r0,[sp,#92]
    ldm r4,{r0-r3}
    stm sp,{r0-r3}
    add r0,sp,#32
    str r0,[sp,#16]
    ldr r0,[r4,#16]
    str r0,[sp,#20]
    str r6,[sp,#24]
    add r0,r5,#0x180
    str r0,[sp,#28]
    mov r1,r6
    ldr r2,prepare
    mov r3,sp
    bl hud_owner_prepare_call
    b done
bad:
    mov r0,#0
done:
    add sp,sp,#96
    pop {r4-r10,pc}
shape: .word 0x31c
prepare: .word hud_owner_prepare_publish

/* Separate EXPLICIT capture-intent ABI(request44). Prepare and capture both
 * finish synchronously. Caller must retain main/manager and exclude native
 * teardown for the ENTIRE call, including the gap between owner invocations.
 * This gate gap permits close; a close denies capture and never retries.
 * Not routed from any hook/publisher. No draw, native allocation or loading.
 */
.global hud_owner_source_capture
hud_owner_source_capture:
    push {r4,lr}
    sub sp,sp,#16
    mov r4,r0
    bl hud_owner_source_prepare
    cmp r0,#1
    bne capture_done
    ldr r0,[r4]
    str r0,[sp]
    ldr r0,[r4,#12]
    str r0,[sp,#4]
    ldr r1,[r4,#20]
    str r1,[sp,#8]
    add r0,r0,#0x180
    ldr r2,arm
    mov r3,sp
    bl hud_owner_invoke
capture_done:
    add sp,sp,#16
    pop {r4,pc}
arm: .word hud_owner_arm_capture
