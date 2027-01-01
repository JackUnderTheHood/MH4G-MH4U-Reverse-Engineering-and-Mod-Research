.syntax unified
.arm
.text
.global hud_private_texture_gate
/* Ordinary ABI: r0 owner, r1 renderer, r2 private scratch, r3 first node.
 * stack[0]: seven-word private snapshot: owner,scratch,table,record,texture,
 * payloads,nodes. Caller guarantees readable owned storage and serializes
 * the WHOLE validation/bind/traversal interval. Alignment is not ownership.
 * record is binding-only storage with texture at+D0, NOT a native resource.
 * No global font access, allocation, retain, release, or live attachment.
 */
hud_private_texture_gate:
    push {r0-r8,lr}
    ldr r8,[sp,#40]
    cmp r8,#0
    beq private_reject
    tst r8,#3
    bne private_reject
    mov r4,#0
private_pointer_loop:
    ldr r5,[r8,r4]
    cmp r5,#0
    beq private_reject
    tst r5,#3
    bne private_reject
    add r4,r4,#4
    cmp r4,#28
    bne private_pointer_loop
    ldr r4,[r8]
    cmp r4,r0
    bne private_reject
    ldr r4,[r8,#4]
    cmp r4,r2
    bne private_reject
    ldr r4,[r8,#24]
    cmp r4,r3
    bne private_reject
    ldr r4,[r2,#32]
    cmp r4,#0
    bne private_reject
    ldr r4,[r2,#8]
    cmp r4,#1
    bne private_reject
    ldr r4,[r2,#4]
    ldr r5,[r8,#8]
    cmp r4,r5
    bne private_reject
    ldr r4,[r4]
    ldr r5,[r8,#12]
    cmp r4,r5
    bne private_reject
    ldr r4,[r4,#0xd0]
    ldr r5,[r8,#16]
    cmp r4,r5
    bne private_reject
    ldr r4,[r8,#20]
    ldr r5,[r8,#24]
    mov r7,#3
private_node_loop:
    ldr r6,[r5,#8]
    cmp r6,r4
    bne private_reject
    ldr r6,[r5,#16]
    cmp r6,#0x100
    bne private_reject
    ldr r6,[r4,#4]
    cmp r6,#0
    bne private_reject
    ldr r6,[r4,#8]
    cmp r6,#0
    bne private_reject
    ldr r6,[r5,#20]
    subs r7,r7,#1
    beq private_last_node
    add r5,r5,#36
    cmp r6,r5
    bne private_reject
    add r4,r4,#128
    b private_node_loop
private_last_node:
    cmp r6,#0
    bne private_reject
    /* Explicit refresh avoids inherited same-key renderer cache binding. */
    ldr r0,[r8,#20]
    ldr r1,[sp,#4]
    ldr r2,[sp,#8]
    ldr r12,private_bind
    blx r12
.ifdef HUD_FIXED_GROUPS_251
    sub r0,r8,#128
    ldr r1,[sp,#4]
    ldr r2,[r8,#20]
    bl hud_fixed_groups_apply_251
    cmp r0,#1
    bne private_reject
.endif
.ifdef HUD_R3_ROOM_CHECK
    /* R3-only build: binding has selected the shader. Caller serializes
     * through the single private batch; rejection emits no geometry. */
    ldr r0,[sp,#4]
    ldr r1,[r0,#0x1a0]
    bl hud_r3_native_batch_room
    cmp r0,#1
    bne private_reject
.endif
 .ifdef HUD_SHARED_265
    /* Snapshot is exactly page+80. Scope includes full ACE504 path. */
    sub r0,r8,#128
    ldr r1,[sp,#4]
    ldr r2,[sp,#8]
    ldr r3,[sp,#12]
    bl hud_unit3_first_producer_265
    add sp,sp,#16
    pop {r4-r8,pc}
 .else
    pop {r0-r8,lr}
    ldr pc,private_draw
 .endif
private_reject:
    pop {r0-r8,lr}
    mov r0,#0
    bx lr
private_bind: .word 0x00ad1710
private_draw: .word 0x00ace504

.fpu vfp
.global hud_private_texture_preserved
/* Same arguments/snapshot. Discards return and restores CPU, not renderer
 * memory. Caller still proves downstream stack capacity and draw context. */
hud_private_texture_preserved:
    push {r0-r12,lr}
    mrs r0,cpsr
    vmrs r1,fpscr
    push {r0,r1}
    vpush {d0-d15}
    sub sp,sp,#8
    ldr r12,[sp,#200]
    str r12,[sp]
    ldr r0,[sp,#144]
    ldr r1,[sp,#148]
    bl hud_private_texture_gate
    add sp,sp,#8
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
    bx lr
