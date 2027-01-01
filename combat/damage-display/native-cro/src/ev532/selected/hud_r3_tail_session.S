.syntax unified
.arm
.text
.global hud_r3_tail_session
/* Optional model callback, not installation/admission. OriginalSP,owner,
 * renderer,scratch. Resolver chain/page/record must remain pinned throughout.
 * Cold owner publishes record88 at page+3200 ONLY AFTER full startup and
 * independent viewport qualification. First48 are visit bridge record;
 * +48..80 contain two renderer view groups, +80 selector, +84 shape31C.
 * Exact matches are filters, NOT screen semantics or a lifecycle lease.
 */
hud_r3_tail_session:
    push {r0-r4,lr}
    ldr r0,state
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq rejected
    ldr r4,[r0,#4]
    ldr r0,[r4,#104]
    cmp r0,#1
    bne rejected
    add r4,r4,#0x3200
    ldr r0,[r4,#20]
    cmp r0,r1
    bne rejected
    ldr r0,[r4,#16]
    add r0,r0,#0x3200
    cmp r0,r4
    bne rejected
    ldr r2,[sp,#8]
    cmp r2,#0
    beq rejected
    tst r2,#3
    bne rejected
    ldr r0,[r4,#8]
    cmp r0,r2
    bne rejected
    ldr r0,[r4,#84]
    ldr r1,shape
    cmp r0,r1
    bne rejected
    ldr r0,[r2,#4]
    cmp r0,r1
    bne rejected
    /* Trial-specific original layout-tail phase from runtime193/194.
     * Channel0/category1/depth1 are necessary filters, not top-screen proof.
     * Do not reset bits6/7: the native caller owns their current values. */
    ldr r0,[r2,#0x1bc]
    mov r1,r0,lsr #16
    cmp r1,#1
    bne rejected
    tst r0,#0x3e
    bne rejected
    add r0,r2,#0x6600
    ldr r0,[r0,#0xe8]
    cmp r0,#1
    bne rejected
    /* Conservative observed binding-shape filter. A matching viewport with
     * zero targets can still emit commands (test_hud_draw_inherited_view).
     * Never dereference these borrowed pointers here. Nonzero/aligned and
     * mask1/9 are NOT screen identity, lifetime, or GPU admission proofs.
     * AED72C..754 synchronizes views and ORs8; bit8 alone lacks binding. */
    ldr r0,[r2,#0x120]
    cmp r0,#0
    beq rejected
    tst r0,#3
    bne rejected
    ldr r0,[r2,#0x124]
    cmp r0,#0
    beq rejected
    tst r0,#3
    bne rejected
    ldr r0,[r2,#0x128]
    cmp r0,#1
    beq target_shape_ok
    cmp r0,#9
    bne rejected
target_shape_ok:
    add r2,r2,#0x12c
    add r3,r4,#48
    mov r12,#8
views:
    ldr r0,[r2],#4
    ldr r1,[r3],#4
    cmp r0,r1
    bne rejected
    subs r12,r12,#1
    bne views
    ldr r3,[sp,#12]
    cmp r3,#0
    beq rejected
    tst r3,#3
    bne rejected
    ldr r0,[r4,#12]
    cmp r0,r3
    bne rejected
    /* Current native copy may be either binary phase after startup.
     * Keep the captured qualification and published-session values binary
     * and mutually consistent.  These are not the private backing selector. */
    ldr r0,[r3,#36]
    cmp r0,#1
    bhi rejected
    ldr r1,[r4,#80]
    cmp r1,#1
    bhi rejected
    ldr r2,[r4,#-0x88]
    cmp r2,r1
    bne rejected
    /* Qualified saved frame must be mapped through originalSP+C8. This is
     * an exact version/frame filter, not an unwinder or mapping probe. */
    ldr r0,[sp]
    ldr r1,[r4,#32]
    cmp r0,r1
    bne rejected
    ldr r1,[sp,#8]
    bl hud_r3_upper_frame_match
    cmp r0,#1
    bne rejected
    ldm sp,{r0-r3}
    sub sp,sp,#8
    str r4,[sp]
    bl hud_r3_visit_bridge
    add sp,sp,#8
    b returned
rejected:
    mov r0,#0
returned:
    ldr r4,[sp,#16]
    ldr lr,[sp,#20]
    add sp,sp,#24
    bx lr
state: .word 0x010fd000
shape: .word 0x31c

.global hud_r3_upper_frame_match
/* r0=qualified original tail SP, r1=renderer. Caller owns readable C8 bytes.
 * No guest writes, stack, calls or dynamic pointer chase. Exact196 ancestry.
 * Returns bool. Necessary CPU upper-path filter, not resource/GPU admission. */
hud_r3_upper_frame_match:
    tst r0,#7
    bne frame_bad
    cmp r0,#0x08000000
    blo frame_bad
    adds r2,r0,#0xc8
    bcs frame_bad
    cmp r2,#0x10000000
    bhi frame_bad
    ldr r2,[r0,#0x3c]
    ldr r3,draw_return
    cmp r2,r3
    bne frame_bad
    ldr r2,[r0,#0xc4]
    ldr r3,upper_return
    cmp r2,r3
    bne frame_bad
    ldr r2,[r0,#0xa0]
    cmp r2,#0
    bne frame_bad
    ldr r2,[r0,#0x30]
    cmp r2,r1
    bne frame_bad
    ldr r2,[r0,#0x98]
    cmp r2,r1
    bne frame_bad
    ldr r2,[r0,#0x2c]
    cmp r2,#0
    beq frame_bad
    tst r2,#3
    bne frame_bad
    ldr r3,[r0,#0x94]
    cmp r2,r3
    bne frame_bad
    adds r2,r2,#0x18
    bcs frame_bad
    ldr r3,[r0,#0x1c]
    cmp r2,r3
    bne frame_bad
    ldr r2,[r0,#0x34]
    cmp r2,#0
    beq frame_bad
    ldr r3,[r0,#0x9c]
    cmp r2,r3
    bne frame_bad
    mov r0,#1
    bx lr
frame_bad:
    mov r0,#0
    bx lr
draw_return: .word 0x00ad790c
upper_return: .word 0x00bdbba0
