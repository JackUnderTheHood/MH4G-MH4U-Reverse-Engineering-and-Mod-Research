.syntax unified
.arm
.text
.global hud_capture_123_font_callback
.extern hud_cache_lookup_bounded
.extern hud_capture_123
/* OFFLINE callback under qualified manager+2040 AND manager+4 exclusion.
 * r0=context {manager,font_key_lo,font_key_hi,private_output112}.
 * Live readable cache/font/metadata extents, private nonaliasing destination,
 * participating writers and manager lifetime are caller PRECONDITIONS.
 * No loading, allocation, destructor, arbitrary virtual calls or font fallback.
 * Temporary font+48 reference is returned within the same protected interval;
 * original>=1 means this undo cannot be final. Texture lease is in output on
 * successful capture only. Output cannot be reset after success.
 */
hud_capture_123_font_callback:
    push {r4-r8,lr}
    mov r4,r0
    ldr r6,[r4,#12]
    ldr r1,[r6]
    cmp r1,#0
    bne callback_bad
    ldr r0,[r4]
    /* Additional rejection checks, not a manager lifetime reservation. */
    ldr r1,[r0]
    ldr r2,manager_type
    cmp r1,r2
    bne callback_bad
    ldrb r1,[r0,#0x10]
    cmp r1,#1
    bne callback_bad
    add r8,r0,#0xa000
    ldrb r1,[r8,#0x54]
    cmp r1,#0
    bne callback_bad
    ldrb r1,[r8,#0x82]
    cmp r1,#0
    bne callback_bad
    ldr r2,[r4,#4]
    ldr r3,[r4,#8]
    bl hud_cache_lookup_bounded
    cmp r0,#0
    beq callback_bad
    mov r5,r0
    ldr r1,[r5]
    ldr r2,font_type
    cmp r1,r2
    bne callback_bad
    ldr r1,[r5,#0x50]
    and r1,r1,#0x51
    cmp r1,#1
    bne callback_bad
    ldr r7,[r5,#0x48]
    cmp r7,#0
    beq callback_bad
    ldr r2,limit
    cmp r7,r2
    bhs callback_bad
    ldr r0,[r5,#0x64]
    cmp r0,#0
    beq callback_bad
    tst r0,#3
    bne callback_bad
    add r1,r7,#1
    str r1,[r5,#0x48]
    mov r1,r6
    bl hud_capture_123
    /* No resource writer/arbitrary nested callback is admitted between these
     * stores. Restore only OUR temporary retain, not a generic release API. */
    str r7,[r5,#0x48]
    pop {r4-r8,pc}
callback_bad:
    mov r0,#0
    pop {r4-r8,pc}
font_type: .word 0x00e3d6b0
manager_type: .word 0x00e4c638
limit: .word 0x7fffffff
