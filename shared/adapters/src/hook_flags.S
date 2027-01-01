.syntax unified
.arm
.text
.align 2
.global SharedAdapterSetHookContext
.type SharedAdapterSetHookContext, %function
SharedAdapterSetHookContext:
    push {r4-r7, ip, lr}
    mrs r4, cpsr
    mov r5, r0
    mrc p15, 0, r6, c13, c0, 3
    ldr r0, [r6, #0x3c]
    mov r7, sp
    bic sp, sp, #7
    bl __hook__CheckTlsValue
    mov sp, r7
    str r5, [r6, #0x3c]
    msr cpsr_fs, r4
    pop {r4-r7, ip, pc}
.size SharedAdapterSetHookContext, .-SharedAdapterSetHookContext
