.syntax unified
.arm
.text
.global hud_r3_backing_start
/* Dormant ordinary ABI: fresh context52, admitted callback table, renderer,
 * fresh scratch40; stack0 selector(0/1). Caller owns disjoint mapped storage,
 * allocator lifetime and serialization; permits one attempt before native
 * calls. No live caller or retry authority is supplied here.
 * Failure0 from wrappers leaves context/scratch unpublished. Success1 means
 * wrappers and native preparation returned, NOT renderer restore or pixels.
 * Caller must surround with renderer save/restore and retain four references.
 * Reject signed-negative retirement thresholds before acquisition: fresh
 * stampFFFFFFFF cleanup must use the audited direct-delete branch. Caller
 * still excludes threshold wrap/change into negative during construction.
 */
hud_r3_backing_start:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    ldr r8,[sp,#24]
    cmp r8,#1
    bhi start_bad
    cmp r4,#0
    cmpne r5,#0
    cmpne r6,#0
    cmpne r7,#0
    beq start_bad
    orr r0,r4,r5
    orr r0,r0,r6
    orr r0,r0,r7
    tst r0,#3
    bne start_bad
    mov r0,#0
start_check_scratch:
    ldr r1,[r7,r0]
    cmp r1,#0
    bne start_bad
    add r0,r0,#4
    cmp r0,#40
    blo start_check_scratch
    ldr r0,start_threshold
    ldr r0,[r0]
    cmp r0,#0
    blt start_bad
    mov r0,r4
    mov r1,r5
    bl hud_numeric_wrappers
    cmp r0,#1
    bne start_bad
    str r8,[r7,#36]
    mov r0,r4
    mov r1,r6
    mov r2,r7
    ldr r12,start_prepare
    blx r12
    mov r0,#1
    pop {r4-r8,pc}
start_bad:
    mov r0,#0
    pop {r4-r8,pc}
start_prepare: .word 0x00ac9948
start_threshold: .word 0x01037bfc
