.syntax unified
.arm
.text
.global hud_r3_batch_room
.global hud_r3_native_batch_room
/* Qualified initialized renderer variant. 5CB67C..69C publishes base34,
 * used38, moving boundary3C, half-capacity40, second-half pointer44.
 * Reject inconsistent publication/overflow; exclude reserved high entries.
 * Not an allocation or lifetime proof. r0=renderer,r1=selected shader. */
hud_r3_native_batch_room:
    tst r0,#3
    bne room_bad
    ldr r2,[r0,#0x40]
    movs r3,r2,lsr #29
    bne room_bad
    ldr r3,[r0,#0x34]
    tst r3,#7
    bne room_bad
    adds r12,r3,r2,lsl #3
    bcs room_bad
    ldr r3,[r0,#0x44]
    cmp r3,r12
    bne room_bad
    ldr r3,[r0,#0x3c]
    cmp r3,r2
    bhi room_bad
    ldr r2,[r0,#0x34]
    add r2,r2,r3,lsl #3
    b hud_r3_batch_room
/* Dormant read-only leaf, NOT a reservation or complete draw admission.
 * r0=qualified renderer, r1=the shader that WILL be selected,
 * r2=qualified exclusive usable entry END, excluding high-side reservations.
 * Caller pins/maps objects and serializes check through one batch submission.
 * Selected 5CE4D0 path only: shader+14==0; <=256 binding words, a trial cap.
 * Draw bytes=192+align16(28+4*n), PLUS16 for one enclosing close.
 * Require two free entries: one draw and one enclosing parent. Conservative
 * even outside a scope. Not enough for arbitrary subsequent native work.
 * No allocation, write, stack or calls. Returns bool r0, clobbers r1-r3,r12.
 */
hud_r3_batch_room:
    orr r3,r0,r1
    tst r3,#3
    bne room_bad
    tst r2,#7
    bne room_bad
    ldrh r3,[r1,#0x14]
    cmp r3,#0
    bne room_bad
    ldr r1,[r1,#0x44]
    cmp r1,#256
    bhi room_bad
    mov r1,r1,lsl #2
    add r1,r1,#43
    bic r1,r1,#15
    add r1,r1,#208
    ldr r3,[r0,#0x14]
    tst r3,#15
    bne room_bad
    ldr r12,[r0,#0x18]
    cmp r12,r3
    blo room_bad
    sub r12,r12,r3
    cmp r12,r1
    blo room_bad
    ldr r3,[r0,#0x34]
    tst r3,#7
    bne room_bad
    cmp r2,r3
    blo room_bad
    sub r2,r2,r3
    mov r2,r2,lsr #3
    ldr r1,[r0,#0x38]
    cmp r1,r2
    bhs room_bad
    sub r2,r2,r1
    cmp r2,#2
    blo room_bad
    mov r0,#1
    bx lr
room_bad:
    mov r0,#0
    bx lr
