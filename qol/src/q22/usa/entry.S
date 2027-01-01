.text
    .arm
    entry GqRefreshHook
    save_frame
    mov r1,lr
    bl GqBind
    restore_frame
    push {r4-r7}
    mov r6,#0
    ldr pc, =0xbd9684
    .ltorg
.text
    .arm
    entry GqSelectionHook
    save_frame
    ldr r0,[r7,#12]
    cmp r0,#30
    cmpne r0,#100
    bne 9f
    restore_frame
    mov r0,#0
    str r0,[sp,#200]
    ldr pc, =0x5eab78
     9:
    restore_frame
    .word 0xe3a00000
     ldr pc, =0x5eab10
    .ltorg
.text
    .arm
    entry GqTouchHook
    save_frame
    mov r1,r0
    mov r0,r8
    mov r2,#1
    bl GqFlag
    cmp r0,#0
     beq 2f
     restore_frame
     ldr pc, =0x612b2c
     2:
     restore_frame
     ldr pc, =0x612b74
    .ltorg
.text
    .arm
    entry GqPadHook
    save_frame
    mov r0,r8
    mov r2,#1
    bl GqFlag
    cmp r0,#0
     beq 2f
     restore_frame
     ldr pc, =0x613104
     2:
     restore_frame
     ldr pc, =0x613164
    .ltorg
.text
    .arm
    entry GqMarkHook
    save_frame
    mov r0,r6
    mov r1,r10
    mov r2,#0
    bl GqFlag
    str r0,[sp,#76]
    restore_frame
    ldr pc, =0x6064b8
    .ltorg
.text
    .arm
    entry GqCounterHook
    save_frame
    mov r0,r4
    bl GqCounterWithLayout
    str r0,[sp,#80]
    restore_frame
    ldr pc, =0x60da90
    .ltorg
.text
    .arm
    entry GqRemoveCountHook
    save_frame
    ldr r0,[r7,#12]
    cmp r0,#30
    cmpne r0,#100
    bne 9f
    mov r0,r7
    bl GqCount
    str r0,[sp,#84]
    restore_frame
    ldr pc, =0x5eb2a4
     9:
    restore_frame
    ldr pc, =0x5eb274
    .ltorg
.text
    .arm
    entry GqSelectAllHook
    save_frame
    ldr r0,[r7,#12]
    cmp r0,#30
    cmpne r0,#100
    bne 9f
    mov r0,r7
    bl GqAll
    cmp r0,#0
     beq 2f
     restore_frame
     ldr pc, =0x5eb47c
     2:
     restore_frame
     ldr pc, =0x5eb4f4
     9:
    restore_frame
    .word 0xe5972008
     ldr pc, =0x5eb3a0
    .ltorg
.text
    .arm
    entry GqTransferCountHook
    save_frame
    ldr r0,[r7,#12]
    cmp r0,#30
    cmpne r0,#100
    bne 9f
    mov r0,r7
    bl GqCount
    str r0,[sp,#92]
    cmp r0,#0
     beq 2f
     restore_frame
     ldr pc, =0x5eb614
     2:
     restore_frame
     ldr pc, =0x5eb584
     9:
    restore_frame
    .word 0xe3a02000
     ldr pc, =0x5eb388
    .ltorg
.text
    .arm
    entry GqAvailableHook
    save_frame
    ldr r0,[r7,#12]
    cmp r0,#30
    cmpne r0,#100
    bne 9f
    mov r0,#1
    bl GqSpace
    str r0,[sp,#72]
    restore_frame
    ldr pc, =0x5eb61c
     9:
    restore_frame
    ldr lr, =0x5eb61c
     ldr pc, =0xc26f44
    .ltorg
.text
    .arm
    entry GqDeleteHook
    save_frame
    ldr r0,[r7,#12]
    cmp r0,#30
    cmpne r0,#100
    bne 9f
    mov r0,r7
    mov r1,#0
    bl GqSubmit
    restore_frame
    ldr pc, =0x5eb7bc
     9:
    restore_frame
    ldr lr, =0x5eb7bc
     ldr pc, =0xc23b50
    .ltorg
.text
    .arm
    entry GqRegisterHook
    save_frame
    ldr r0,[r7,#12]
    cmp r0,#30
    cmpne r0,#100
    bne 9f
    mov r0,r7
    mov r1,#1
    bl GqSubmit
    restore_frame
    ldr pc, =0x5eb91c
     9:
    restore_frame
    ldr lr, =0x5eb91c
     ldr pc, =0xc2077c
    .ltorg
.text
    .arm
    entry GqPoolRoomHook
    save_frame
    mov r0,#0
    bl GqSpace
    cmn r0,#1
    beq 9f
    cmp r0,#0
    movne r0,#1
    str r0,[sp,#72]
    restore_frame
    bx lr
     9:
    restore_frame
    .word 0xe2800aca
     ldr pc, =0xc20668
    .ltorg
.text
    .arm
    entry GqValidateHook
    save_frame
    mov r0,r6
    bl GqDuplicate
    cmn r0,#1
    beq 9f
    cmp r0,#0
    moveq r0,#1
    movne r0,#0
    str r0,[sp,#72]
    restore_frame
    ldr pc, =0xc20160
     9:
    restore_frame
    .word 0xe3a04000
     ldr pc, =0xc200a0
    .ltorg
.text
    .arm
    entry GqBeginHook
    save_frame
    mov r0,r4
    add r1,sp,#88
    bl GqBegin
    cmn r0,#1
    beq 9f
    str r0,[sp,#92]
    cmp r0,#100
    blo 1f
    restore_frame
    ldr pc, =0xc22054
    1:
    restore_frame
    ldr pc, =0xc22060
     9:
    restore_frame
    .word 0xe3a05000
     ldr pc, =0xc22038
    .ltorg
.text
    .arm
    entry GqCompleteHook
    save_frame
    mov r0,r4
    mov r1,r5
    bl GqEnd
    str r0,[sp,#92]
    restore_frame
    add sp,sp,#12
    ldr pc, =0xc22238
    .ltorg
.text
    .arm
    entry GqReceiveRoomHook
    save_frame
    mov r0,#0
    bl GqSpace
    cmn r0,#1
    beq 9f
    ldr r1,[sp,#72]
    str r0,[r1,#16]
    str r0,[sp,#72]
    restore_frame
    ldr pc, =0xa1bf74
     9:
    restore_frame
    .word 0xe5900010
     ldr pc, =0xa1bf74
    .ltorg
.text
    .arm
    entry GqReceiveCheckHook
    save_frame
    mov r0,r6
    bl GqDuplicate
    cmn r0,#1
    beq 9f
    cmp r0,#0
     beq 2f
     restore_frame
     ldr pc, =0xa1c13c
     2:
     restore_frame
     ldr pc, =0xa1c098
     9:
    restore_frame
    .word 0xe5993000
     ldr pc, =0xa1c050
    .ltorg
.text
    .arm
    entry GqReceiveHook
    save_frame
    mov r0,r6
    bl GqAccept
    cmn r0,#1
    beq 9f
    restore_frame
    ldr pc, =0xa1c0f4
     9:
    restore_frame
    .word 0xe0801080
     ldr pc, =0xa1c0cc
    .ltorg
.text
    .arm
    entry GqInboxHook
    save_frame
    cmp r11,#0
    beq 9f
    mov r0,r6
    bl GqAccept
    cmn r0,#1
    beq 9f
    restore_frame
    ldr pc, =0xa4c2c4
     9:
    restore_frame
    .word 0xe59a0000
     ldr pc, =0xa4c24c
    .ltorg
.text
    .arm
    entry GqSyncTempHook
    save_frame
    mov r0,r5
    mov r1,#0
    bl GqLookup
    cmn r0,#1
    beq 9f
    cmp r0,#0
     beq 2f
     restore_frame
     ldr pc, =0xa23e48
     2:
     restore_frame
     ldr pc, =0xa23cdc
     9:
    restore_frame
    .word 0xe59a0000
     ldr pc, =0xa23c98
    .ltorg
.text
    .arm
    entry GqSyncSavedHook
    save_frame
    mov r0,r5
    mov r1,#1
    bl GqLookup
    cmn r0,#1
    beq 9f
    cmp r0,#0
     beq 2f
     restore_frame
     ldr pc, =0xa23e6c
     2:
     restore_frame
     ldr pc, =0xa23da4
     9:
    restore_frame
    .word 0xe59a0000
     ldr pc, =0xa23d60
    .ltorg
.text
    .arm
    entry GqFilterTempHook
    save_frame
    mov r0,r5
    mov r1,#0
    bl GqLookup
    cmn r0,#1
    beq 9f
    cmp r0,#0
     beq 2f
     restore_frame
     ldr pc, =0xa802f8
     2:
     restore_frame
     ldr pc, =0xa80194
     9:
    restore_frame
    .word 0xe5980000
     ldr pc, =0xa80150
    .ltorg
.text
    .arm
    entry GqFilterSavedHook
    save_frame
    mov r0,r5
    mov r1,#1
    bl GqLookup
    cmn r0,#1
    beq 9f
    cmp r0,#0
     beq 2f
     restore_frame
     ldr pc, =0xa80324
     2:
     restore_frame
     ldr pc, =0xa801e0
     9:
    restore_frame
    .word 0xe5980000
     ldr pc, =0xa8019c
    .ltorg
.text
    .arm
    entry GqPinnedHook
    save_frame
    mov r0,r9
    mov r1,#1
    bl GqLookup
    cmn r0,#1
    beq 9f
    subs r0,r0,#1
    mvnmi r0,#1
    str r0,[sp,#104]
    restore_frame
    ldr pc, =0x9c8254
     9:
    restore_frame
    .word 0xe2844f41
     ldr pc, =0x9c8214
    .ltorg
.text
    .arm
    entry GqChooseHook
    save_frame
    mov r0,#1
    bl GqTotal
    cmn r0,#1
    beq 9f
    str r0,[sp,#76]
    restore_frame
    .word 0xe3510000
     ldr pc, =0xa7aef0
     9:
    restore_frame
    .word 0xe3510000
     ldr pc, =0xa7aef0
    .ltorg
.text
    .arm
    entry GqPagesHook
    save_frame
    mov r0,#1
    bl GqTotal
    cmn r0,#1
    beq 9f
    str r0,[sp,#88]
    restore_frame
    .word 0xe3540000
     ldr pc, =0xa38c7c
     9:
    restore_frame
    .word 0xe3540000
     ldr pc, =0xa38c7c
    .ltorg
.text
    .arm
    entry GqDisplayHook
    save_frame
    mov r0,#1
    bl GqTotal
    cmn r0,#1
    beq 9f
    str r0,[sp,#104]
    restore_frame
    .word 0xe0809100
     ldr pc, =0xa25718
     9:
    restore_frame
    .word 0xe0809100
     ldr pc, =0xa25718
    .ltorg
.text
    .arm
    entry GqRegisteredHook
    save_frame
    mov r0,r1
    bl GqRegistered
    cmn r0,#1
    beq 9f
    str r0,[sp,#120]
    restore_frame
    push {r4,lr}
    cmp r12,#0
    ldreq pc,=0xa48bb4
    mov r4,r12
    ldrb r12,[r4,#297]
    ldr pc, =0xa48b20
     9:
    restore_frame
    .word 0xe351000a
     ldr pc, =0xa48ae8
    .ltorg
.text
    .arm
    entry GqCounterOpenHook
    save_frame
    mov r0,r7
    bl GqBoard
    restore_frame
    mov r4,#0
    ldr pc, =0xa406ac
    .ltorg
.text
    .arm
    entry GqCounterPageHook
    save_frame
    bl GqPageInfo
    cmp r0,#0
    beq 9f
    lsr r1,r0,#8
    and r1,r1,#255
    lsr r2,r0,#16
    and r3,r0,#255
    str r3,[sp,#424]
    str r1,[sp,#100]
    str r2,[sp,#104]
    restore_frame
    sub r9,r9,r7,lsl #2
    sub r10,r10,r7,lsl #4
    ldr pc, =0xa4073c
     9:
    restore_frame
    .word 0xe6ff0077
     ldr pc, =0xa40734
    .ltorg

