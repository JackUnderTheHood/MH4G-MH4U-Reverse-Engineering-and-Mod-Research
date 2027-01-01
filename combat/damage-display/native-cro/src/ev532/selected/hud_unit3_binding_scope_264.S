.syntax unified
.arm
.text
.global hud_unit3_binding_scope_264
/* OFFLINE component. Ordinary ABI(held40, renderer, callback, argument).
 * Callback receives argument in r0 and returns exactly1 on successful copy.
 * Temporarily supply retained441 to native block production; compare before
 * restore. Return0 rejection/callback failure,1 success,2 restoration conflict.
 * Caller owns/excludes renderer mutation and callback execution, protects all
 * mappings and the genuine EV263 acquisition through LAST deferred use.
 * Marker/type/ref checks are corruption gates, never ownership admission.
 * No resource+D0 reread, allocation, release, rearm, installation or GPU fence.
 */
hud_unit3_binding_scope_264:
    push {r4-r10,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    ldr r0,[r4]
    ldr r1,magic
    cmp r0,r1
    bne reject
    ldr r0,[r4,#36]
    cmp r0,#0
    bne reject
    ldr r8,[r4,#12]
    cmp r8,#0
    beq reject
    ldr r0,[r8]
    ldr r1,object_type
    cmp r0,r1
    bne reject
    ldr r0,[r8,#8]
    cmp r0,#0
    beq reject
    ldr r0,[r8,#0x7c]
    ldr r1,[r4,#16]
    cmp r0,#0
    beq reject
    cmp r0,r1
    bne reject
    ldr r0,[r5,#4]
    ldr r1,min_count
    cmp r0,r1
    blo reject
    cmp r0,#1024
    bhi reject
    cmp r6,#0
    beq reject
    ldr r9,[r5,#0x8f4]
    str r8,[r5,#0x8f4]
    mov r0,r7
    blx r6
    mov r10,r0
    ldr r0,[r5,#0x8f4]
    cmp r0,r8
    bne conflict
    str r9,[r5,#0x8f4]
    cmp r10,#1
    moveq r0,#1
    movne r0,#0
    pop {r4-r10,pc}
reject:
    mov r0,#0
    pop {r4-r10,pc}
conflict:
    mov r0,#2
    pop {r4-r10,pc}
magic: .word 0x31553348
object_type: .word 0x00e5b0e8
min_count: .word 442
