.syntax unified
.arm
.text
.global hud_r3_render_save
.global hud_r3_render_restore
/* Ordinary ABI r0=owned pinned16KiB page,r1=qualified renderer,r2=epoch.
 * Caller serializes save -> draw -> restore, excluding reset/free/reentry.
 * Private metadata600..610, bytes1000..1D60; fixed observed count31C only.
 * No native save-slot/depth use, no native calls. Restores even after close
 * if retained page identity and renderer still match. No pointer-lifetime
 * acquisition. Renderer/page must be readable, writable, nonoverlapping.
 */
hud_r3_render_save:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    bl snap_validate
    cmp r0,#1
    bne snap_bad
    ldr r0,[r4,#8]
    cmp r0,#9
    bne snap_bad
    add r7,r4,#0x600
    ldr r0,[r7]
    cmp r0,#0
    bne snap_bad
    add r0,r4,#0x1000
    add r1,r5,#0x120
    mov r2,#0xD60
save_copy:
    ldr r3,[r1],#4
    str r3,[r0],#4
    subs r2,r2,#4
    bne save_copy
    str r5,[r7,#4]
    str r6,[r7,#8]
    mov r0,#0x31C
    str r0,[r7,#12]
    mov r0,#1
    str r0,[r7]
    pop {r4-r8,pc}

hud_r3_render_restore:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    bl snap_validate
    cmp r0,#1
    bne snap_bad
    add r7,r4,#0x600
    ldr r0,[r7]
    cmp r0,#1
    bne snap_bad
    ldr r0,[r7,#4]
    cmp r0,r5
    bne snap_bad
    ldr r0,[r7,#8]
    cmp r0,r6
    bne snap_bad
    ldr r0,[r7,#12]
    cmp r0,#0x31C
    bne snap_bad
    add r0,r5,#0x120
    add r1,r4,#0x1000
    mov r2,#0xD60
restore_copy:
    ldr r3,[r1],#4
    str r3,[r0],#4
    subs r2,r2,#4
    bne restore_copy
    mov r0,#0
    str r0,[r7]
    mov r0,#1
    pop {r4-r8,pc}
snap_bad:
    mov r0,#0
    pop {r4-r8,pc}
snap_validate:
    cmp r6,#0
    beq validate_bad
    orr r0,r4,r5
    tst r0,#3
    bne validate_bad
    ldr r0,[r4]
    ldr r1,magic
    cmp r0,r1
    bne validate_bad
    ldr r0,[r4,#4]
    cmp r0,r6
    bne validate_bad
    add r0,r4,#0x4000
    ldr r0,[r0,#-4]
    ldr r1,guard
    cmp r0,r1
    bne validate_bad
    ldr r0,[r5,#4]
    cmp r0,#0x31C
    bne validate_bad
    mov r0,#1
    bx lr
validate_bad:
    mov r0,#0
    bx lr
magic: .word 0x31435448
guard: .word 0x33524448
