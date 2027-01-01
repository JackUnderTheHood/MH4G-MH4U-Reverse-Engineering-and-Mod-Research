.syntax unified
.arm
.text
.global hud_capture_123
/* OFFLINE component, NOT an admitted hook or arbitrary pointer validator.
 * r0=live/excluded lfd metadata, r1=private nonaliased writable112-byte scratch.
 * All pointed extents readable for the WHOLE invocation; font ownership and
 * population exclusion are caller preconditions. Sorted glyph table required.
 * out: +0 commit(0 initially), +4 owned texture after success, +8 height,
 * +12 scale, +16 three20-byte records, +76 nine-word page snapshot.
 * Page resource/helper pointers are stripped; only +8 texture is retained.
 * Failed scratch is unpublished/unspecified, commit remains0, no retained ref.
 * Successful scratch is one-shot: DO NOT reset/retry/release at arbitrary time.
 * One native call:622C28 texture retain, only AFTER all rejection checks.
 * 24 bytes own stack; native leaf depth must be included by caller.
 * Positive nonoverflowing texture ref across atomic increment is precondition.
 */
hud_capture_123:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    ldr r2,[r5]
    cmp r2,#0
    bne failed
    ldr r2,[r4]
    ldr r3,magic
    cmp r2,r3
    bne failed
    ldr r2,[r4,#4]
    cmp r2,#3
    bne failed
    ldr r7,[r4,#8]
    cmp r7,#0
    beq failed
    cmp r7,#0x10000
    bhi failed
    ldr r2,[r4,#12]
    cmp r2,#0
    beq failed
    cmp r2,#256
    bhi failed
    ldr r6,[r4,#28]
    cmp r6,#0
    beq failed
    tst r6,#3
    bne failed
    mov r8,#0x31
search_start:
    mov r0,#0
    sub r1,r7,#1
search:
    cmp r0,r1
    bgt failed
    sub r2,r1,r0
    add r2,r0,r2,lsr #1
    add r3,r2,r2,lsl #2
    add r3,r6,r3,lsl #2
    ldr r12,[r3]
    cmp r12,r8
    beq found
    addlo r0,r2,#1
    subhi r1,r2,#1
    b search
found:
    ldr r12,[r3,#4]
    tst r12,#255
    bne failed
    sub r0,r8,#0x31
    add r0,r0,r0,lsl #2
    add r0,r5,r0,lsl #2
    add r0,r0,#16
    mov r1,#5
copy_record:
    ldr r2,[r3],#4
    str r2,[r0],#4
    subs r1,r1,#1
    bne copy_record
    add r8,r8,#1
    cmp r8,#0x34
    bne search_start
    ldr r6,[r4,#32]
    cmp r6,#0
    beq failed
    tst r6,#3
    bne failed
    ldr r8,[r6,#8]
    cmp r8,#0
    beq failed
    tst r8,#3
    bne failed
    ldr r0,[r8]
    ldr r1,texture_type
    cmp r0,r1
    bne failed
    ldr r0,[r8,#8]
    cmp r0,#0
    beq failed
    ldr r1,ref_limit
    cmp r0,r1
    bhs failed
    ldr r0,[r4,#20]
    str r0,[r5,#8]
    ldr r0,[r4,#24]
    str r0,[r5,#12]
    add r0,r5,#76
    mov r1,#9
copy_page:
    ldr r2,[r6],#4
    str r2,[r0],#4
    subs r1,r1,#1
    bne copy_page
    mov r0,#0
    str r0,[r5,#76]
    str r0,[r5,#80]
    mov r0,r8
    ldr r12,retain
    blx r12
    str r8,[r5,#4]
    mov r0,#1
    str r0,[r5]
    pop {r4-r8,pc}
failed:
    mov r0,#0
    pop {r4-r8,pc}
magic: .word 0x0064666c
texture_type: .word 0x00e5b0e8
ref_limit: .word 0x7fffffff
retain: .word 0x00622c28
