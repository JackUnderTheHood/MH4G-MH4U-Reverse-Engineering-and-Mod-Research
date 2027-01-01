/* Standalone OFFLINE protocol, NO assigned runtime storage or installed hook.
 * Caller owns pinned aligned12 bytes {magic=31474f48,epoch!=0,state=0}.
 * Never reset/free. ALL participating callbacks must use this same gate.
 * r0=gate,r1=epoch; finish/leave r2=exact returned token; finish r3=success.
 * Enter returns nonzero token, finish/leave/close return bool.
 * State low bits busy1,closed2,attempted4,ready8; high28 monotonic call id.
 * Close revokes entry, NEVER authorizes resource reclamation or GPU completion.
 * Contention fails closed without spinning. No native calls or stack usage.
 */
.syntax unified
.cpu mpcore
.arm
.text
.macro validate
    cmp r0,#0
    beq deny
    tst r0,#3
    bne deny
    cmp r1,#0
    beq deny
    ldr r12,[r0,#4]
    cmp r12,r1
    bne deny
    ldr r12,[r0]
    ldr r1,magic
    cmp r12,r1
    bne deny
    add r0,r0,#8
.endm
.macro barrier
    mcr p15,0,r12,c7,c10,5
.endm
.global hud_owner_prepare_enter
hud_owner_prepare_enter:
    validate
    ldrex r1,[r0]
    cmp r1,#0
    bne cancel
    mov r2,#0x15
    b commit_token
.global hud_owner_enter
hud_owner_enter:
    validate
    ldrex r1,[r0]
    and r12,r1,#15
    cmp r12,#12
    bne cancel
    adds r2,r1,#16
    bcs cancel
    orr r2,r2,#1
commit_token:
    strex r12,r2,[r0]
    cmp r12,#0
    bne deny
    barrier
    mov r0,r2
    bx lr
.global hud_owner_prepare_finish
hud_owner_prepare_finish:
    validate
    cmp r2,#0x15
    bne deny
    ldrex r1,[r0]
    bic r12,r1,#2
    cmp r12,r2
    bne cancel
    cmp r3,#1
    bic r1,r1,#1
    orreq r1,r1,#8
    orrne r1,r1,#2
    b commit_bool
.global hud_owner_leave
hud_owner_leave:
    validate
    and r12,r2,#15
    cmp r12,#13
    bne deny
    ldrex r1,[r0]
    bic r12,r1,#2
    cmp r12,r2
    bne cancel
    bic r1,r1,#1
    b commit_bool
.global hud_owner_close
hud_owner_close:
    validate
    ldrex r1,[r0]
    orr r1,r1,#2
    barrier
    strex r12,r1,[r0]
    cmp r12,#0
    bne deny
    barrier
    tst r1,#1
    bne deny
    mov r0,#1
    bx lr
commit_bool:
    barrier
    strex r12,r1,[r0]
    cmp r12,#0
    bne deny
    barrier
    mov r0,#1
    bx lr
cancel:
    clrex
deny:
    mov r0,#0
    bx lr
magic: .word 0x31474f48
