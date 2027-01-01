.syntax unified
.arm
.text
.global hud_resident_adapter_gate_492

/* Resident fail-open gate for the native AED60C tail.
 *
 * EV491 proved that global framework status 4 may coexist with an absent
 * adapter and zero RW+BC8/RW+BCC during save loading.  Only transfer after the
 * adapter owner, loader record, and shared Q9/H262 publication agree.
 * Preserve r0-r3 and NZCV.  Every rejection replays the displaced mov r2,r8.
 */
hud_resident_adapter_gate_492:
    push {r0-r3}
    mrs r0,cpsr

    ldr r1,gate_framework
    ldr r2,[r1]
    ldr r3,gate_framework_magic
    cmp r2,r3
    bne gate_skip
    ldr r2,[r1,#0x4c]
    cmp r2,#4
    bne gate_skip
    ldr r2,[r1,#0x148]
    cmp r2,#0x4000
    bne gate_skip
    ldr r2,[r1,#0x14c]
    cmp r2,#0
    beq gate_skip

    ldr r1,[r1,#0x144]
    ldr r2,gate_low
    cmp r1,r2
    blo gate_skip
    ldr r2,gate_rw_high
    cmp r1,r2
    bhi gate_skip
    mov r2,r1,lsl #20
    cmp r2,#0
    bne gate_skip
    ldr r2,[r1,#0xbc8]
    cmp r2,#2
    bne gate_skip
    ldr r1,[r1,#0xbcc]

    ldr r2,gate_low
    cmp r1,r2
    blo gate_skip
    ldr r2,gate_q9_high
    cmp r1,r2
    bhi gate_skip
    mov r2,r1,lsl #20
    cmp r2,#0
    bne gate_skip

    ldr r2,[r1]
    ldr r3,gate_q9_magic
    cmp r2,r3
    bne gate_skip
    ldr r2,[r1,#4]
    cmp r2,#0
    beq gate_skip
    ldr r3,gate_epoch
    ldr r3,[r3]
    cmp r2,r3
    bne gate_skip
    ldr r2,[r1,#8]
    cmp r2,#0x1000
    bne gate_skip
    ldr r2,[r1,#0xffc]
    ldr r3,gate_q9_guard
    cmp r2,r3
    bne gate_skip

    ldr r2,[r1,#0x20]
    cmp r2,#2
    bne gate_skip
    ldr r2,[r1,#0x34]
    cmp r2,#1
    bne gate_skip
    ldr r2,[r1,#0x40]
    ldr r3,gate_adapter_size
    cmp r2,r3
    bne gate_skip
    ldr r2,[r1,#0x44]
    ldr r3,gate_adapter_identity
    cmp r2,r3
    bne gate_skip

    ldr r2,[r1,#0xf20]
    ldr r3,gate_h262_magic
    cmp r2,r3
    bne gate_skip
    ldr r2,[r1,#0xf24]
    cmp r2,#3
    bne gate_skip
    ldr r2,[r1,#0xf28]
    ldr r3,[r1,#4]
    cmp r2,r3
    bne gate_skip
    ldr r2,[r1,#0xf2c]
    cmp r2,#0
    bne gate_skip
    ldr r2,[r1,#0xf40]
    cmp r2,#2
    bne gate_skip
    ldr r2,[r1,#0xf48]
    cmp r2,#0x4000
    blo gate_skip
    ldr r2,[r1,#0xf4c]
    cmp r2,r3
    bne gate_skip
    ldr r2,[r1,#0xf50]
    cmp r2,#1
    bne gate_skip
    ldr r2,[r1,#0xf54]
    cmp r2,#0
    bne gate_skip
    ldr r1,[r1,#0xf44]
    ldr r2,gate_low
    cmp r1,r2
    blo gate_skip
    ldr r2,gate_rw_high
    cmp r1,r2
    bhi gate_skip
    mov r2,r1,lsl #20
    cmp r2,#0
    bne gate_skip

    msr cpsr_f,r0
    pop {r0-r3}
    ldr pc,gate_dynamic_entry

gate_skip:
    msr cpsr_f,r0
    pop {r0-r3}
    mov r2,r8
    ldr pc,gate_native_continue

.align 2
gate_framework:        .word 0x010fd000
gate_framework_magic:  .word 0x3054464d
gate_epoch:            .word 0x010fd14c
gate_low:              .word 0x08000000
gate_rw_high:          .word 0x0fffc000
gate_q9_high:          .word 0x0ffff000
gate_q9_magic:         .word 0x32575241
gate_q9_guard:         .word 0x32445247
gate_adapter_size:     .word 0x00020000
gate_adapter_identity: .word 0x32414452
gate_h262_magic:       .word 0x32363248
gate_dynamic_entry:    .word 0x02044300
gate_native_continue:  .word 0x00aed610

