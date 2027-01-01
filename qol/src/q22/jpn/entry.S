.text
    .arm
    entry GqRefreshHook
    save_frame
    mov r1,lr
    bl GqBind
    restore_frame
    push {r4-r7}
    mov r6,#0
    ldr pc, =0xbc04d4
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
    ldr pc, =0x5d3c44
     9:
    restore_frame
    .word 0xe3a00000
     ldr pc, =0x5d3bdc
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
     ldr pc, =0x5fbd20
     2:
     restore_frame
     ldr pc, =0x5fbd68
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
     ldr pc, =0x5fc2f8
     2:
     restore_frame
     ldr pc, =0x5fc358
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
    ldr pc, =0x5ef4b8
    .ltorg
.text
    .arm
    entry GqCounterHook
    save_frame
    mov r0,r4
    bl GqCounterWithLayout
    str r0,[sp,#80]
    restore_frame
    ldr pc, =0x5f6c34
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
    str r0,[sp,#80]
    restore_frame
    ldr pc, =0x5d4370
     9:
    restore_frame
    ldr pc, =0x5d4340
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
     ldr pc, =0x5d4548
     2:
     restore_frame
     ldr pc, =0x5d45c0
     9:
    restore_frame
    .word 0xe5972008
     ldr pc, =0x5d446c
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
     ldr pc, =0x5d46e0
     2:
     restore_frame
     ldr pc, =0x5d4650
     9:
    restore_frame
    .word 0xe3a02000
     ldr pc, =0x5d4454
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
    ldr pc, =0x5d46e8
     9:
    restore_frame
    ldr lr, =0x5d46e8
     ldr pc, =0xc0be9c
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
    ldr pc, =0x5d4888
     9:
    restore_frame
    ldr lr, =0x5d4888
     ldr pc, =0xc08a9c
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
    ldr pc, =0x5d49e8
     9:
    restore_frame
    ldr lr, =0x5d49e8
     ldr pc, =0xc05948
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
     ldr pc, =0xc05834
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
    ldr pc, =0xc0532c
     9:
    restore_frame
    .word 0xe3a04000
     ldr pc, =0xc05270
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
    ldr pc, =0xc07384
    1:
    restore_frame
    ldr pc, =0xc07390
     9:
    restore_frame
    .word 0xe3a05000
     ldr pc, =0xc07368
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
    ldr pc, =0xc07568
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
    ldr pc, =0xa051d8
     9:
    restore_frame
    .word 0xe5900010
     ldr pc, =0xa051d8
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
     ldr pc, =0xa053a0
     2:
     restore_frame
     ldr pc, =0xa052fc
     9:
    restore_frame
    .word 0xe5993000
     ldr pc, =0xa052b4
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
    ldr pc, =0xa05358
     9:
    restore_frame
    .word 0xe0801080
     ldr pc, =0xa05330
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
    ldr pc, =0xa355f0
     9:
    restore_frame
    .word 0xe59a0000
     ldr pc, =0xa35578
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
     ldr pc, =0xa0d170
     2:
     restore_frame
     ldr pc, =0xa0d008
     9:
    restore_frame
    .word 0xe59a0000
     ldr pc, =0xa0cfc4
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
     ldr pc, =0xa0d194
     2:
     restore_frame
     ldr pc, =0xa0d0cc
     9:
    restore_frame
    .word 0xe59a0000
     ldr pc, =0xa0d08c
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
     ldr pc, =0xa693d4
     2:
     restore_frame
     ldr pc, =0xa69274
     9:
    restore_frame
    .word 0xe5980000
     ldr pc, =0xa69230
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
     ldr pc, =0xa69404
     2:
     restore_frame
     ldr pc, =0xa692bc
     9:
    restore_frame
    .word 0xe5980000
     ldr pc, =0xa6927c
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
    ldr pc, =0x9b18dc
     9:
    restore_frame
    .word 0xe2814cdd
     ldr pc, =0x9b189c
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
     ldr pc, =0xa64020
     9:
    restore_frame
    .word 0xe3510000
     ldr pc, =0xa64020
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
     ldr pc, =0xa21ff0
     9:
    restore_frame
    .word 0xe3540000
     ldr pc, =0xa21ff0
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
     ldr pc, =0xa0ea44
     9:
    restore_frame
    .word 0xe0809100
     ldr pc, =0xa0ea44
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
    ldreq pc,=0xa31ed8
    mov r4,r12
    ldrb r12,[r4,#297]
    ldr pc, =0xa31e44
     9:
    restore_frame
    .word 0xe351000a
     ldr pc, =0xa31e10
    .ltorg
.text
    .arm
    entry GqCounterOpenHook
    save_frame
    mov r0,r7
    bl GqBoard
    restore_frame
    mov r4,#0
    ldr pc, =0xa29a20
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
    ldr pc, =0xa29ab0
     9:
    restore_frame
    .word 0xe6ff0077
     ldr pc, =0xa29aa8
    .ltorg

