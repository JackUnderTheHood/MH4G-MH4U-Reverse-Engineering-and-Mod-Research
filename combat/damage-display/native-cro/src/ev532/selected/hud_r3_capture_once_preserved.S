.syntax unified
.arm
.fpu vfp
.text
.global hud_r3_capture_once_preserved
.extern hud_r3_capture_once
/* OFFLINE descriptor/epoch/context ABI from hud_r3_capture_once, but preserves
 * the incoming CPU and reports only through owned control/output memory.
 * 192B envelope; requires independent total stack and source admission.
 * This does not discover the descriptor, arm the trial or replay a hook. */
hud_r3_capture_once_preserved:
    push {r0-r12,lr}
    mrs r0,cpsr
    vmrs r1,fpscr
    push {r0,r1}
    vpush {d0-d15}
    ldr r0,[sp,#136]
    ldr r1,[sp,#140]
    ldr r2,[sp,#144]
    bl hud_r3_capture_once
    vpop {d0-d15}
    pop {r0,r1}
    vmsr fpscr,r1
    msr cpsr_fs,r0
    pop {r0-r12,lr}
    bx lr
