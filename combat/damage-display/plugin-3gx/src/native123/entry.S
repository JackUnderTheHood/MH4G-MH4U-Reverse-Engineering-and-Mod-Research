/* Installed only during CTRPF PatchProcess, before the title is released.
 * Two displaced MOVs, complete CPU envelope, no TLS/calling-convention shim.
 */
.syntax unified
.arm
.fpu vfp
.text
.global native123_entry
native123_entry:
    push {r0-r12,lr}
    mrs r0,cpsr
    vmrs r1,fpscr
    push {r0,r1}
    vpush {d0-d15}
    tst sp,#7
    bne restore
    add r0,sp,#192
    ldr r1,[sp,#160]
    ldr r2,[sp,#164]
    ldr r3,[sp,#168]
    bl native123_tail
    cmp r0,#1
    bhi fault
restore:
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
    mov r2,r8
.ifdef NATIVE123_SHARED
    ldr pc,continuation
continuation: .word 0x00aed610
.else
    mov r1,r7
    ldr pc,continuation
continuation: .word 0x00aed614
.endif
fault:
    /* A restore conflict cannot safely continue the native renderer. Preserve
     * the owner; sleep this render thread until the user closes the title.
     * The separate plugin worker can still persist the fault diagnostics. */
    mov r0,#0
    mov r1,#0
    ldr r0,delay
    svc 0x0a
    b fault
delay: .word 100000000
