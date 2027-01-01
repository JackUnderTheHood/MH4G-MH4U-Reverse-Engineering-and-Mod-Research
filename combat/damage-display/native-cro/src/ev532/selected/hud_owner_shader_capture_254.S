.syntax unified
.arm
.text
.global hud_owner_source_capture_254
/* Optional request44 ABI: source preparation then ONE owned callback which
 * holds shader first, captures font/texture second. Native chains, private page
 * and manager lifetime must be protected by caller across this whole interval.
 * A partial acquisition closes the owner; held data is quarantined, not freed.
 * No rearm/release, native allocation, draw or installed caller here.
 */
hud_owner_source_capture_254:
    push {r4,lr}
    sub sp,sp,#16
    mov r4,r0
    bl hud_owner_source_prepare
    cmp r0,#1
    bne done
    ldr r0,[r4]
    str r0,[sp]
    ldr r0,[r4,#12]
    str r0,[sp,#4]
    ldr r1,[r4,#20]
    str r1,[sp,#8]
    ldr r2,[r4,#4]
    str r2,[sp,#12]
    add r0,r0,#0x180
    ldr r2,callback
    mov r3,sp
    bl hud_owner_invoke
done:
    add sp,sp,#16
    pop {r4,pc}
shader_then_font:
    push {r4-r6,lr}
    sub sp,sp,#24
    mov r4,r0
    ldr r5,[r4,#4]
    ldr r0,[r4,#12]
    ldr r1,[r0]
    ldr r2,main_type
    cmp r1,r2
    bne bad
    ldr r6,[r0,#0x288]
    ldr r1,manager_global
    ldr r1,[r1]
    cmp r6,r1
    bne bad
    cmp r6,#0
    beq bad
    ldr r0,[r0,#0x2a8]
    ldr r1,shader_global
    ldr r1,[r1]
    cmp r0,r1
    bne bad
    cmp r0,#0
    beq bad
    ldr r1,[r0]
    ldr r2,shader_manager_type
    cmp r1,r2
    bne bad
    ldr r0,[r0,#20]
    cmp r0,#0
    beq bad
    str r0,[sp,#12]
    str r6,[sp]
    ldr r0,key_lo
    str r0,[sp,#4]
    ldr r0,key_hi
    str r0,[sp,#8]
    add r0,r5,#0x3400
    add r0,r0,#0xe0
    str r0,[sp,#16]
    mov r0,sp
    bl hud_shader_hold_253
    cmp r0,#1
    bne bad
    mov r0,r4
    bl hud_owner_arm_capture
.ifdef HUD_SHARED_265
    cmp r0,#1
    bne bad
    /* Same owned callback; main/layout/manager lifetime and writer exclusion
     * remain explicit caller requirements across ALL three acquisitions. */
    ldr r0,layout_global
    ldr r0,[r0]
    cmp r0,#0
    beq bad
    tst r0,#3
    bne bad
    ldr r1,[r0]
    ldr r2,layout_type
    cmp r1,r2
    bne bad
    ldr r0,[r0,#0xfc]
    cmp r0,#0
    beq bad
    tst r0,#3
    bne bad
    str r0,[sp,#12]
 .ifdef HUD_SOURCE_268
    /* Expected resource is a compare-only token until protected lookup.
     * Do not dereference the borrowed resource before taking its cache locks. */
    mov r1,#0
 .else
    ldr r1,[r0,#0xd0]
 .endif
    str r1,[sp,#16]
    str r6,[sp]
    ldr r0,unit_lo
    str r0,[sp,#4]
    ldr r0,unit_hi
    str r0,[sp,#8]
    add r0,r5,#0x3500
    str r0,[sp,#20]
    mov r0,sp
    bl hud_unit3_hold_263
.endif
    b finish
bad:
    mov r0,#0
finish:
    add sp,sp,#24
    pop {r4-r6,pc}
callback: .word shader_then_font
main_type: .word 0x00e4b2c0
shader_manager_type: .word 0x00e4c4f0
manager_global: .word 0x01037c58
shader_global: .word 0x01037c3c
key_lo: .word 0xdb7ab37d
key_hi: .word 0x682b1925

.global hud_shader_hold_current_254
/* Read-only rejection gate(page). Identity checks only, NOT a lease.
 * Caller protects global manager chains and held page through final use. */
hud_shader_hold_current_254:
    add r12,r0,#0x3400
    add r12,r12,#0xe0
    ldr r0,[r12]
    ldr r1,hold_magic
    cmp r0,r1
    bne not_current
    ldr r0,manager_global
    ldr r0,[r0]
    ldr r1,[r12,#4]
    cmp r0,r1
    bne not_current
    ldr r0,shader_global
    ldr r0,[r0]
    cmp r0,#0
    beq not_current
    ldr r1,[r0]
    ldr r2,shader_manager_type
    cmp r1,r2
    bne not_current
    ldr r0,[r0,#20]
    ldr r1,[r12,#8]
    cmp r0,r1
    bne not_current
    mov r0,#1
    bx lr
not_current:
    mov r0,#0
    bx lr
hold_magic: .word 0x31444853

.ifdef HUD_SHARED_265
layout_global: .word 0x01037ea0
layout_type: .word 0x00e4c5d8
unit_lo: .word 0x87df53b1
unit_hi: .word 0x3756ee15
.endif
