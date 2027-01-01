/* Dormant model. Caller pins resolver chain, page, gate and dependencies.
 * Cold publication record at page+3400: OTB1, gate pointer, epoch.
 * No initializer or live installation exists yet. Context is stack-local:
 * reentry cannot overwrite another invocation's arguments before gate entry.
 * Default callback draws an already started session. Optional OWNED_STARTUP
 * callback permits one qualified startup, still under this same owner gate.
 * Preparation/capture/publication and lifetime acquisition remain external.
 */
.syntax unified
.arm
.text
.global hud_owned_tail_bridge
hud_owned_tail_bridge:
    push {r0-r4,lr}
    ldr r0,state
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq skip
    ldr r4,[r0,#4]
    add r2,r4,#0x3400
    ldr r0,[r2]
    ldr r3,magic
    cmp r0,r3
    bne skip
    ldr r0,[r2,#8]
    cmp r0,r1
    bne skip
    ldr r2,[r2,#4]
    cmp r2,#0
    beq skip
    tst r2,#3
    bne skip
    sub sp,sp,#40
    ldr r0,state
    str r0,[sp]
    str r4,[sp,#4]
    str r1,[sp,#8]
    str r2,[sp,#12]
    add r0,sp,#40
    ldm r0,{r0-r3}
    add r4,sp,#16
    stm r4,{r0-r3}
    mov r0,#0
    str r0,[sp,#32]
    ldr r0,[sp,#12]
    ldr r1,[sp,#8]
    ldr r2,callback
    mov r3,sp
    bl hud_owner_invoke
    add sp,sp,#40
    add sp,sp,#16
    pop {r4,pc}
skip:
    mov r0,#0
    add sp,sp,#16
    pop {r4,pc}
state: .word 0x010fd000
magic: .word 0x3142544f
callback: .word hud_owner_draw_callback
