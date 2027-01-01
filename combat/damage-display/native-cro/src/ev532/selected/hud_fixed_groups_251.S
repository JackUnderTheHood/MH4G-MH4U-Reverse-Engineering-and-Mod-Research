/* EV251 optional private scene data. Caller owns/pins complete page and
 * serializes initialization/use. No native allocation, free or lifetime lease.
 * +3480 immutable64, +34C0 GRP1 commit; never regenerate after publication.
 */
.syntax unified
.arm
.text
.global hud_fixed_groups_init_251
hud_fixed_groups_init_251:
    push {r4-r6,lr}
    mov r4,r0
    tst r4,#15
    bne bad_init
    cmp r4,#0
    beq bad_init
    adds r0,r4,#0x4000
    bcs bad_init
    add r5,r4,#0x3400
    add r5,r5,#0x80
    mov r0,r5
    mov r1,#17
check_zero:
    ldr r2,[r0],#4
    cmp r2,#0
    bne bad_init
    subs r1,r1,#1
    bne check_zero
.ifdef HUD_ZERO_283
    /* State initialization owns/zeros the full page. Reject dirty zero16
     * before publishing GRP1; never silently overwrite corruption. */
    add r0,r5,#0x1a0
    mov r1,#4
check_private_zero:
    ldr r2,[r0],#4
    cmp r2,#0
    bne bad_init
    subs r1,r1,#1
    bne check_private_zero
.endif
    mov r0,r5
.ifdef HUD_TEXT_GROUP_476
    bl hud_text_group_source_476
.else
    adr r1,identity_input
.endif
.ifdef HUD_TILT_POSITION_484
    /* The text style is in upright 400x240 coordinates, while this native
     * shader consumes a centered 240x400 tilted transform.  For the fixed
     * physical anchor, the selected c17/c18 translation is centered and
     * vertically biased for the tilted viewport.
     * Gate the expected source and copy to a call-scoped aligned buffer; the
     * published source record remains immutable. */
    cmp r1,#0
    beq bad_init
    ldr r2,[r1]
    ldr r3,fixed_physical_x_484
    cmp r2,r3
    bne bad_init
    ldr r2,[r1,#4]
    ldr r3,fixed_physical_y_484
    cmp r2,r3
    bne bad_init
    sub sp,sp,#40
    mov r0,sp
    mov r6,#10
copy_tilt_input_484:
    ldr r2,[r1],#4
    str r2,[r0],#4
    subs r6,r6,#1
    bne copy_tilt_input_484
.ifdef HUD_RED_CROSS_500
.ifdef HUD_X_SIGN_502
    ldr r2,=0x41c00000
.else
    ldr r2,=0xc1c00000
.endif
.else
    mov r2,#0
.endif
    str r2,[sp]
    ldr r2,fixed_tilt_y_484
    str r2,[sp,#4]
    mov r1,sp
.endif
    mov r2,#64
.ifdef HUD_TILT_POSITION_484
    mov r0,r5
.endif
    bl hud_fixed_transform_244
.ifdef HUD_TILT_POSITION_484
    add sp,sp,#40
.endif
    cmp r0,#1
    bne bad_init
.ifdef HUD_CONTROL_ROW1_481
    /* material 00000101 selects native control row1.  Construct the same
     * private row only after every fallible input/transform check passed. */
    mov r0,#1
    str r0,[r5,#0x1a0]
.endif
    ldr r1,commit
    str r1,[r5,#64]
    pop {r4-r6,pc}
bad_init:
    mov r0,#0
    pop {r4-r6,pc}
.global hud_fixed_groups_apply_251
hud_fixed_groups_apply_251:
    push {r4,lr}
    mov r4,r1
    add r0,r0,#0x3400
    add r1,r0,#0x80
    ldr r0,[r1,#64]
    ldr r3,commit
    cmp r0,r3
    bne bad_apply
    ldr r2,[r2]
    mov r0,r4
    mov r3,#64
    bl hud_fixed_group_bind_246
    pop {r4,pc}
bad_apply:
    mov r0,#0
    pop {r4,pc}
commit: .word 0x31505247
.ifdef HUD_TILT_POSITION_484
.ifdef HUD_RED_CROSS_500
.ifdef HUD_X_SIGN_502
fixed_physical_x_484: .word 0x43300000
.else
fixed_physical_x_484: .word 0x43600000
.endif
.else
fixed_physical_x_484: .word 0x43480000
.endif
.ifdef HUD_TOP_POSITION_496
.ifdef HUD_REVERSE_Y_498
.ifdef HUD_RED_CROSS_500
fixed_physical_y_484: .word 0x430c0000
fixed_tilt_y_484: .word 0x41a00000
.else
fixed_physical_y_484: .word 0x42f00000
fixed_tilt_y_484: .word 0
.endif
.else
fixed_physical_y_484: .word 0x42200000
fixed_tilt_y_484: .word 0xc2a00000
.endif
.else
fixed_physical_y_484: .word 0x42a00000
fixed_tilt_y_484: .word 0xc2200000
.endif
.endif
identity_input:
    .word 0,0,0,0,0x3f800000,0x3f800000,0xffffffff,0,0x3f800000,1
