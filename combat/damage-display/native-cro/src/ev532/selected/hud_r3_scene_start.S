.syntax unified
.arm
.text
.global hud_r3_scene_start
/* Dormant owner-only ABI: r0=fresh transaction8, r1=immutable params32:
 * backing,callbacks,renderer,scratch,page,glyphs384,epoch,selector.
 * Caller guarantees disjoint pinned mapped storage, allocator/resource
 * lifetime and serialization against close/reset. Glyph shaping must have
 * completed; this does NOT shape text, capture fonts, arm or draw.
 * txn state0 fresh,1 attempted,2 terminal; result at+4. One cold attempt.
 * Result1=scene prepared + renderer restored;0=failed;2=restore failure.
 * Retain all successful backing refs even if scene later rejects. No retry.
 */
hud_r3_scene_start:
    push {r4-r10,lr}
    mov r4,r0
    mov r5,r1
    cmp r4,#0
    cmpne r5,#0
    beq start_reject
    orr r0,r4,r5
    tst r0,#3
    bne start_reject
    ldr r0,[r4]
    ldr r1,[r4,#4]
    orrs r0,r0,r1
    bne start_reject
    ldr r6,[r5,#16]
    ldr r7,[r5,#24]
    ldr r8,[r5,#8]
    mov r0,#1
    str r0,[r4]
    mov r0,r6
    mov r1,r8
    mov r2,r7
    bl hud_r3_render_save
    cmp r0,#1
    bne start_no_save
    sub sp,sp,#8
    ldr r0,[r5,#28]
    str r0,[sp]
    ldm r5,{r0-r3}
    bl hud_r3_backing_start
    add sp,sp,#8
    mov r9,#0
    cmp r0,#1
    bne start_restore
    mov r0,r6
    ldr r1,[r5,#20]
    ldr r2,[r5,#12]
    mov r3,r7
    bl hud_r3_scene_prepare
    mov r9,r0
start_restore:
    mov r0,r6
    mov r1,r8
    mov r2,r7
    bl hud_r3_render_restore
    cmp r0,#1
    movne r9,#2
    cmp r9,#1
    beq start_terminal
start_close:
    mov r0,r6
    mov r1,r7
    bl hud_r3_display_close
start_terminal:
    str r9,[r4,#4]
    mov r0,#2
    str r0,[r4]
    mov r0,r9
    pop {r4-r10,pc}
start_no_save:
    /* A pre-existing active snapshot is quarantine, not a safe skip. */
    ldr r0,[r6,#0x600]
    cmp r0,#0
    moveq r9,#0
    movne r9,#2
    b start_close
start_reject:
    mov r0,#0
    pop {r4-r10,pc}
