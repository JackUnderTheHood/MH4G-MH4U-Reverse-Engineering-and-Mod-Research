.syntax unified
.arm
.text
.global hud_r3_text_scene_start
/* Private cold startup, ordinary ABI. r0=fresh transaction16,
 * r1=immutable config40: text arena4096,capture112,style24,backing52,
 * callbacks,renderer,scratch40,page16KiB,epoch,selector.
 * Caller owns/maps/disjoins all storage, pins code/texture/allocator,
 * serializes through return, and supplies private-shaping build.
 * Outer state/result at0/4; nested scene transaction at8/12.
 * No activation, capture, hook, bridge publication or release here.
 * Failed/finished attempts cannot retry. Result2 is quarantine, not success.
 */
hud_r3_text_scene_start:
    push {r4-r8,lr}
    sub sp,sp,#32
    mov r4,r0
    mov r5,r1
    cmp r4,#0
    cmpne r5,#0
    beq bad
    orr r0,r4,r5
    tst r0,#3
    bne bad
    ldm r4,{r0-r3}
    orr r0,r0,r1
    orr r0,r0,r2
    orrs r0,r0,r3
    bne bad
    mov r0,#1
    str r0,[r4]
    ldm r5,{r0-r2}
    bl hud_r3_text_prepare
    cmp r0,#1
    bne shape_failed
    ldr r6,[r5]
    ldr r6,[r6,#8]
    add r7,r5,#12
    ldm r7,{r0-r3}
    stm sp,{r0-r3}
    ldr r0,[r5,#28]
    str r0,[sp,#16]
    str r6,[sp,#20]
    ldr r0,[r5,#32]
    str r0,[sp,#24]
    ldr r0,[r5,#36]
    str r0,[sp,#28]
    add r0,r4,#8
    mov r1,sp
    bl hud_r3_scene_start
    b terminal
shape_failed:
    ldr r0,[r5,#28]
    ldr r1,[r5,#32]
    bl hud_r3_display_close
    mov r0,#0
terminal:
    str r0,[r4,#4]
    mov r1,#2
    str r1,[r4]
    add sp,sp,#32
    pop {r4-r8,pc}
bad:
    mov r0,#0
    add sp,sp,#32
    pop {r4-r8,pc}
