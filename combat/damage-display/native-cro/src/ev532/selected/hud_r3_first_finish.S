.syntax unified
.arm
.text
.global hud_r3_first_finish
/* Dormant ordinary ABI r0=pinned page,r1=epoch,r2=qualified renderer.
 * Caller serializes entire interval and owns qualified scene/backing. Only
 * after exactly one returned initial batch; direct mapping modes only.
 * +70 attempted,+74 returned,+78 raw service result; +6C selector+1 commit.
 * Zero service status is a conservative trial policy, NOT cache/GPU proof.
 * Failure is terminal, never free/reset/retry. Nonreturn leaves attempt set.
 */
hud_r3_first_finish:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    cmp r5,#0
    beq finish_bad
    ldr r0,[r4,#4]
    cmp r0,r5
    bne finish_bad
    ldr r0,[r4]
    ldr r1,magic
    cmp r0,r1
    bne finish_bad
    add r0,r4,#0x4000
    ldr r0,[r0,#-4]
    ldr r1,guard
    cmp r0,r1
    bne finish_bad
    ldr r0,[r4,#8]
    cmp r0,#9
    bne finish_bad
    ldr r0,[r4,#112]
    cmp r0,#0
    bne finish_bad
    ldr r0,[r4,#12]
    cmp r0,#0x31
    bne finish_close
    ldr r0,[r4,#16]
    cmp r0,#1
    bne finish_close
    ldr r0,[r4,#256]
    cmp r0,#1
    bne finish_close
    ldr r0,[r4,#80]
    cmp r0,#1
    bne finish_close
    ldr r0,[r4,#108]
    ldr r1,[r4,#116]
    orrs r0,r0,r1
    bne finish_close
    ldr r0,[r4,#104]
    cmp r0,#1
    bne finish_close
    ldr r0,[r4,#96]
    ldr r1,[r4,#100]
    cmp r0,#1
    cmpeq r1,#1
    bne finish_close
    ldr r7,[r4,#132]
    ldr r0,[r7,#28]
    ldr r1,[r7,#32]
    cmp r0,#3
    cmpeq r1,#0
    bne finish_close
    ldr r8,[r7,#36]
    cmp r8,#1
    bhi finish_close
    ldr r0,[r7]
    ldr r1,[r0,r8,lsl #2]
    ldrb r2,[r1,#17]
    cmp r2,#1
    beq finish_close
    cmp r2,#2
    beq finish_close
    ldr r2,[r0,#24]
    ldr r3,[r1,#36]
    cmp r2,#0
    beq finish_close
    cmp r2,r3
    bne finish_close
    mov r1,#1
    str r1,[r4,#112]
    mov r1,r6
    mov r2,r7
    ldr r12,native_finish
    blx r12
    str r0,[r4,#120]
    mov r1,#1
    str r1,[r4,#116]
    cmp r0,#0
    bne finish_close
    /* Recheck close state before publishing. Serialization remains required;
     * this check is not a substitute for exclusion of concurrent close. */
    ldr r0,[r4,#8]
    cmp r0,#9
    bne finish_bad
    ldr r0,[r4,#16]
    cmp r0,#1
    bne finish_close
    add r0,r8,#1
    str r0,[r4,#108]
    mov r0,#1
    pop {r4-r8,pc}
finish_close:
    mov r0,r4
    mov r1,r5
    bl hud_r3_display_close
finish_bad:
    mov r0,#0
    pop {r4-r8,pc}
magic: .word 0x31435448
guard: .word 0x33524448
native_finish: .word 0x00ac9904
