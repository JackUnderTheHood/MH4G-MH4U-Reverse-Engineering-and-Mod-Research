.syntax unified
.arm
.text
.global hud_r3_capture_resolve
/* OFFLINE leaf; r0=qualified readable framework state (normally010FD000).
 * Success r0=adapter+100 HUD descriptor,r1=epoch; failure r0=r1=0.
 * No writes/calls/stack. Bounds/identities are rejection checks, NOT mapping,
 * ownership or exclusion proof. Caller must pin the whole indirection chain.
 * Exact native hook/checksum verification remains outside this resolver.
 */
hud_r3_capture_resolve:
    ldr r2,[r0]
    ldr r3,framework_magic
    cmp r2,r3
    bne resolve_bad
    ldr r2,[r0,#0x4c]
    cmp r2,#4
    bne resolve_bad
    ldr r2,[r0,#0x148]
    cmp r2,#0x4000
    bne resolve_bad
    ldr r1,[r0,#0x14c]
    cmp r1,#0
    beq resolve_bad
    ldr r2,[r0,#0x13c]
    ldr r3,[r0,#0x140]
    cmp r2,r3
    bne resolve_bad
    ldr r0,[r0,#0x144]
    cmp r0,#0x08000000
    blo resolve_bad
    ldr r3,page_limit
    cmp r0,r3
    bhi resolve_bad
    movs r2,r0,lsl #20
    bne resolve_bad
    ldr r2,[r0,#0xbc8]
    cmp r2,#2
    bne resolve_bad
    ldr r0,[r0,#0xbcc]
    cmp r0,#0x08000000
    blo resolve_bad
    ldr r3,adapter_limit
    cmp r0,r3
    bhi resolve_bad
    movs r2,r0,lsl #20
    bne resolve_bad
    ldr r2,[r0]
    ldr r3,adapter_magic
    cmp r2,r3
    bne resolve_bad
    ldr r2,[r0,#0xffc]
    ldr r3,adapter_guard
    cmp r2,r3
    bne resolve_bad
    ldr r2,[r0,#4]
    cmp r2,r1
    bne resolve_bad
    ldr r2,[r0,#0x60]
    cmp r2,#3
    bne resolve_bad
    ldr r2,[r0,#0x68]
    ldr r3,published_mask
    cmp r2,r3
    bne resolve_bad
 .ifdef HUD_SHARED_265
    add r0,r0,#0xf00
    add r0,r0,#0x40
 .else
    add r0,r0,#0x100
 .endif
    ldr r2,[r0]
    cmp r2,#2
    bne resolve_bad
    ldr r2,[r0,#12]
    cmp r2,r1
    bne resolve_bad
    ldr r2,[r0,#8]
    cmp r2,#0x4000
    blo resolve_bad
    ldr r2,[r0,#16]
    cmp r2,#1
    bne resolve_bad
    ldr r2,[r0,#20]
    cmp r2,#0
    bne resolve_bad
    ldr r2,[r0,#4]
    cmp r2,#0x08000000
    blo resolve_bad
    ldr r3,page_limit
    cmp r2,r3
    bhi resolve_bad
    movs r3,r2,lsl #20
    bne resolve_bad
    ldr r3,[r2]
    ldr r12,control_magic
    cmp r3,r12
    bne resolve_bad
    ldr r3,[r2,#4]
    cmp r3,r1
    bne resolve_bad
    add r2,r2,#0x4000
    ldr r3,[r2,#-4]
    ldr r12,control_guard
    cmp r3,r12
    bne resolve_bad
    bx lr
resolve_bad:
    mov r0,#0
    mov r1,#0
    bx lr
framework_magic: .word 0x3054464d
adapter_magic: .word 0x32575241
adapter_guard: .word 0x32445247
control_magic: .word 0x31435448
control_guard: .word 0x33524448
page_limit: .word 0x0fffc000
adapter_limit: .word 0x0ffff000
published_mask: .word 0x0000ffff
