.syntax unified
.arm
.fpu vfp
.text
.global hud_r3_capture_frame_entry
.extern hud_exact_frame_check
.extern hud_r3_capture_resolve
.extern hud_r3_capture_once
/* OFFLINE ADE358 replacement model, never automatically installed.
 * Requires exact-site provenance, FPU, 8-aligned writable stack/headroom,
 * pinned RX/state/page/main/resource manager and admitted close serialization.
 * Context page+40 must be initialized by its owner before arming page+10=1.
 * Do not infer lifetime from these identity checks. No context seed here.
 * Restores incoming CPU, replays LDR r0,[r4,#298], continues ADE35C.
 */
hud_r3_capture_frame_entry:
    push {r0-r12,lr}
    mrs r0,cpsr
    vmrs r1,fpscr
    push {r0,r1}
    vpush {d0-d15}
    tst sp,#7
    bne frame_restore
    add r0,sp,#192
    ldr r1,[sp,#152]
    ldr r2,[sp,#156]
    bl hud_exact_frame_check
    cmp r0,#1
    bne frame_restore
    ldr r0,framework_state
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq frame_restore
    mov r4,r0
    mov r5,r1
    ldr r6,[r4,#4]
    ldr r0,[r6,#16]
    cmp r0,#1
    bne frame_restore
    add r6,r6,#64
    ldr r7,[sp,#152]
    ldr r7,[r7,#0x288]
    cmp r7,#0
    beq frame_restore
    ldr r0,resource_global
    ldr r0,[r0]
    cmp r7,r0
    bne frame_restore
    ldr r0,[r6]
    cmp r7,r0
    bne frame_restore
    mov r0,r4
    mov r1,r5
    mov r2,r6
    bl hud_r3_capture_once
frame_restore:
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
    ldr r0,[r4,#0x298]
    ldr pc,continuation
framework_state: .word 0x010fd000
resource_global: .word 0x01037c58
continuation: .word 0x00ade35c
