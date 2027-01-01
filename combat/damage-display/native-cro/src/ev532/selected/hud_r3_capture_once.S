.syntax unified
.cpu mpcore
.arm
.text
.global hud_r3_capture_once
.extern hud_try_enter
.extern hud_finish
.extern hud_capture_lock_scope
.extern hud_capture_123_font_callback
/* OFFLINE ordinary ABI, no hook, no automatic activation.
 * r0=qualified R3 descriptor32, r1=expected nonzero epoch,r2=context16.
 * Caller guarantees descriptor/page/code lifetime, serial init/close ownership,
 * source lifetime and capture admission. Range checks are NOT ownership proof.
 * Private cold page: control[0,64), context[64,80), capture[256,368).
 * Context must contain qualified manager/font keys and out=page+256.
 * One try_enter per page; successful or rejected capture both consume attempt.
 * finish failure stays pinned. Close only revokes admission, never frees.
 * result31=captured,32=capture rejected. No native texture release/reset here.
 */
hud_r3_capture_once:
    push {r4-r8,lr}
    mov r4,r0
    mov r6,r1
    mov r7,r2
    cmp r4,#0
    beq once_bad
    tst r4,#3
    bne once_bad
    cmp r6,#0
    beq once_bad
    ldr r0,[r4]
    cmp r0,#2
    bne once_bad
    ldr r0,[r4,#12]
    cmp r0,r6
    bne once_bad
    ldr r0,[r4,#8]
    cmp r0,#0x4000
    blo once_bad
    ldr r5,[r4,#4]
    cmp r5,#0x08000000
    blo once_bad
    ldr r0,page_limit
    cmp r5,r0
    bhi once_bad
    movs r0,r5,lsl #20
    bne once_bad
    add r0,r5,#64
    cmp r7,r0
    bne once_bad
    ldr r0,[r7,#12]
    add r1,r5,#256
    cmp r0,r1
    bne once_bad
    ldr r0,[r1]
    cmp r0,#0
    bne once_bad
    add r0,r5,#0x4000
    ldr r0,[r0,#-4]
    ldr r1,guard
    cmp r0,r1
    bne once_bad
    mov r0,r5
    mov r1,r6
    bl hud_try_enter
    cmp r0,#1
    bne once_bad
    ldr r0,[r7]
    ldr r1,callback
    mov r2,r7
    bl hud_capture_lock_scope
    mov r8,r0
    mov r0,r5
    mov r1,r6
    cmp r8,#1
    moveq r2,#0x31
    movne r2,#0x32
    bl hud_finish
    cmp r0,#1
    bne once_bad
    ldr r0,[r5,#8]
    tst r0,#16
    bne once_bad
    mov r0,r8
    pop {r4-r8,pc}
once_bad:
    mov r0,#0
    pop {r4-r8,pc}
page_limit: .word 0x0fffc000
guard: .word 0x33524448
callback: .word hud_capture_123_font_callback
