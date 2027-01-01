.syntax unified
.arm
.text
.global hud_r3_capture_start
/* Ordinary ABI: descriptor32, fresh tx16, config40, qualification64.
 * Owner has prepared context/armed the cold page, pinned all inputs and native
 * resources, excluded teardown/concurrent calls, and admitted this stack.
 * No automatic arm, lifetime acquisition, hook, release or retry.
 * Capture failure MUST NOT invoke close: failed finish may still be active.
 */
hud_r3_capture_start:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    cmp r4,#0
    cmpne r5,#0
    cmpne r6,#0
    cmpne r7,#0
    beq bad
    orr r0,r4,r5
    orr r0,r0,r6
    orr r0,r0,r7
    tst r0,#3
    bne bad
    ldm r5,{r0-r3}
    orr r0,r0,r1
    orr r0,r0,r2
    orrs r0,r0,r3
    bne bad
    ldr r8,[r4,#4]
    ldr r0,[r6,#28]
    cmp r0,r8
    bne bad
    ldr r1,[r4,#12]
    cmp r1,#0
    beq bad
    ldr r0,[r6,#32]
    cmp r0,r1
    bne bad
    ldr r0,[r7,#16]
    cmp r0,r1
    bne bad
    adds r2,r8,#256
    bcs bad
    ldr r0,[r6,#4]
    cmp r0,r2
    bne bad
    add r2,r8,#64
    mov r0,r4
    bl hud_r3_capture_once
    cmp r0,#1
    bne bad
    mov r0,r5
    mov r1,r6
    mov r2,r7
    pop {r4-r8,lr}
    b hud_r3_start_publish
bad:
    mov r0,#0
    pop {r4-r8,pc}
