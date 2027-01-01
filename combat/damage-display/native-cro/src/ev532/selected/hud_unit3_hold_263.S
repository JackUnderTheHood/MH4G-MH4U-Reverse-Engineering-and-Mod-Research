.syntax unified
.arm
.text
.global hud_unit3_hold_263
/* OFFLINE ONLY, not installed. context24:
 * {live_manager,key_lo,key_hi,expected_resource,expected_object,zero_output40}.
 * Output: {H3U1,manager,resource,object,table,key_lo,key_hi,parent_refs_before,
 * child_refs_after,zero}. Parent and child references remain held; no cleanup.
 * Caller must protect manager/context/output and exclude resource+D0 and
 * child+7C replacement and counter overflow from lookup THROUGH retain.
 * Cache locks alone do not establish participation by resource writers.
 * All pointer mappings/disjoint extents are caller preconditions.
 * No table payload read, allocation, render, reset/rearm or live admission.
 */
hud_unit3_hold_263:
    push {r4,lr}
    mov r4,r0
    ldr r0,[r4]
    ldr r1,[r0]
    ldr r2,manager_type
    cmp r1,r2
    bne wrapper_bad
    ldrb r1,[r0,#0x10]
    cmp r1,#1
    bne wrapper_bad
    adr r1,unit3_callback
    mov r2,r4
    bl hud_capture_lock_scope
    pop {r4,pc}
wrapper_bad:
    mov r0,#0
    pop {r4,pc}
unit3_callback:
    push {r4-r10,lr}
    mov r4,r0
    ldr r6,[r4,#20]
    mov r0,#0
check_output:
    ldr r1,[r6,r0]
    cmp r1,#0
    bne bad
    add r0,r0,#4
    cmp r0,#40
    blo check_output
    ldr r0,[r4]
.ifdef HUD_SOURCE_268
    ldrb r1,[r0,#0x10]
    cmp r1,#1
    bne bad
    ldr r1,[r4,#16]
    cmp r1,#0
    bne bad
.endif
    add r8,r0,#0xa000
    ldrb r1,[r8,#0x54]
    cmp r1,#0
    bne bad
    ldrb r1,[r8,#0x82]
    cmp r1,#0
    bne bad
    ldr r2,[r4,#4]
    ldr r3,key_lo
    cmp r2,r3
    bne bad
    ldr r3,[r4,#8]
    ldr r1,key_hi
    cmp r3,r1
    bne bad
    bl hud_cache_lookup_bounded
    cmp r0,#0
    beq bad
    mov r5,r0
    ldr r1,[r4,#12]
    cmp r5,r1
    bne bad
    ldr r1,[r5]
    ldr r2,unit3_type
    cmp r1,r2
    bne bad
    ldr r1,[r5,#0x50]
    and r1,r1,#0x51
    cmp r1,#1
    bne bad
    ldr r7,[r5,#0x48]
    cmp r7,#0
    beq bad
    ldr r1,ref_limit
    cmp r7,r1
    bhs bad
    /* Caller must exclude resource replacement THROUGH child retain. */
    ldr r9,[r5,#0xd0]
    cmp r9,#0
    beq bad
 .ifndef HUD_SOURCE_268
    ldr r0,[r4,#16]
    cmp r9,r0
    bne bad
 .endif
    ldr r0,[r9]
    ldr r1,object_type
    cmp r0,r1
    bne bad
    ldr r10,[r9,#0x7c]
    cmp r10,#0
    beq bad
    tst r10,#15
    bne bad
    ldr r0,[r9,#8]
    cmp r0,#0
    beq bad
    ldr r1,ref_limit
    cmp r0,r1
    bhs bad
    add r0,r7,#1
    str r0,[r5,#0x48]
    mov r0,r9
    ldr r12,object_retain
    blx r12
    str r0,[r6,#32]
    ldr r0,[r4]
    str r0,[r6,#4]
    str r5,[r6,#8]
    str r9,[r6,#12]
    str r10,[r6,#16]
    ldr r0,[r4,#4]
    str r0,[r6,#20]
    ldr r0,[r4,#8]
    str r0,[r6,#24]
    str r7,[r6,#28]
    mcr p15,0,r0,c7,c10,5
    ldr r0,held_magic
    str r0,[r6]
    mov r0,#1
    pop {r4-r10,pc}
bad:
    mov r0,#0
    pop {r4-r10,pc}
manager_type: .word 0x00e4c638
unit3_type: .word 0x00e43204
key_lo: .word 0x87df53b1
key_hi: .word 0x3756ee15
ref_limit: .word 0x7fffffff
held_magic: .word 0x31553348
object_type: .word 0x00e5b0e8
object_retain: .word 0x00622c28
