/* OFFLINE ordinary ABI(record224, renderer, callback, argument).
 * Caller owns/maps/serializes record and renderer through callback and every
 * deferred record use. record+0 state:0 idle,1 busy,2 quarantine; +10/+78 B
 * shaped immutable value records, NOT native reference-counted objects.
 * No shared-page assignment or initialization supplied by this component.
 * Return0 reject/failure,1 success,2 conflict. Callback2 preserves all state.
 * Renderer dirty bit is asserted on entry/restoration, not restored to clean.
 */
.syntax unified
.arm
.text
.global hud_private_b_scope_351
hud_private_b_scope_351:
 push {r4-r10,lr}
 mov r4,r0
 mov r5,r1
 mov r6,r2
 mov r7,r3
 ldr r0,[r4]
 cmp r0,#0
 bne reject
 cmp r6,#0
 beq reject
 /* Fail closed on different immutable selected values. B0=156, B1=155. */
 add r0,r4,#0x68
 ldm r0,{r0-r3}
 ldr r12,value156
 cmp r0,#0
 cmpeq r1,r12
 cmpeq r2,#0
 cmpeq r3,#1
 bne reject
 add r0,r4,#0xd0
 ldm r0,{r0-r3}
 cmp r0,#0
 cmpeq r1,#0
 cmpeq r2,#0
 cmpeq r3,#1
 bne reject
 mov r0,#1
 str r0,[r4]
 ldr r8,[r5,#0x840]
 ldr r9,[r5,#0x844]
 add r0,r4,#0x10
 str r0,[r5,#0x840]
 add r0,r4,#0x78
 str r0,[r5,#0x844]
 bl dirty
 mov r0,r7
 blx r6
 mov r10,r0
 cmp r0,#2
 beq conflict
 ldr r0,[r5,#0x840]
 add r1,r4,#0x10
 cmp r0,r1
 bne conflict
 ldr r0,[r5,#0x844]
 add r1,r4,#0x78
 cmp r0,r1
 bne conflict
 /* Check both before restoring either. */
 str r8,[r5,#0x840]
 str r9,[r5,#0x844]
 bl dirty
 mov r0,#0
 str r0,[r4]
 cmp r10,#1
 moveq r0,#1
 pop {r4-r10,pc}
dirty:
 ldr r0,[r5,#0x188]
 orr r0,r0,#1
 str r0,[r5,#0x188]
 bx lr
conflict:
 mov r0,#2
 str r0,[r4]
 pop {r4-r10,pc}
reject:
 mov r0,#0
 pop {r4-r10,pc}
value156: .word 0x01000006
