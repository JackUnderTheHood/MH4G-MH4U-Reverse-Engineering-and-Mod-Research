.syntax unified
.arm
.text
.global hud_r3_workspace_prepare
/* Dormant owner-only ABI(page, qualification64, style24, epoch).
 * Caller pins/exclusively owns the full16KiB page and readable inputs;
 * serializes preparation, capture, startup, draw and close. Not a lease.
 * Inputs must be disjoint from the page. No native calls/arming/clearing.
 * text2000..3000, tx3000..3010, config3010..3038, backing3080..30B4,
 * scratch30C0..30E8, marker30F0, style3100..3118, qual3140..3180,
 * session3200..3258. Scan the entire proposed owner tail before writes.
 */
hud_r3_workspace_prepare:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    mov r6,r2
    mov r7,r3
    cmp r4,#0x08000000
    blo bad
    ldr r0,limit
    cmp r4,r0
    bhi bad
    movs r0,r4,lsl #20
    bne bad
    cmp r7,#0
    beq bad
    ldr r0,[r4]
    ldr r1,magic
    cmp r0,r1
    bne bad
    ldr r0,[r4,#4]
    cmp r0,r7
    bne bad
    add r8,r4,#0x4000
    ldr r0,[r8,#-4]
    ldr r1,guard
    cmp r0,r1
    bne bad
    ldr r0,[r4,#8]
    ldr r1,[r4,#16]
    orrs r0,r0,r1
    bne bad
    cmp r5,#0
    cmpne r6,#0
    beq bad
    orr r0,r5,r6
    tst r0,#3
    bne bad
    adds r0,r5,#64
    bcs bad
    cmp r5,r8
    bhs style_check
    cmp r0,r4
    bhi bad
style_check:
    adds r0,r6,#24
    bcs bad
    cmp r6,r8
    bhs inputs
    cmp r0,r4
    bhi bad
inputs:
    ldr r0,[r5,#16]
    cmp r0,r7
    bne bad
    ldr r0,[r5,#20]
    cmp r0,#1
    blo bad
    cmp r0,#600
    bhi bad
    ldr r0,[r5,#56]
    cmp r0,#1
    bhi bad
    add r0,r4,#0x2000
    add r1,r4,#0x3200
    add r1,r1,#88
scan:
    ldr r2,[r0],#4
    cmp r2,#0
    bne bad
    cmp r0,r1
    blo scan
    add r8,r4,#0x3000
    add r0,r4,#0x2000
    str r0,[r8,#16]
    add r0,r4,#256
    str r0,[r8,#20]
    add r0,r8,#256
    str r0,[r8,#24]
    add r0,r8,#128
    str r0,[r8,#28]
    ldr r0,callbacks
    str r0,[r8,#32]
    ldr r0,[r5,#8]
    str r0,[r8,#36]
    add r0,r8,#192
    str r0,[r8,#40]
    str r4,[r8,#44]
    str r7,[r8,#48]
    ldr r0,[r5,#56]
    str r0,[r8,#52]
    add r0,r8,#256
    mov r1,#6
copy_style:
    ldr r2,[r6],#4
    str r2,[r0],#4
    subs r1,r1,#1
    bne copy_style
    add r0,r8,#320
    mov r1,#16
copy_qualification:
    ldr r2,[r5],#4
    str r2,[r0],#4
    subs r1,r1,#1
    bne copy_qualification
    ldr r0,prepared
    str r0,[r8,#240]
    mov r0,#1
    pop {r4-r8,pc}
bad:
    mov r0,#0
    pop {r4-r8,pc}
limit: .word 0x0fffc000
magic: .word 0x31435448
guard: .word 0x33524448
prepared: .word 0x31574f48
callbacks: .word hud_numeric_native_callbacks

.global hud_r3_workspace_start
/* Dormant ordinary ABI(page,epoch). Already captured/armed by exclusive
 * owner. Does NOT provide synchronization, retain resources or install a hook.
 * Validate fixed internal pointers before the existing one-attempt startup.
 */
hud_r3_workspace_start:
    push {r4-r6,lr}
    mov r4,r0
    cmp r4,#0x08000000
    blo start_bad
    ldr r2,start_limit
    cmp r4,r2
    bhi start_bad
    movs r2,r4,lsl #20
    bne start_bad
    cmp r1,#0
    beq start_bad
    ldr r2,[r4]
    ldr r3,start_magic
    cmp r2,r3
    bne start_bad
    ldr r2,[r4,#4]
    cmp r2,r1
    bne start_bad
    /* A closed/rejected/not-yet-captured page must not allocate merely
     * because renderer snapshot storage and parameter pointers are valid. */
    ldr r2,[r4,#8]
    cmp r2,#9
    bne start_bad
    ldr r2,[r4,#12]
    cmp r2,#0x31
    bne start_bad
    ldr r2,[r4,#16]
    cmp r2,#1
    bne start_bad
    ldr r2,[r4,#256]
    cmp r2,#1
    bne start_bad
    add r5,r4,#0x3000
    ldr r2,[r5,#240]
    ldr r3,start_marker
    cmp r2,r3
    bne start_bad
    ldr r2,[r5,#48]
    cmp r2,r1
    bne start_bad
    add r6,r5,#320
    ldr r2,[r6,#16]
    cmp r2,r1
    bne start_bad
    ldr r2,[r5,#36]
    ldr r3,[r6,#8]
    cmp r2,r3
    bne start_bad
    ldr r2,[r5,#52]
    ldr r3,[r6,#56]
    cmp r2,r3
    bne start_bad
    ldr r2,[r5,#32]
    ldr r3,start_callbacks
    cmp r2,r3
    bne start_bad
    adr r0,pointer_offsets
    mov r1,#6
check_pointer:
    ldmia r0!,{r2,r3}
    ldr r2,[r5,r2]
    add r3,r4,r3
    cmp r2,r3
    bne start_bad
    subs r1,r1,#1
    bne check_pointer
    mov r0,r5
    add r1,r5,#16
    mov r2,r6
    pop {r4-r6,lr}
    b hud_r3_start_publish
start_bad:
    mov r0,#0
    pop {r4-r6,pc}
start_limit: .word 0x0fffc000
start_magic: .word 0x31435448
start_marker: .word 0x31574f48
start_callbacks: .word hud_numeric_native_callbacks
pointer_offsets:
    .word 16,0x2000,20,0x100,24,0x3100,28,0x3080,40,0x30c0,44,0

.global hud_r3_workspace_from_state
/* Ordinary ABI(qualified pinned framework state). Only after dispatcher
 * has returned: resolver rejects attempted!=returned. Not called from the
 * post-publisher's still-active dispatcher scope. No activation or lease.
 * Close must use the owner's retained page, not re-resolve faulted state.
 */
hud_r3_workspace_from_state:
    push {r4,lr}
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq state_bad
    ldr r0,[r0,#4]
    pop {r4,lr}
    b hud_r3_workspace_start
state_bad:
    mov r0,#0
    pop {r4,pc}
