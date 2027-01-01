.syntax unified
.arm
.text
.global hud_r3_capture_prepare
.extern hud_r3_capture_resolve
/* OFFLINE owner-only initialization, NOT thread-safe publication.
 * r0=qualified pinned framework state, r1=qualified live main,
 * r2=readable aligned8-byte font key (lo,hi) supplied by the admitted owner.
 * Caller EXCLUDES competing prepare/arm/reset/close for the whole call.
 * No manager lifetime acquisition, key discovery, arm, allocation or retain.
 * Fresh unarmed control/context only; writes exactly context16 on success.
 */
hud_r3_capture_prepare:
    push {r4-r8,lr}
    mov r4,r1
    mov r5,r2
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq prepare_bad
    ldr r6,[r0,#4]
    ldr r0,[r6,#8]
    cmp r0,#0
    bne prepare_bad
    ldr r0,[r6,#16]
    cmp r0,#0
    bne prepare_bad
    add r7,r6,#64
    ldm r7,{r0-r3}
    orr r0,r0,r1
    orr r0,r0,r2
    orrs r0,r0,r3
    bne prepare_bad
    ldr r0,[r6,#256]
    cmp r0,#0
    bne prepare_bad
    cmp r4,#0x08000000
    blo prepare_bad
    ldr r0,main_limit
    cmp r4,r0
    bhi prepare_bad
    tst r4,#3
    bne prepare_bad
    ldr r0,[r4]
    ldr r1,main_table
    cmp r0,r1
    bne prepare_bad
    ldr r8,[r4,#0x288]
    cmp r8,#0x08000000
    blo prepare_bad
    ldr r0,manager_limit
    cmp r8,r0
    bhi prepare_bad
    tst r8,#3
    bne prepare_bad
    ldr r0,manager_global
    ldr r0,[r0]
    cmp r0,r8
    bne prepare_bad
    ldr r0,[r8]
    ldr r1,manager_table
    cmp r0,r1
    bne prepare_bad
    cmp r5,#0
    beq prepare_bad
    tst r5,#3
    bne prepare_bad
    ldm r5,{r1,r2}
    orrs r0,r1,r2
    beq prepare_bad
    add r3,r6,#256
    mov r0,r8
    stm r7,{r0-r3}
    mov r0,#1
    pop {r4-r8,pc}
prepare_bad:
    mov r0,#0
    pop {r4-r8,pc}
main_limit: .word 0x0ffffd74
manager_limit: .word 0x0fff5f7c
main_table: .word 0x00e4b2c0
manager_table: .word 0x00e4c638
manager_global: .word 0x01037c58
