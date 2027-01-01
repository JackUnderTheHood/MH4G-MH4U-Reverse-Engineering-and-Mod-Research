.syntax unified
.arm
.fpu vfp
.text

/* The hook sites sit inside native routines with live flags and volatile registers. */
.macro save_frame
    push {r0-r12, lr}
    mrs r12, cpsr
    vmrs r3, fpscr
    push {r3, r12}
    vpush {d0-d7}
.endm

.macro restore_frame
    vpop {d0-d7}
    pop {r3, r12}
    vmsr fpscr, r3
    msr cpsr_f, r12
    pop {r0-r12, lr}
.endm

.macro entry name
    .global \name
    .type \name, %function
\name:
.endm

@ Internal AAPCS leaf. Compare all 24 bytes of an aligned hunter name.
@ LDM leaves the first group's flags intact for the remaining comparisons.
entry TransmogEqualName
    push {r4-r7}
    ldmia r0!, {r2-r4}
    ldmia r1!, {r5-r7}
    cmp r2, r5
    cmpeq r3, r6
    cmpeq r4, r7
    ldmia r0, {r2-r4}
    ldmia r1, {r5-r7}
    cmpeq r2, r5
    cmpeq r3, r6
    cmpeq r4, r7
    moveq r0, #1
    movne r0, #0
    pop {r4-r7}
    bx lr

@ Home camera setup resolves player zero at 0xBE993C. Supply the validated
@ local hall actor in r0 and join the same body with its original stack frame.
entry StartHallHunterCamera
    push {r4-r6, lr}
    mov r5, r0
    vpush {d8-d12}
    mov r0, r1
    ldr pc, =0x00be9940

entry BindAppearanceHook
    save_frame
    mov r0, r4
    bl BindAppearance
    restore_frame
    mov r3, #1
    mov r1, #0
    ldr pc, =0xa2f8f4

entry CountAppearanceHook
    save_frame
    cmp r9, #6
    bne 1f
    ldrb r0, [r4, #11]
    cmp r0, #5
    bne 1f
    mov r0, r4
    bl HasTransmogRow
    cmp r0, #0
    movne r0, #8
    strbne r0, [r4, #11]
    strne r0, [sp, #76]    @ Match the live count in r1.
1:
    restore_frame
    mov r0, #1
    strb r0, [r4, #9]
    ldr pc, =0xa2fa60

entry SelectAppearanceHook
    cmp r0, #1
    bne 2f
    save_frame
    mov r0, r5
    mov r1, r4
    bl OpenTransmogPage
    cmp r0, #0
    beq 1f
    restore_frame
    ldr pc, =0x9b396c
1:
    restore_frame          @ Restore the confirmation flags for the native BEQ.
2:
    ldr pc, =0x9b36e4

entry ReleaseAppearanceHook
    add r0, r1, #0x1400
    add r0, r0, #0x1e4
    save_frame
    bl ReleaseAppearance
    restore_frame
    ldr pc, =0xa3ec04

@ Before the native view shortcut, after the stock hunter rotation update.
entry CatalogInputHook
    save_frame
    ldr r0, [sp, #140]
    mov r1, r6
    bl HandleCatalogInput
#ifdef TRANSMOG_UNIFIED
    cmp r0, #3
    beq 3f
#endif
    cmp r0, #2
    beq 2f
    restore_frame
    ldr r0, [sp, #0xc]
    mov r2, #1
    ldr pc, =0x00a08a30
2:
    restore_frame
    ldr pc, =0x00a090b0
#ifdef TRANSMOG_UNIFIED
3:
    restore_frame
    ldr r9, =0x00fad88c     @ Original audio owner literal at 0x00a090c0.
    ldr pc, =0x00a08d04
#endif

entry EquipmentInputHook
    save_frame
    ldr r0, [sp, #140]   @ Native caller's lobby argument, above the saved frame.
    mov r1, r6
    bl HandleTransmogEquipment
#ifdef TRANSMOG_UNIFIED
    cmp r0, #3
    beq 3f
#endif
    cmp r0, #2
    beq 2f
    cmp r0, #0
    beq 1f
    restore_frame
    ldr pc, =0x00a08c88
1:
    restore_frame
    ldr r0, [sp, #0xc]
    mov r1, #0x10
    ldr pc, =0x00a08aa4
2:
    restore_frame
    ldr pc, =0x00a090b0
#ifdef TRANSMOG_UNIFIED
3:
    restore_frame
    ldr pc, =0x00a08d04
#endif

entry ReleaseEquipmentHook
    save_frame
    bl ReleaseTransmogPage
    restore_frame
    push {r4-r12, lr}
    mov r5, r0
    ldr pc, =0x00573dcc

entry AvatarModelHook
    and r2, r1, #1
    mov r1, r7
    push {r4, lr}
    bl TransmogAvatarModel
    pop {r4, lr}
    ldr pc, =0xaf39d8

@ Reject non-local records before the large VFP/CPU spill. The selector
@ still validates exact LR, snapshot, equipment, identity and enable state.
@ Both native prologues preserve flags. Restore them on either exit.
.macro model_gate weapon, native
    push {r4, r5}
    mrs r4, cpsr
    ldr r5, =transmogEnabled
    ldrb r5, [r5]
    cmp r5, #0
    beq .Lpass\@
.if \weapon
    @ The four avatar callers in 0x2dxxxx and 0x64xxxx use their own
    @ pending/active buffers instead of the local quest snapshot.
    mov r5, lr, lsr #16
    cmp r5, #0x2d
    cmpne r5, #0x64
    beq .Lcheck\@
.endif
    ldr r5, =0x00f976b8
    ldr r5, [r5]
    sub r5, r1, r5
.if \weapon
    cmp r5, #0xda            @ game + 0xa8 + 0x32
    bne .Lpass\@
.else
    sub r5, r5, #0xf6        @ game + 0xa8 + 0x4e
    cmp r5, #112             @ five armor starts, 28 bytes apart
    bhi .Lpass\@
.endif
.Lcheck\@:
    msr cpsr_f, r4
    pop {r4, r5}
    b .Lchecked\@
.Lpass\@:
    msr cpsr_f, r4
    pop {r4, r5}
    b \native
.Lchecked\@:
.endm

entry WeaponModelHook
    model_gate 1, .LstockWeapon
    save_frame
    mov r0, r1
    mov r1, lr
    bl TransmogWeaponModel
    cmp r0, #0
    beq 1f
    str r0, [sp, #72]
    restore_frame
    bx lr
1:
    restore_frame
.LstockWeapon:
    mov r2, r1
    str lr, [sp, #-4]!
    ldr pc, =0x002ec1dc

entry EquipmentDetailsHook
    save_frame
    mov r0, r4
    mov r1, r6
    bl TransmogDetails
    restore_frame
    ldrh r0, [r5, #2]
    cmp r0, #0
    ldr pc, =0x005d0f00

entry EquipmentClockHook
    @ The displaced load and compare own r0 and NZCV. A closed menu with
    @ an already reset clock needs no C++ dispatch or register spill.
    ldrb r0, [r4]
    cmp r0, #0
    bne 1f
    ldr r0, =TransmogDisplayPage
    ldr r0, [r0]
    cmp r0, #0
    ldreq pc, =0x005d0c1c
1:
    save_frame
    mov r0, r4
    bl TransmogClock
    restore_frame
    ldrb r0, [r4]
    cmp r0, #0
    ldr pc, =0x005d0c1c

entry EquipmentStatusHook
    save_frame
    mov r0, r6
    mov r1, r4
    mov r2, r10
    add r3, sp, #136    @ Original SP+8 is the native icon node.
    bl TransmogStatus
    restore_frame
    cmp r4, #0
    nop
    ldr pc, =0x00580488

entry EquipmentHeaderHook
    save_frame
    mov r0, r4
    mov r1, r6
    mov r2, r5
    bl TransmogHeader
    cmp r0, #0
    strne r0, [sp, #80]  @ Saved R2 is only the name lookup ID. R6 remains the real record.
    restore_frame
    sub r0, r1, #1
    cmp r0, #5
    ldr pc, =0x0027498c

entry EquipmentBoxIconHook
    save_frame
    ldr r0, [sp, #132]  @ Original SP+4, after the linear or mapped slot lookup.
    mov r1, r5
    ldr r2, [sp, #212]  @ Original SP+0x54, before native dimming.
    bl TransmogBoxIcon
    restore_frame
    ldr r0, [r10, #0xc]
    ldr r2, [sp, #0x50]
    ldr pc, =0x005734ac

entry EquipmentBoxNameHook
    save_frame
    ldr r0, [sp, #0x194] @ Original SP+0x114, selected box record.
    mov r1, r6
    bl TransmogBoxName
    restore_frame
    ldrh r1, [r6, #0xb4]
    tst r1, #6
    ldr pc, =0x00573804

entry HallBoxLayoutHook
    save_frame
    bl HallBoxLayout
    str r0, [sp, #76]
    restore_frame
    push {r4-r8, lr}
    cmp r1, #8
    ldr pc, =0x005745ec

entry SlotPreviewHook
    save_frame
    mov r0, r9
    mov r1, r7
    mov r2, r4
    bl TransmogSlotPreview
    restore_frame
    ldrb r0, [r4]
    mov r2, #0x1a
    ldr pc, =0x00bc69a4

entry LocalAvatarHook
    save_frame
    mov r2, lr
    mov r3, r9    @ Original card pointer only on the guild-card call path.
    bl TransmogLocalAvatar
    restore_frame
    push {r4-r8, lr}
    mov r5, r1
    ldr pc, =0x00af2768

entry PresetRestoreHook
    save_frame
    mov r0, r6
    mov r1, r4
    mov r2, r7
    bl TransmogPreset
    restore_frame
    ldrb r1, [r4, #0x18]
    mov r0, r7
    ldr pc, =0x00c030c0

@ Native 0x2EE204 has pushed R4, R5 and LR. Keep the conditional
@ male/female loads together with the original flags at the continuation.
entry PigmentModelHook
    sub sp, sp, #4
    save_frame
    mov r1, r5
    ldr r2, [sp, #140]
    bl TransmogPigmentModel
    str r0, [sp, #72]
    restore_frame
    add sp, sp, #4
    cmp r4, #0
    ldrheq r0, [r0]
    ldr pc, =0x002ee238

@ Armor-only branch of the native default-color resolver. R2 still
@ points at the record. The saved LR distinguishes rendering from writes.
entry PigmentDefaultHook
    save_frame
    mov r1, r2
    ldr r2, [sp, #140]
    bl TransmogPigmentTable
    str r0, [sp, #72]
    restore_frame
    ldrb r0, [r0, #0x13]
    ldr r1, =0x00f38098
    ldr pc, =0x002f3950

@ Only the two pigment UI routines need an adjusted default swatch.
@ Skip the full frame on the actor and material paths.
entry PigmentSwatchHook
    ldrh r0, [r3, #4]
    push {r1, ip}
    mrs ip, cpsr
    ldr r1, [sp, #12]
    lsr r1, r1, #16
    cmp r1, #0x22
    cmpne r1, #0xa8
    bne .LnativeSwatch
    msr cpsr_f, ip
    pop {r1, ip}
    save_frame
    ldr r1, [sp, #84]     @ Original R3, before save_frame reads FPSCR.
    ldr r2, [sp, #132]
    bl TransmogPigmentSwatch
    str r0, [sp, #72]
    restore_frame
    b .LwriteSwatch
.LnativeSwatch:
    msr cpsr_f, ip
    pop {r1, ip}
.LwriteSwatch:
    strh r0, [r2]
    ldr pc, =0x002ec99c

entry FieldArmorHook
    model_gate 0, .LstockArmor
    save_frame
    mov r0, r1
    mov r1, lr
    bl TransmogFieldArmor
    str r0, [sp, #76]
    restore_frame
.LstockArmor:
    push {r4-r7, lr}
    mov r5, r1
    ldr pc, =0x002ef460

entry HunterEditSelectHook
    save_frame
    ldrb r2, [r0, #0x1d0]
    ldrsb r1, [r4, #0x27]
    mov r0, r7
    bl HunterEditSelect
    str r0, [sp, #72]
    restore_frame
    cmp r0, #0
    ldr pc, =0x00bc7650

entry HunterEditPreviewHook
    save_frame
    mov r1, lr
    bl HunterEditPreview
    cmp r0, #0
    beq 1f
    restore_frame
    bx lr
1:
    restore_frame
    push {r0-r11, lr}
    sub sp, sp, #0x14
    ldr pc, =0x00b641e0

entry HunterEditFinishHook
    save_frame
    mov r1, r6
    mov r2, lr
    bl HunterEditFinish
    cmp r0, #0
    beq 1f
    restore_frame
    bx lr
1:
    restore_frame
    push {r3-r11, lr}
    mov r8, r0
    ldr pc, =0x00b6277c

entry AppearanceGuardHook
    save_frame
    mov r0, r4
    bl ShiftAppearanceIndex
    cmp r0, #0
    beq 1f
    restore_frame
    ldrsb r0, [r4, #9]
    ldrb r0, [r0, r7]
    sub r0, r0, #3
    ldr pc, =0x00a2fc68
1:
    restore_frame
    ldrsb r0, [r4, #9]
    ldrb r0, [r0, r7]
    ldr pc, =0x00a2fc68


    .text
    .ltorg

    .text
    .ltorg
entry RegisterHallHook
    save_frame
    mov r0, r8
    mov r1, r6
    mov r2, r5
    bl RegisterHallPalette
    str r0, [sp, #96]
    restore_frame
    uxth r0, r6
    strh r0, [r7, #0x42]
    ldr pc, =0xbf6438
    .ltorg

entry HallPaletteHook
    strb r0, [r4, #0x826]
    save_frame
    mov r0, r4
    bl HallPaletteGroups
    str r0, [sp, #76]
    restore_frame
    ldr pc, [pc, #0]
    nop
    .word 0x583918
    .ltorg

entry AppearanceHelpHook
    save_frame
    mov r0, r5
    bl ShowTransmogHelp
    cmp r0, #2
    beq 2f
    cmp r0, #0
    beq 1f
    restore_frame
    ldr pc, =0x00a7afac
1:
    restore_frame
    cmp r4, #4
    ldr pc, =0x00a7b188
2:
    restore_frame
    sub r4, r4, #3
    cmp r4, #4
    ldr pc, =0x00a7b188

.ltorg

#ifdef TRANSMOG_UNIFIED
@ Replace one path-table load. The stock continuation uses the original PC.
.macro route_path next
    save_frame
    mov r0, r2
    bl SelectLocaleResource
    str r0, [sp, #80]
    restore_frame
    ldr pc, =\next
.endm

entry LocaleQuestPath
    ldr r2, [r1, r0, lsl #2]
    route_path 0x00ba9eb8

entry LocaleLobbyPath
    ldr r2, [r1, #8]
    route_path 0x00bad1a8

entry LocaleLobbyReturnPath
    ldr r2, [r1, #8]
    route_path 0x00bada34
.ltorg

@ Root only. Native forced transitions, timers and page preparation ran first.
entry StartModInputHook
    save_frame
    mov r0, r4
    mov r1, r5
    bl StartModInput
    cmp r0, #0
    bne 1f
    restore_frame
    tst r5, #0x20
    ldr pc, =0x005dfda8
1:
    restore_frame
    ldr pc, =0x005e06ac

entry StartModCountHook
    save_frame
    bl StartModCount
    str r0, [sp, #80]
    restore_frame
    ldr pc, =0x005f1014

entry StartModOpenHook
    save_frame
    bl StartModReset
    restore_frame
    push {r4-r8, lr}
    ldr pc, =0x005d0ae0

entry StartModReleaseHook
    save_frame
    bl StartModRelease
    restore_frame
    push {r4-r8, lr}
    ldr pc, =0x0057a7e0
.ltorg
#endif

.section .note.GNU-stack,"",%progbits

.text
.align 2
@ Only the lobby manager consumes this table. The stock allocator owns all
@ storage, including the combined entry count derived from the component counts.
entry LobbyCapacityHook
    ldr r0, =.LexpandedLobby
    vldmia r0, {s0-s9}
    add r0, sp, #8
    ldr pc, =0xbf5f90
.ltorg
.align 2
.LexpandedLobby:
    .word 1546,7405,18505,0,5081,1257,2048,700,16,16

@ r5 is the action queue, r6 the exact set returned by the native getter.
@ The original epilogue returns directly to the Item Box dispatcher.
entry PresetRowsHook
    save_frame
    mov r0, r5
    mov r1, r6
    bl TransmogSetRows
    restore_frame
    add sp, sp, #0x374
    pop {r4-r11, pc}
.ltorg
