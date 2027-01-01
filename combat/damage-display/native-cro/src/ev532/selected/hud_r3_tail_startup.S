.syntax unified
.arm
.text
.global hud_r3_tail_startup
/* Optional dormant tail dispatcher(originalSP,owner,renderer,scratch).
 * Prepared/captured page, pinned chain/resources and serialized render-domain
 * caller REQUIRED. Matching context is not a lease or thread identity proof.
 * First qualified invocation starts only; subsequent invocations draw.
 */
hud_r3_tail_startup:
    push {r0-r8,lr}
    ldr r0,framework
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq skip
    ldr r4,[r0,#4]
    mov r8,r1
    add r5,r4,#0x3000
    add r6,r5,#320
    /* Validate current context against prepared immutable qualification. */
    ldm sp,{r0-r3}
    ldm r6,{r7,r12}
    cmp r0,r7
    cmpeq r1,r12
    bne skip
    ldr r7,[r6,#8]
    cmp r2,r7
    bne skip
    cmp r2,#0
    beq skip
    tst r2,#3
    bne skip
    ldr r7,[r6,#12]
    cmp r3,r7
    bne skip
    cmp r3,#0
    beq skip
    tst r3,#3
    bne skip
    /* The native copy selector rotates.  Initial construction still
     * requires its captured phase.  State is read here only for this decision;
     * it is deliberately reloaded after view/frame checks before dispatch. */
    ldr r7,[r3,#36]
    ldr r12,[r6,#56]
    cmp r7,#1
    bhi skip
    ldr r0,[r5]
    cmp r0,#2
    cmpne r7,r12
    bne skip
    ldr r7,[r2,#4]
    ldr r12,shape
    cmp r7,r12
    bne skip
    ldr r7,[r2,#0x1bc]
    mov r12,r7,lsr #16
    cmp r12,#1
    bne skip
    tst r7,#0x3e
    bne skip
    add r7,r2,#0x6600
    ldr r7,[r7,#0xe8]
    cmp r7,#1
    bne skip
    ldr r7,[r2,#0x120]
    cmp r7,#0
    beq skip
    tst r7,#3
    bne skip
    ldr r7,[r2,#0x124]
    cmp r7,#0
    beq skip
    tst r7,#3
    bne skip
    ldr r7,[r2,#0x128]
    cmp r7,#1
    beq target_ok
    cmp r7,#9
    bne skip
target_ok:
    add r7,r2,#0x12c
    add r12,r6,#24
    mov r1,#8
views:
    ldr r0,[r7],#4
    ldr r3,[r12],#4
    cmp r0,r3
    bne skip
    subs r1,r1,#1
    bne views
    ldr r0,[sp]
    mov r1,r2
    bl hud_r3_upper_frame_match
    cmp r0,#1
    bne skip
    ldr r0,[r5]
    cmp r0,#0
    bne existing
    mov r0,r4
    mov r1,r8
    bl hud_r3_workspace_start
    cmp r0,#1
    bhi returned
    b skip
existing:
    cmp r0,#2
    bne skip
    ldr r0,[r5,#4]
    cmp r0,#1
    bhi returned
    bne skip
    ldm sp,{r0-r3}
    bl hud_r3_tail_session
    b returned
skip:
    mov r0,#0
returned:
    add sp,sp,#16
    pop {r4-r8,pc}
framework: .word 0x010fd000
shape: .word 0x31c
