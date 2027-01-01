/* Offline shared-page subdivision3640..3720 (224B); caller already owns
 * mapped16KiB HUD page and serialized renderer. No native B retain/release.
 * First use requires all224 bytes zero; commit at+4. Never reinitialize.
 */
.syntax unified
.arm
.text
.global hud_unit3_first_producer_265
.global hud_unit3_repeat_producer_265
hud_unit3_first_producer_265:
 ldr r12,first
 b enter
hud_unit3_repeat_producer_265:
 ldr r12,repeat
enter:
 push {r4,lr}
 sub sp,sp,#24
 stm sp,{r0-r3}
 str r12,[sp,#16]
 add r4,r0,#0x3600
 add r4,r4,#0x40
 mov r0,r4
 bl hud_private_b_init_354
 cmp r0,#1
 bne done
 mov r0,r4
 ldr r1,[sp,#4]
 adr r2,produce
 mov r3,sp
 bl hud_private_b_scope_351
done:
 add sp,sp,#24
 pop {r4,pc}
produce:
 push {r4,lr}
 mov r4,r0
 ldr r12,[r4,#16]
 ldm r4,{r0-r3}
 blx r12
 pop {r4,pc}
first: .word hud_unit3_first_inner_354
repeat: .word hud_unit3_repeat_inner_354
.global hud_private_b_init_354
hud_private_b_init_354:
 push {r4,lr}
 mov r4,r0
 ldr r1,[r4]
 cmp r1,#2
 beq quarantined
 cmp r1,#0
 bne reject
 ldr r1,[r4,#4]
 ldr r2,magic
 cmp r1,r2
 beq ready
 cmp r1,#0
 bne reject
 mov r1,r4
 add r2,r4,#224
check:
 ldr r3,[r1],#4
 cmp r3,#0
 bne reject
 cmp r1,r2
 blo check
 ldr r1,value156
 str r1,[r4,#0x6c]
 mov r1,#1
 str r1,[r4,#0x74]
 str r1,[r4,#0xdc]
 ldr r1,magic
 str r1,[r4,#4]
ready:
 mov r0,#1
 pop {r4,pc}
quarantined:
 mov r0,#2
 pop {r4,pc}
reject:
 mov r0,#0
 pop {r4,pc}
magic: .word 0x31425650
value156: .word 0x01000006
