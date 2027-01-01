.syntax unified
.arm
.text
.global hud_r3_session_publish
.global hud_r3_start_publish
/* Owner-only ordinary ABI. publish(page, completed_tx16, config40, qual64).
 * qual: originalSP,owner,renderer,native scratch,epoch,budget,views[8],
 * selector,renderer shape. All inputs mapped/pinned/disjoint from record88;
 * owner independently establishes screen/lifetime and serializes this call
 * through subsequent use. Magic-last is NOT an atomic publication protocol.
 * Exact checks reject stale/mismatched inputs; they do not acquire a lease.
 * Only record88 at page+3200 is written, only when entirely fresh.
 */
hud_r3_session_publish:
    push {r4-r10,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    cmp r4,#0
    beq reject
    movs r0,r4,lsl #20
    bne reject
    adds r0,r4,#0x4000
    bcs reject
    cmp r5,#0
    cmpne r6,#0
    cmpne r7,#0
    beq reject
    orr r0,r5,r6
    orr r0,r0,r7
    tst r0,#3
    bne reject
    ldm r5,{r0-r3}
    cmp r0,#2
    cmpeq r1,#1
    cmpeq r2,#2
    cmpeq r3,#1
    bne reject
    ldr r0,[r6,#28]
    cmp r0,r4
    bne reject
    ldr r8,[r7,#16]
    cmp r8,#0
    beq reject
    ldr r0,[r6,#32]
    cmp r0,r8
    bne reject
    ldr r0,[r4,#4]
    cmp r0,r8
    bne reject
    ldr r0,[r4]
    ldr r1,control_magic
    cmp r0,r1
    bne reject
    add r0,r4,#0x4000
    ldr r0,[r0,#-4]
    ldr r1,guard
    cmp r0,r1
    bne reject
    ldr r0,[r4,#8]
    cmp r0,#9
    bne reject
    ldr r0,[r4,#12]
    cmp r0,#0x31
    bne reject
    ldr r0,[r4,#16]
    cmp r0,#1
    bne reject
    ldr r0,[r4,#104]
    cmp r0,#1
    bne reject
    ldr r0,[r4,#0x600]
    ldr r1,[r4,#80]
    orrs r0,r0,r1
    bne reject
    add r0,r4,#256
    ldr r1,[r6,#4]
    cmp r0,r1
    bne reject
    ldr r0,[r0]
    cmp r0,#1
    bne reject
    ldr r0,[r7]
    cmp r0,#0
    beq reject
    tst r0,#7
    bne reject
    ldr r0,[r7,#4]
    cmp r0,#0
    beq reject
    tst r0,#3
    bne reject
    ldr r9,[r7,#8]
    cmp r9,#0
    beq reject
    tst r9,#3
    bne reject
    ldr r0,[r6,#20]
    cmp r0,r9
    bne reject
    ldr r0,[r7,#60]
    ldr r1,shape
    cmp r0,r1
    bne reject
    ldr r0,[r9,#4]
    cmp r0,r1
    bne reject
    add r9,r9,#0x12c
    add r0,r7,#24
    mov r1,#8
check_view:
    ldr r2,[r9],#4
    ldr r3,[r0],#4
    cmp r2,r3
    bne reject
    subs r1,r1,#1
    bne check_view
    ldr r0,[r7,#12]
    cmp r0,#0
    beq reject
    tst r0,#3
    bne reject
    ldr r0,[r0,#36]
    ldr r1,[r7,#56]
    cmp r0,r1
    bne reject
    cmp r1,#1
    bhi reject
    ldr r0,[r7,#20]
    cmp r0,#1
    blo reject
    cmp r0,#600
    bhi reject
    add r9,r4,#0x3200
    mov r0,r9
    mov r1,#22
check_zero:
    ldr r2,[r0],#4
    cmp r2,#0
    bne reject
    subs r1,r1,#1
    bne check_zero
    /* All rejection checks precede writes. Input/output exclusion is an
     * owner precondition; never supply aliases of this record as input. */
    add r0,r7,#4
    ldm r0,{r1-r3}
    add r0,r9,#4
    stm r0,{r1-r3}
    str r4,[r9,#16]
    str r8,[r9,#20]
    ldr r0,[r7,#20]
    str r0,[r9,#24]
    add r0,r9,#40
    str r0,[r9,#28]
    ldr r0,[r7]
    str r0,[r9,#32]
    add r0,r7,#24
    add r1,r9,#48
    mov r2,#10
copy_tail:
    ldr r3,[r0],#4
    str r3,[r1],#4
    subs r2,r2,#1
    bne copy_tail
    ldr r0,record_magic
    str r0,[r9]
    mov r0,#1
    pop {r4-r10,pc}
reject:
    mov r0,#0
    pop {r4-r10,pc}
control_magic: .word 0x31435448
guard: .word 0x33524448
shape: .word 0x31c
record_magic: .word 0x33425248

/* start_publish(tx16,config40,qual64). Same caller preconditions as both
 * children, cold one attempt. Publication failure closes display permission;
 * no release, reset, draw or retry. Native failure2 propagates unchanged. */
hud_r3_start_publish:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    bl hud_r3_text_scene_start
    cmp r0,#1
    bne finished
    ldr r0,[r5,#28]
    mov r1,r4
    mov r2,r5
    mov r3,r6
    bl hud_r3_session_publish
    cmp r0,#1
    beq finished
    ldr r0,[r5,#28]
    ldr r1,[r5,#32]
    bl hud_r3_display_close
    mov r0,#0
finished:
    pop {r4-r8,pc}
