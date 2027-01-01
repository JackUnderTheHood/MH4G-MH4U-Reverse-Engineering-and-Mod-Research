.syntax unified
.arm
.fpu vfp
.text
.global unified_upper_entry
unified_upper_entry:
    @ The original BL takes seven more arguments on the game stack. Preserve
    @ those arguments and the complete register envelope for the stock call.
    push {r0,r1}
    mrs r1,cpsr
    ldr r0,=NativePosePending
    ldr r0,[r0]
    cmp r0,#0
    bne active
    msr cpsr_fs,r1
    pop {r0,r1}
    b stock
active:
    msr cpsr_fs,r1
    pop {r0,r1}
    push {r0-r12,lr}
    mrs r4,cpsr
    vmrs r5,fpscr
    push {r4,r5}
    vpush {d0-d15}
    add r1,sp,#192
    bl unified_upper_pass
    vpop {d0-d15}
    pop {r4,r5}
    vmsr fpscr,r5
    msr cpsr_fs,r4
    pop {r0-r12,lr}
stock:
    ldr lr,=0xbe11d4
    ldr pc,=0xd61f5c
.ltorg

@ r0..r1 is one aligned, mapped, complete PICA list. Track the high-byte
@ component count for loaders 1..11 and reject indirect command-list kicks.
@ Most common writes are one scalar outside the loader/command range.
.global unified_scan_inputs
.type unified_scan_inputs,%function
unified_scan_inputs:
    push {r4-r10,lr}
    @ Check four independent scalar headers with a single pointer advance.
    @ The fixed offsets are used only after checking all 32 bytes fit.
    ldr lr,=D4ScalarClass
    @ Keep the last admissible 32-byte batch start in a saved register.
    subs r10,r1,#32
    blo .Ltest
.Lbatch:
    cmp r0,r10
    bhi .Ltest
    .macro safe_header offset
    ldr r3,[r0,#(4+\offset)]
    bic r4,r3,#0xf0000
    cmp r4,#0x300
    ldrblo r4,[lr,r4]
    cmp r4,#2
    bhs .Lchecked\offset
    .endm
    safe_header 0
    safe_header 8
    safe_header 16
    safe_header 24
    add r0,r0,#32
    cmp r0,r10
    bhi .Ltest
    safe_header 0
    safe_header 8
    safe_header 16
    safe_header 24
    add r0,r0,#32
    b .Lbatch
.Lchecked24:
    add r0,r0,#8
.Lchecked16:
    add r0,r0,#8
.Lchecked8:
    add r0,r0,#8
.Lchecked0:
    uxth r4,r3
    cmp r3,#0x100000
    bhs .Lgroup
    @ Only a scalar class-2 header or an out-of-bounds register reaches here.
    @ Reject triggers (including zero-mask triggers) and all invalid registers.
    cmp r4,#0x23c
    bhs .Linvalid
    tst r3,#0x80000
    beq .Ld7step
    sub r4,r4,#0x208
    adr r8,.Ld7first
    ldrb r9,[r8,r4]
    mov r8,#1
    mov r9,r8,lsl r9
    ldr r12,[r0]
    tst r12,#0xf0000000
    orreq r2,r2,r9
    bicne r2,r2,r9
.Ld7step:
    add r0,r0,#8
    b .Lbatch

.Lheader:
    ldr r3,[r0,#4]
    uxth r4,r3
    cmp r3,#0x100000
    bhs .Lgroup
    cmp r4,#0x300
    bhs .Linvalid
    sub r7,r4,#0x200
    cmp r7,#0x3d
    bls .LscalarCheck
.LscalarNext:
    add r0,r0,#8
.Ltest:
    cmp r0,r1
    blo .Lheader
    mov r0,r2
    pop {r4-r10,pc}
.LscalarCheck:
    cmp r7,#8
    blo .LscalarNext
    cmp r7,#0x26
    bls .Lgroup
    cmp r7,#0x3c
    blo .LscalarNext
    b .Linvalid                   @ trigger side effects apply even with a zero mask
.Lgroup:
    tst r3,#0x70000000           @ reserved header bits, only bits 20..27 encode length
    bne .Linvalid
    mov r5,r3,lsl #1
    mov r5,r5,lsr #21             @ additional parameters
    add r6,r5,#3
    bic r6,r6,#1                  @ complete packet length in words, padding included
    add r6,r0,r6,lsl #2
    cmp r6,r1
    bhi .Linvalid
    and r7,r5,r3,asr #31         @ zero extent for repeated writes
    add r7,r4,r7
    cmp r7,#0x300
    bhs .Linvalid
    cmp r4,#0x240
    bhs .Lnext
    cmp r7,#0x208
    blo .Lnext
    sub r12,r4,#0x23c
    cmp r12,#1
    bls .Linvalid
    cmp r4,#0x23c
    bhs .Lnext
    cmp r7,#0x23c
    bhs .Linvalid
    tst r3,#0x80000               @ high byte mask
    beq .Lnext
    cmp r4,#0x228
    bhs .Lnext
    subs r8,r4,#0x208
    movlo r8,#0
    adr r12,.Ld7first
    ldrb r9,[r12,r8]
    add r8,r9,r9,lsl #1
    add r8,r8,#0x208
    mov r12,#1
    mov r9,r12,lsl r9
    cmp r9,#0x800
    bhs .Lnext
.Lloader:
    cmp r8,r7
    bhi .Lnext
    sub r12,r8,r4
    cmp r7,r4
    moveq r12,r5                  @ repeated writes: take the last parameter
    cmp r12,#0
    addne r12,r12,#1             @ skip the header after parameter zero
    ldr r12,[r0,r12,lsl #2]
    tst r12,#0xf0000000
    orreq r2,r2,r9
    bicne r2,r2,r9
    add r8,r8,#3
    mov r9,r9,lsl #1
    cmp r9,#0x800
    blo .Lloader
.Lnext:
    mov r0,r6
    b .Lbatch
.Linvalid:
    mvn r0,#0
    pop {r4-r10,pc}
.Ld7first:
    .byte 0,1,1,1,2,2,2,3,3,3,4,4,4,5,5,5,6,6,6,7,7,7,8,8,8,9,9,9,10,10,10,11
.size unified_scan_inputs,.-unified_scan_inputs

.syntax unified
.arm
.text

.ltorg
@ Return the first packet requiring full resolve validation. The header
@ class table is zero only for registers with no tracked side effects.
@ Only read a header if the whole eight-byte slot fits in the input.
.global unified_skip_plain
.type unified_skip_plain,%function
unified_skip_plain:
    push {r4,lr}
    ldr lr,=D4ScalarClass
    subs r12,r1,#32
    blo .LplainNext
.LplainBatch:
    cmp r0,r12
    bhi .LplainNext
    .macro plain_header offset
    ldr r2,[r0,#(4+\offset)]
    bic r3,r2,#0xf0000
    cmp r3,#0x300
    ldrblo r3,[lr,r3]
    cmp r3,#0
    bne .Lspecial\offset
    .endm
    plain_header 0
    plain_header 8
    plain_header 16
    plain_header 24
    add r0,r0,#32
    b .LplainBatch
.Lspecial24:
    add r0,r0,#8
.Lspecial16:
    add r0,r0,#8
.Lspecial8:
    add r0,r0,#8
.Lspecial0:
    cmp r3,#0x300
    blo .LplainEnd
    b .Lwide
.LplainNext:
    sub r12,r1,r0
    cmp r12,#8
    blo .LplainEnd
    ldr r2,[r0,#4]
.Lwide:
    tst r2,#0x70000000
    bne .LplainEnd
    uxth r3,r2
    cmp r3,#0x300
    bhs .LplainEnd
    ldr r4,=D6Span
    ldrb r3,[r4,r3]
    and r12,r2,#0x0ff00000
    mov r12,r12,lsr #20
    and r4,r12,r2,asr #31
    cmp r3,r4
    bls .LplainEnd
    add r12,r12,#3
    bic r12,r12,#1
    add r4,r0,r12,lsl #2
    cmp r4,r1
    bhi .LplainEnd
    mov r0,r4
    subs r12,r1,#32
    blo .LplainNext
    b .LplainBatch
.LplainEnd:
    pop {r4,pc}
.size unified_skip_plain,.-unified_skip_plain
.ltorg
