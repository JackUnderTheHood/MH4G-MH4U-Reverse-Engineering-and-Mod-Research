/* OFFLINE callback(context28) for hud_owner_prepare_call.
 * context={pinned state,main,key8,page,qualification64,style24,epoch}.
 * Caller retains entire chain and excludes teardown; mapped input precondition.
 * No arm/capture/native allocation. Partial failure is terminal via outer gate.
 * Never clear/rollback a partly prepared page. Context/key disjoint from page.
 */
.syntax unified
.arm
.text
.global hud_owner_prepare_workspace
hud_owner_prepare_workspace:
    push {r4-r8,lr}
    mov r4,r0
    cmp r4,#0
    beq bad
    tst r4,#3
    bne bad
    ldr r0,[r4]
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq bad
    ldr r5,[r0,#4]
    ldr r6,[r4,#12]
    cmp r5,r6
    bne bad
    ldr r6,[r4,#24]
    cmp r6,r1
    bne bad
    add r7,r5,#0x4000
    adds r0,r4,#28
    bcs bad
    cmp r4,r7
    bhs key
    cmp r0,r5
    bhi bad
key:
    ldr r8,[r4,#8]
    cmp r8,#0
    beq bad
    tst r8,#3
    bne bad
    adds r0,r8,#8
    bcs bad
    cmp r8,r7
    bhs prepare
    cmp r0,r5
    bhi bad
prepare:
    mov r0,r5
    ldr r1,[r4,#16]
    ldr r2,[r4,#20]
    mov r3,r6
    bl hud_r3_workspace_prepare
    cmp r0,#1
    bne bad
    ldm r4,{r0-r2}
    bl hud_r3_capture_prepare
    pop {r4-r8,pc}
bad:
    mov r0,#0
    pop {r4-r8,pc}
