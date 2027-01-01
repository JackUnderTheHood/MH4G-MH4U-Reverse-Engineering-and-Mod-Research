/* Imported EV532 implementation. Independent 3GX binding; see provenance.json. */
/* Restricted native allocation bindings, NOT lifecycle admission.
 * Caller establishes descriptor/table/allocator readability and lifetime.
 * Supports only E42198 receiver with the audited20/24/38 methods.
 * All other readable identities return null before allocation.
 * Callback ABI is (size, alignment). Native metadata preserved for shells.
 */
.syntax unified
.cpu mpcore
.arm
.text
.global hud_numeric_native_callbacks
.global hud_alloc_managed_shell
.global hud_alloc_simple_shell
.global hud_alloc_simple_payload
hud_alloc_managed_shell:
    ldr r2,=0x010eb72c
    mov r3,#0x24
    b allocate_checked
hud_alloc_simple_shell:
    ldr r2,=0x010c7cb0
    mov r3,#0x24
    b allocate_checked
hud_alloc_simple_payload:
    ldr r2,=0x010c7cb0
    mov r3,#0x20
allocate_checked:
    push {r4-r7,r12,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    cmp r4,#0
    beq denied
    cmp r5,#16
    bne denied
    mov r0,r6
    ldr r12,=0x001076cc
    blx r12
    cmp r0,#0
    beq denied
    tst r0,#3
    bne denied
    ldr r1,[r0]
    ldr r2,=0x00e42198
    cmp r1,r2
    bne denied
    ldr r2,[r1,#0x38]
    ldr r3,=0x0039e1e4
    cmp r2,r3
    bne denied
    ldr r12,[r1,r7]
    cmp r7,#0x24
    ldreq r2,=0x0039e748
    ldrne r2,=0x0039e728
    cmp r12,r2
    bne denied
    ldr r3,[r6,#0x1c]
    mov r1,r4
    mov r2,r5
    blx r12
    pop {r4-r7,r12,pc}
denied:
    mov r0,#0
    pop {r4-r7,r12,pc}
.ltorg
.align 2
hud_numeric_native_callbacks:
    .word hud_alloc_managed_shell
    .word 0x00617650
    .word hud_alloc_simple_shell
    .word 0x00622d90
    .word hud_alloc_simple_payload
    .word 0x00622d14
