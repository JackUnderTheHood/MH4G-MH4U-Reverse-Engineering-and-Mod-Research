/* Detached, checked four-wrapper constructor for four digit capacity.
 * r0=private zero52-byte context, r1=validated callback table:
 * +0 managed shell(size,align), +4 managed ctor(shell,size,0,0),
 * +8 simple shell(size,align), +12 simple base ctor(shell),
 * +16 simple payload(size,align), +20 native reference release(wrapper).
 * Requires validated native callback/allocator lifetime and exclusive context.
 * No raw-free callback. Failure releases completed references, not payloads.
 * Native exceptions/nonreturn are not recoverable here. Returns1/0.
 */
.syntax unified
.cpu mpcore
.arm
.text
.global hud_numeric_wrappers
hud_numeric_wrappers:
    push {r4-r11,lr}
    sub sp,sp,#20
    mov r4,r0
    mov r5,r1
    mov r6,#0
    mov r7,#0
    mov r8,#0
    mov r9,#0
    stmia sp,{r6-r9}
    cmp r4,#0
    beq failed
    tst r4,#3
    bne failed
    cmp r5,#0
    beq failed
    tst r5,#3
    bne failed
check_context:
    ldr r0,[r4,r6,lsl #2]
    cmp r0,#0
    bne failed
    add r6,r6,#1
    cmp r6,#13
    blo check_context
    mov r6,#0
managed:
    mov r0,#44
    mov r1,#16
    ldr r12,[r5]
    blx r12
    cmp r0,#0
    beq failed
    mov r1,#320
    mov r2,#0
    mov r3,#0
    ldr r12,[r5,#4]
    blx r12
    str r0,[sp,r7,lsl #2]
    add r7,r7,#1
    ldr r1,[r0,#24]
    cmp r1,#0
    beq failed
    ldr r1,[r0,#20]
    cmp r1,#320
    bne failed
    ldrb r1,[r0,#17]
    cmp r1,#0
    bne failed
    add r6,r6,#1
    cmp r6,#2
    blo managed
simple:
    mov r0,#24
    mov r1,#16
    ldr r12,[r5,#8]
    blx r12
    cmp r0,#0
    beq failed
    ldr r12,[r5,#12]
    blx r12
    mov r8,r0
    ldr r1,=0x00e5d4ac
    str r1,[r8]
    mov r1,#0
    str r1,[r8,#16]
    str r1,[r8,#20]
    str r8,[sp,r7,lsl #2]
    add r7,r7,#1
    mov r0,#64
    mov r1,#16
    ldr r12,[r5,#16]
    blx r12
    str r0,[r8,#16]
    mov r1,#64
    str r1,[r8,#20]
    cmp r0,#0
    beq failed
    cmp r7,#4
    blo simple
    ldmia sp,{r0-r3}
    stmia r4,{r0-r3}
    mov r0,#4
    str r0,[r4,#36]
    mov r0,#1
    str r0,[r4,#40]
    mov r0,#80
    str r0,[r4,#48]
    mov r0,#1
    b returned
failed:
    cmp r7,#0
    beq failure_return
    sub r7,r7,#1
    ldr r0,[sp,r7,lsl #2]
    ldr r12,[r5,#20]
    blx r12
    b failed
failure_return:
    mov r0,#0
returned:
    add sp,sp,#20
    pop {r4-r11,pc}
.ltorg
