/* Private 3GX descriptor. No framework/shared-service state is read or fabricated. */
.syntax unified
.arm
.text
.global hud_r3_capture_resolve
hud_r3_capture_resolve:
    ldr r2,descriptor
    cmp r0,r2
    bne bad
    ldr r2,[r0]
    cmp r2,#2
    bne bad
    ldr r1,[r0,#12]
    cmp r1,#1
    bne bad
    ldr r2,[r0,#8]
    cmp r2,#0x4000
    bne bad
    ldr r2,[r0,#16]
    cmp r2,#1
    bne bad
    ldr r2,[r0,#20]
    cmp r2,#0
    bne bad
    ldr r2,[r0,#4]
.ifdef NATIVE123_SHARED
    ldr r3,owned_page
    ldr r3,[r3]
    cmp r3,#0
    beq bad
    cmp r2,r3
    bne bad
.else
    cmp r2,#0x08000000
    blo bad
    ldr r3,limit
    cmp r2,r3
    bhi bad
    movs r3,r2,lsl #20
    bne bad
.endif
    ldr r3,[r2]
    ldr r12,magic
    cmp r3,r12
    bne bad
    ldr r3,[r2,#4]
    cmp r3,r1
    bne bad
    add r2,r2,#0x4000
    ldr r3,[r2,#-4]
    ldr r12,guard
    cmp r3,r12
    bne bad
    bx lr
bad:
    mov r0,#0
    mov r1,#0
    bx lr
descriptor: .word native123_descriptor
limit: .word 0x0fffc000
.ifdef NATIVE123_SHARED
owned_page: .word native123_owned_page
.endif
magic: .word 0x31435448
guard: .word 0x33524448
