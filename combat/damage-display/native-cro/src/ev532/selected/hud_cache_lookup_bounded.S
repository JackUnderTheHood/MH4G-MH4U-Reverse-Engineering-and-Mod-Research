.syntax unified
.arm
.text
.global hud_cache_lookup_bounded
/* OFFLINE ONLY. r0=live, locked manager; r2/r3=already qualified 64-bit key.
 * Exact shift0..16 bucket order of BFC3F8; no recursion or native calls.
 * Returns a BORROWED pointer or0, NOT a retained reference.
 * Caller guarantees full cache/entry lifetime and excludes all writers.
 * No pointer validation, locking, loading, allocation or reference mutation.
 */
hud_cache_lookup_bounded:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r2
    mov r6,r3
    mov r7,#0
lookup_group:
    mov r0,r5,lsr r7
    rsb r1,r7,#32
    orr r0,r0,r6,lsl r1
    mov r0,r0,lsl #21
    mov r0,r0,lsr #21
    add r8,r4,r0,lsl #4
    add r8,r8,#0x2000
    add r8,r8,#0x4c
    mov r1,#0
lookup_slot:
    ldr r0,[r8,r1,lsl #2]
    cmp r0,#0
    beq lookup_next
    ldr r2,[r0,#0x58]
    cmp r2,r5
    bne lookup_next
    ldr r2,[r0,#0x5c]
    cmp r2,r6
    beq lookup_done
lookup_next:
    add r1,r1,#1
    cmp r1,#4
    blt lookup_slot
    add r7,r7,#1
    cmp r7,#17
    blt lookup_group
    mov r0,#0
lookup_done:
    pop {r4-r8,pc}
