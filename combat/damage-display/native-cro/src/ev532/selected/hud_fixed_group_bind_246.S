.syntax unified
.arm
.text
.global hud_fixed_group_bind_246
/* Dormant ordinary ABI. r0=qualified renderer, r1=retained immutable64,
 * r2=material EXACT00070110, r3=capacity64. Caller guarantees ownership,
 * mapping and exclusion of registry/renderer mutation for the entire call.
 * Private experiment only: bind four group slots to one immutable generated
 * zero-angle form, and sprite control to native all-zero row. Actual shader
 * semantics remain unproved: this is NOT admission to live rendering.
 * Reject before non-stack writes. No native call/retain, stack24.
 */
hud_fixed_group_bind_246:
    push {r4-r8,lr}
    mov r4,r0
    mov r5,r1
    ldr r0,material
    cmp r2,r0
    bne bad
    cmp r3,#64
    bne bad
    cmp r4,#0
    beq bad
    tst r4,#3
    bne bad
    cmp r5,#0
    beq bad
    tst r5,#15
    bne bad
.ifdef HUD_ZERO_283
    /* Shared page Groups+1A0 is private zero16 at H+3620. */
    adds r0,r5,#0x1b0
.else
    adds r0,r5,#64
.endif
    bcs bad
    add r1,r4,#0x1000
    cmp r1,r4
    blo bad
    adds r1,r1,#0x210
    bcs bad
    cmp r0,r4
    bls disjoint
    cmp r5,r1
    blo bad
disjoint:
    ldr r0,[r4,#4]
    mov r1,#384
    add r1,r1,#11
    cmp r0,r1
    blo bad
    cmp r0,#1024
    bhi bad
    ldr r6,[r4,#8]
    cmp r6,#0
    beq bad
    tst r6,#3
    bne bad
    adds r0,r6,#0x630
    bcs bad
    add r6,r6,#0x600
    add r6,r6,#24
    mov r7,#5
    ldr r8,sprite_format
check_descriptor:
    ldr r0,[r6],#4
    cmp r0,#0
    beq bad
    tst r0,#3
    bne bad
    adds r1,r0,#24
    bcs bad
    ldr r1,[r0,#8]
    and r1,r1,#63
    cmp r1,#1
    bne bad
    ldr r1,[r0,#20]
    cmp r1,r8
    bne bad
    ldr r8,group_format
    subs r7,r7,#1
    bne check_descriptor
.ifdef HUD_ZERO_283
    add r6,r5,#0x1a0
.else
    ldr r6,zero_control
.endif
    ldm r6,{r0-r3}
.ifdef HUD_CONTROL_ROW1_481
    cmp r0,#1
    bne bad
    orr r0,r1,r2
    orrs r0,r0,r3
    bne bad
.else
    orr r0,r0,r1
    orr r0,r0,r2
    orrs r0,r0,r3
    bne bad
.endif
    str r6,[r4,#0x828]
    str r5,[r4,#0x82c]
    str r5,[r4,#0x830]
    str r5,[r4,#0x834]
    str r5,[r4,#0x838]
    ldr r0,[r4,#0x188]
    orr r0,r0,#1
    str r0,[r4,#0x188]
    mov r0,#1
    pop {r4-r8,pc}
bad:
    mov r0,#0
    pop {r4-r8,pc}
/* EV251 private-generated glyph format, selected only by optional build.
 * Both exact headers select tokenD225231A/variant0/bank0 in pinned tables.
 * EV493 live output showed the completed private glyph header as 00071111;
 * keep that post-shaping value separate from the older synthetic 00000101.
 * Other native state fields are not normalized or overwritten here. */
.ifdef HUD_GROUP_MATERIAL_71111
material: .word 0x00071111
.else
.ifdef HUD_GROUP_MATERIAL_101
material: .word 0x00000101
.else
material: .word 0x00070110
.endif
.endif
sprite_format: .word 0x00040004
group_format: .word 0x00020010
zero_control: .word 0x00e18270
