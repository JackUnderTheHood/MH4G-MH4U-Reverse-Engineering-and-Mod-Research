.syntax unified
.arm
.text
.global hud_r3_text_prepare
/* Private one-attempt text owner. r0=fresh zero4096 (aligned16),
 * r1=owned committed capture112, r2=owned style24 (xyz,wh,color).
 * Caller proves mapped/disjoint inputs, serialization and retained texture.
 * No allocation/global-font replacement/publication/free. Private shaping
 * link REQUIRED. Output +8 points at384B glyphs only when result+4==1.
 * state0 fresh,1 attempted,2 terminal. Failure storage retained, no retry.
 */
hud_r3_text_prepare:
    push {r4-r10,lr}
    sub sp,sp,#16
    mov r4,r0
    mov r5,r1
    mov r6,r2
    cmp r4,#0
    beq reject
    tst r4,#15
    bne reject
    orr r0,r5,r6
    tst r0,#3
    bne reject
    cmp r5,#0
    cmpne r6,#0
    beq reject
    adds r7,r4,#4096
    bcs reject
    adds r0,r5,#112
    bcs reject
    cmp r0,r4
    bls style_check
    cmp r5,r7
    blo reject
style_check:
    adds r0,r6,#24
    bcs reject
    cmp r0,r4
    bls zero_check
    cmp r6,r7
    blo reject
zero_check:
    mov r0,r4
zero_loop:
    ldr r1,[r0],#4
    cmp r1,#0
    bne reject
    cmp r0,r7
    blo zero_loop
    mov r0,#1
    str r0,[r4]
    mov r0,r5
    add r1,r4,#0x100
    bl hud_r3_font_view
    cmp r0,#1
    bne failed
    add r0,r4,#0x100
    str r0,[r4,#0x264]
    add r0,r4,#0x200
    str r0,[r4,#0x300]
    add r0,r4,#0x340
    str r0,[r4,#0x334]
    adr r7,pools
    mov r8,#4
pool_loop:
    ldmia r7!,{r0-r3,r9,r10}
    add r0,r4,r0
    add r1,r4,r1
    add r10,r4,r10
    str r0,[r10]
    str r9,[sp]
    bl hud_private_pool_init
    cmp r0,#1
    bne failed
    subs r8,r8,#1
    bne pool_loop
    add r0,r4,#0x320
    add r1,r4,#0x880
    str r0,[r1]
    add r1,r1,#8
    bl hud_checked_text_pair
    cmp r0,#0
    beq failed
    str r0,[r4,#0x884]
    ldr r0,text12
    str r0,[r4,#0x890]
    mov r0,#0x33
    str r0,[r4,#0x894]
    add r0,r6,#12
    str r0,[sp]
    add r0,r6,#20
    str r0,[sp,#4]
    add r0,r4,#0x280
    str r0,[sp,#8]
    add r0,r4,#0x880
    add r1,r4,#0x890
    mov r2,#3
    mov r3,r6
    bl hud_fixed_text_admission
    cmp r0,#1
    bne failed
    ldr r0,[r4,#0x2d8]
    cmp r0,#3
    bne failed
    ldr r0,[r4,#0x3a0]
    cmp r0,#3
    bne failed
    add r0,r4,#0x500
    str r0,[r4,#8]
    mov r0,#1
    b terminal
failed:
    mov r0,#0
terminal:
    str r0,[r4,#4]
    mov r1,#2
    str r1,[r4]
    add sp,sp,#16
    pop {r4-r10,pc}
reject:
    mov r0,#0
    add sp,sp,#16
    pop {r4-r10,pc}
.align 2
text12: .word 0x00320031
/* header, backing, stride, count, backing bytes, directory slot */
pools:
    .word 0x380,0x400,36,6,240,0x340
    .word 0x394,0x500,128,4,528,0x344
    .word 0x3a8,0x780,128,1,132,0x350
    .word 0x3bc,0x820,48,1,52,0x34c
