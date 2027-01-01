.syntax unified
.arm
.text
.global hud_r3_immutable_draw
/* Dormant ordinary ABI identical to timed_private_draw. Caller supplies a
 * completed, cache-visible immutable three-vertex range in a pinned direct
 * backing, qualified renderer and serialized page/snapshot lifetime.
 * page+6C holds pinned selector+1 (1 or2), published by its owner ONLY after
 * initial generation completed. Not a GPU fence, not a native frame selector.
 * Neither source vertices nor selector are changed. No free/rearm.
 */
hud_r3_immutable_draw:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r2,r3
    ldr r3,[sp,#24]
    bl hud_r3_display_admit
    cmp r0,#1
    bne immutable_return
    ldr r0,[r4,#104]
    cmp r0,#1
    bne immutable_invalid
    ldr r0,[r4,#108]
    sub r0,r0,#1
    cmp r0,#1
    bhi immutable_invalid
    add r7,r4,#128
    ldr r8,[r7,#4]
    ldr r1,[r8,#36]
    cmp r0,r1
    bne immutable_invalid
    ldr r1,[r8,#32]
    cmp r1,#0
    bne immutable_invalid
    ldr r1,[r7,#16]
    ldr r2,[r4,#260]
    cmp r1,#0
    beq immutable_invalid
    cmp r1,r2
    bne immutable_invalid
    ldr r2,[r8]
    ldr r1,[r2,r0,lsl #2]
    ldrb r1,[r1,#17]
    cmp r1,#1
    beq immutable_invalid
    cmp r1,#2
    beq immutable_invalid
    mov r0,r2
    mov r1,r6
    mov r2,r8
    ldr r12,prepare
    blx r12
    ldr r0,[r7,#20]
    mov r1,r6
    mov r2,r8
    ldr r12,bind
    blx r12
.ifdef HUD_FIXED_GROUPS_251
    mov r0,r4
    mov r1,r6
    ldr r2,[r7,#20]
    bl hud_fixed_groups_apply_251
    cmp r0,#1
    bne immutable_invalid
.endif
    mov r0,r6
    ldr r1,[r6,#0x1a0]
    bl hud_r3_native_batch_room
    cmp r0,#1
    bne immutable_invalid
    mov r0,#0
    str r0,[r8,#28]
    mov r0,#3
    str r0,[r8,#32]
    ldr r0,[r4,#96]
    add r0,r0,#1
    str r0,[r4,#96]
 .ifdef HUD_SHARED_265
    mov r0,r4
    mov r1,r6
    mov r2,r8
    bl hud_unit3_repeat_producer_265
    cmp r0,#1
    bhi immutable_return
    bne immutable_invalid
 .else
    ldr r0,[r7]
    mov r1,r6
    mov r2,r8
    ldr r12,submit
    blx r12
 .endif
    ldr r0,[r4,#100]
    add r0,r0,#1
    str r0,[r4,#100]
    mov r0,#1
immutable_return:
    pop {r4-r8,pc}
immutable_invalid:
    mov r0,r4
    mov r1,r5
    bl hud_r3_display_close
    mov r0,#0
    b immutable_return
prepare: .word 0x00ac9948
bind: .word 0x00ad1710
submit: .word 0x00ace82c
