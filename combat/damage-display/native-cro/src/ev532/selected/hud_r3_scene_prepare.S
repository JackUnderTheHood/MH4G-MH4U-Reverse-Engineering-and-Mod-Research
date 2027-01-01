.syntax unified
.arm
.text
.global hud_r3_scene_prepare
/* OFFLINE private binding-only scene, NOT a native registered owner/resource.
 * r0=pinned page,r1=qualified glyphs384,r2=qualified prepared scratch40,r3=epoch.
 * Caller owns/excludes the full page and sources, proves nonaliasing/readability.
 * Prepared scratch must refer to retained native backing, already selected via
 * AC9948. This routine does not allocate/construct that backing or refresh it.
 * Fresh destination only. All reject checks before any non-stack write.
 * Layout(hex): commit68,snapshot80..9c,owner200..250,scratch280..2a8,
 * table300, binding-only record310..3e4, glyphs400..580,nodes580..5ec.
 * No native destructor/free may be used on these interior pointers.
 */
hud_r3_scene_prepare:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    cmp r3,#0
    beq scene_bad
    ldr r0,[r4,#4]
    cmp r0,r3
    bne scene_bad
    ldr r0,[r4]
    ldr r1,magic
    cmp r0,r1
    bne scene_bad
    add r0,r4,#0x4000
    ldr r0,[r0,#-4]
    ldr r1,guard
    cmp r0,r1
    bne scene_bad
    ldr r0,[r4,#8]
    cmp r0,#9
    bne scene_bad
    ldr r0,[r4,#12]
    cmp r0,#0x31
    bne scene_bad
    ldr r0,[r4,#256]
    cmp r0,#1
    bne scene_bad
    ldr r7,[r4,#260]
    cmp r7,#0
    beq scene_bad
    tst r7,#3
    bne scene_bad
    ldr r0,[r4,#104]
    cmp r0,#0
    bne scene_bad
    ldr r0,[r4,#80]
    cmp r0,#0
    bne scene_bad
    ldr r0,[r6,#28]
    ldr r1,[r6,#32]
    orrs r0,r0,r1
    bne scene_bad
    mov r0,#0
scene_check_glyph:
    add r1,r5,r0
    ldr r2,[r1,#4]
    cmp r2,#0x80000000
    bne scene_bad
    ldr r2,[r1,#8]
    cmp r2,#0x80000000
    bne scene_bad
    add r0,r0,#128
    cmp r0,#384
    blo scene_check_glyph
    add r0,r4,#128
    mov r1,#7
scene_check_snapshot:
    ldr r2,[r0],#4
    cmp r2,#0
    bne scene_bad
    subs r1,r1,#1
    bne scene_check_snapshot
    add r0,r4,#512
    mov r1,#256
scene_check_region:
    ldr r2,[r0],#4
    cmp r2,#0
    bne scene_bad
    subs r1,r1,#1
    bne scene_check_region
.ifdef HUD_FIXED_GROUPS_251
    mov r0,r4
    bl hud_fixed_groups_init_251
    cmp r0,#1
    bne scene_bad
.endif
    add r0,r4,#1024
    mov r1,#96
scene_copy_glyph:
    ldr r2,[r5],#4
    str r2,[r0],#4
    subs r1,r1,#1
    bne scene_copy_glyph
    add r8,r4,#640
    mov r0,r8
    mov r1,#10
scene_copy_scratch:
    ldr r2,[r6],#4
    str r2,[r0],#4
    subs r1,r1,#1
    bne scene_copy_scratch
    add r0,r4,#768
    str r0,[r8,#4]
    mov r1,#1
    str r1,[r8,#8]
    add r1,r4,#784
    str r1,[r0]
    str r7,[r1,#208]
    add r5,r4,#1024
    add r6,r4,#1408
    mov r0,#3
    mov r1,#0
scene_nodes:
    str r1,[r5,#4]
    str r1,[r5,#8]
    /* Fresh private three-vertex backing: assign contiguous payload indices.
     * Native ACFEF8 uses +58 high bits. Do not rely on fixture-preindexed
     * glyphs or copy indices belonging to another backing/context.
     */
    ldrb r3,[r5,#0x58]
    rsb r2,r0,#3
    orr r3,r3,r2,lsl #8
    str r3,[r5,#0x58]
    str r5,[r6,#8]
    mov r2,#256
    str r2,[r6,#16]
    subs r0,r0,#1
    addne r2,r6,#36
    movne r3,r2
    moveq r3,#0
    str r3,[r6,#20]
    add r6,r6,#36
    add r5,r5,#128
    cmp r0,#0
    bne scene_nodes
    add r0,r4,#512
    add r3,r4,#1408
    str r3,[r0,#8]
    add r5,r4,#128
    str r0,[r5]
    str r8,[r5,#4]
    add r0,r4,#768
    str r0,[r5,#8]
    add r0,r4,#784
    str r0,[r5,#12]
    str r7,[r5,#16]
    add r0,r4,#1024
    str r0,[r5,#20]
    str r3,[r5,#24]
    mov r0,#1
    str r0,[r4,#104]
    pop {r4-r8,pc}
scene_bad:
    mov r0,#0
    pop {r4-r8,pc}
magic: .word 0x31435448
guard: .word 0x33524448
