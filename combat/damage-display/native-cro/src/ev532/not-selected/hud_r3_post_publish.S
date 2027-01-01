/* Isolated R3 model wrapper. r0=adapter page,r1=epoch.
 * Preserves original publisher result; only runs HUD init after publication3.
 * Local descriptor reservation page+100..120 requires pinned owner integration.
 * No native/static hook. Caller must serialize through validated dispatcher.
 */
.syntax unified
.cpu mpcore
.arm
.fpu vfp
.text
.global hud_r3_post_publish
hud_r3_post_publish:
    push {r4-r6,lr}
    mov r4,r0
    mov r5,r1
    ldr r12,=0x02031800
    blx r12
    push {r0-r12,lr}
    mrs r0,cpsr
    vmrs r1,fpscr
    push {r0,r1}
    vpush {d0-d15}
    sub sp,sp,#16
    ldr r0,[sp,#152]
    cmp r0,#3
    bne done
    ldr r0,=0x010fd000
    ldr r1,[r0,#0x4c]
    cmp r1,#4
    bne done
    ldr r1,[r0,#0x14c]
    cmp r1,r5
    bne done
    ldr r1,[r0,#0x13c]
    ldr r2,[r0,#0x140]
    sub r1,r1,r2
    cmp r1,#1
    bne done
    ldr r0,=0x0109cd18
    ldr r0,[r0]
    str r0,[sp]
    ldr r0,=0x02007980
    str r0,[sp,#4]
    ldr r0,=0x020079e0
    str r0,[sp,#8]
    add r0,r4,#0x100
    mov r1,sp
    mov r2,r5
    bl hud_r3_state_init
.ifdef HUD_OWNER_SESSION_SEED
    cmp r0,#1
    bne done
    add r0,r4,#0x100
    bl hud_owner_session_seed
.endif
.ifdef HUD_OWNER_COLD_PROBE
    cmp r0,#1
    bne done
    add r0,r4,#0x100
    bl hud_owner_cold_probe
.endif
done:
    add sp,sp,#16
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
    pop {r4-r6,pc}
.ltorg
