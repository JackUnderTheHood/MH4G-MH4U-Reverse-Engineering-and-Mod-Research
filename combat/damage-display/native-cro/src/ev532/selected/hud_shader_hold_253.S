.syntax unified
.arm
.text
.global hud_shader_hold_253
/* OFFLINE ordinary ABI, no installed caller. r0 points to immutable context20:
 * {live_manager,key_lo,key_hi,expected_current_shader,owned_zero_output24}.
 * Caller guarantees mappings, disjoint output/context/manager/resource/stack,
 * manager lifetime, stable lock mode and participation of ALL resource writers.
 * Native scope locks +2040 then +4. These locks are not a manager lease.
 * Output {SHD1,manager,resource,key_lo,key_hi,refs_before}; exactly one held
 * native resource+48 reference. No metadata copy, loading or generic release.
 * Output/reference remain held after return; never reset/rearm or free them
 * from a timer. Later consumption/retirement is NOT established here.
 */
hud_shader_hold_253:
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
    adr r1,shader_callback
    mov r2,r4
    bl hud_capture_lock_scope
    pop {r4,pc}
wrapper_bad:
    mov r0,#0
    pop {r4,pc}
shader_callback:
    push {r4-r8,lr}
    mov r4,r0
    ldr r6,[r4,#16]
    mov r0,#0
check_output:
    ldr r1,[r6,r0]
    cmp r1,#0
    bne bad
    add r0,r0,#4
    cmp r0,#24
    blo check_output
    ldr r0,[r4]
.ifdef HUD_SOURCE_268
    ldrb r1,[r0,#0x10]
    cmp r1,#1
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
    ldr r2,shader_type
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
    /* Same shared resource reference increment as BFB86C..BFB874, while
     * cache exclusion is held. No arbitrary native middle-entry call. */
    add r0,r7,#1
    str r0,[r5,#0x48]
    ldr r0,[r4]
    str r0,[r6,#4]
    str r5,[r6,#8]
    ldr r0,[r4,#4]
    str r0,[r6,#12]
    ldr r0,[r4,#8]
    str r0,[r6,#16]
    str r7,[r6,#20]
    mcr p15,0,r0,c7,c10,5
    ldr r0,held_magic
    str r0,[r6]
    mov r0,#1
    pop {r4-r8,pc}
bad:
    mov r0,#0
    pop {r4-r8,pc}
manager_type: .word 0x00e4c638
shader_type: .word 0x00e4c36c
key_lo: .word 0xdb7ab37d
key_hi: .word 0x682b1925
ref_limit: .word 0x7fffffff
held_magic: .word 0x31444853
