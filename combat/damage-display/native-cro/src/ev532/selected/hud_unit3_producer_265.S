/* EV265 full native producers, ordinary ABI(page,renderer,scratch,node).
 * Explicit owner-held lifetime/serialization required. No GPU retirement.
 * page3500..3528 belongs exclusively to retained EV263 record. */
.syntax unified
.arm
.text
.ifdef HUD_PRIVATE_B_354
.global hud_unit3_first_inner_354
.global hud_unit3_repeat_inner_354
hud_unit3_first_inner_354:
    mov r12,#0
    b common
hud_unit3_repeat_inner_354:
    mov r12,#1
.else
.global hud_unit3_first_producer_265
.global hud_unit3_repeat_producer_265
hud_unit3_first_producer_265:
    mov r12,#0
    b common
hud_unit3_repeat_producer_265:
    mov r12,#1
.endif
common:
    push {r4,lr}
    sub sp,sp,#24
    str r12,[sp,#16]
    str r0,[sp,#20]
    add r4,r0,#128
    ldr r4,[r4]
    stm sp,{r4}
    str r1,[sp,#4]
    str r2,[sp,#8]
    str r3,[sp,#12]
 .ifdef HUD_RAW_267
    adr r2,with_unit3
    mov r3,sp
    bl hud_raw_scope_267
 .else
    add r0,r0,#0x3500
    adr r2,produce
    mov r3,sp
    bl hud_unit3_binding_scope_264
 .endif
    add sp,sp,#24
    pop {r4,pc}
produce:
    push {r4,lr}
    mov r4,r0
    ldr r12,[r4,#16]
    cmp r12,#0
    ldreq r12,first
    ldrne r12,repeat
    ldm r4,{r0-r3}
    blx r12
    /* Native routines are void. Success means returned, not GPU/pixels. */
    mov r0,#1
    pop {r4,pc}
first: .word 0x00ace504
repeat: .word 0x00ace82c

.ifdef HUD_RAW_267
with_unit3:
    mov r3,r0
    ldr r1,[r3,#4]
    ldr r0,[r3,#20]
    add r0,r0,#0x3500
    adr r2,produce
    b hud_unit3_binding_scope_264
.endif
