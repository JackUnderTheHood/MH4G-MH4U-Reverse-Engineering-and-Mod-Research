/* Dormant ordinary callback({pinned state, expected page, epoch}).
 * Must be invoked through hud_owner_invoke, never a raw live hook.
 * Caller pins gate, context, page, code and ALL native dependencies.
 * workspace_start checks captured/armed state and fixed internal pointers;
 * start_publish owns its one-attempt transaction and failure retention.
 * No activation, reset, release or cancellation of an admitted call here.
 */
.syntax unified
.arm
.text
.global hud_owner_start_callback
hud_owner_start_callback:
    push {r4,lr}
    mov r4,r0
    cmp r4,#0
    beq bad
    tst r4,#3
    bne bad
    ldr r0,[r4]
    bl hud_r3_capture_resolve
    cmp r0,#0
    beq bad
    ldr r0,[r0,#4]
    ldr r2,[r4,#4]
    cmp r0,r2
    bne bad
    ldr r2,[r4,#8]
    cmp r1,r2
    bne bad
    pop {r4,lr}
    b hud_r3_workspace_start
bad:
    mov r0,#0
    pop {r4,pc}
