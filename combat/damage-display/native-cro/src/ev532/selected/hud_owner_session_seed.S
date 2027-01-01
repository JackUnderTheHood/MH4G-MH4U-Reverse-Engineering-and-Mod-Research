/* Cold serialized post-state-init callback(r0=retained descriptor).
 * Resource mode only, never diagnostic mode. Reserved page180..194.
 * No native resource access/arming/preparation. No reset or recovery.
 */
.syntax unified
.cpu mpcore
.arm
.text
.global hud_owner_session_seed
hud_owner_session_seed:
    ldr r1,[r0]
    cmp r1,#2
    bne denied
    ldr r1,[r0,#8]
    cmp r1,#0x4000
    bne denied
    ldr r2,[r0,#12]
    cmp r2,#0
    beq denied
    ldr r0,[r0,#4]
    cmp r0,#0x08000000
    blo denied
    ldr r1,limit
    cmp r0,r1
    bhi denied
    movs r1,r0,lsl #20
    bne denied
    add r0,r0,#0x180
    ldr r1,[r0]
    ldr r3,[r0,#4]
    orr r1,r1,r3
    ldr r3,[r0,#8]
    orr r1,r1,r3
    ldr r3,[r0,#12]
    orr r1,r1,r3
    ldr r3,[r0,#16]
    orrs r1,r1,r3
    bne denied
    str r2,[r0,#4]
    ldr r1,seed_magic
    str r1,[r0,#16]
    mcr p15,0,r1,c7,c10,5
    ldr r1,gate_magic
    str r1,[r0]
    mov r0,#1
    bx lr
denied:
    mov r0,#0
    bx lr
limit: .word 0x0fffc000
gate_magic: .word 0x31474f48
seed_magic: .word 0x31535043
