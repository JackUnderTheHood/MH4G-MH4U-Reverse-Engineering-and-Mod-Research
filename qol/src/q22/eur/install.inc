extern "C" {
void GqRefreshHook();
void GqSelectionHook();
void GqTouchHook();
void GqPadHook();
void GqMarkHook();
void GqCounterHook();
void GqRemoveCountHook();
void GqSelectAllHook();
void GqTransferCountHook();
void GqAvailableHook();
void GqDeleteHook();
void GqRegisterHook();
void GqPoolRoomHook();
void GqValidateHook();
void GqBeginHook();
void GqCompleteHook();
void GqReceiveRoomHook();
void GqReceiveCheckHook();
void GqReceiveHook();
void GqInboxHook();
void GqSyncTempHook();
void GqSyncSavedHook();
void GqFilterTempHook();
void GqFilterSavedHook();
void GqPinnedHook();
void GqChooseHook();
void GqPagesHook();
void GqDisplayHook();
void GqRegisteredHook();
void GqCounterOpenHook();
void GqCounterPageHook();
}
static void InstallGuildList() {
    using CTRPluginFramework::Hook;
    struct Site { unsigned addr,word; void (*function)(); };
    static const Site sites[]={
        {0xbd96cc,0xe92d00f0,GqRefreshHook},
        {0x5eab34,0xe3a00000,GqSelectionHook},
        {0x612b18,0xe3500040,GqTouchHook},
        {0x6130b8,0xe3510040,GqPadHook},
        {0x6064a4,0xe35a0040,GqMarkHook},
        {0x60da6c,0xe3500000,GqCounterHook},
        {0x5eb290,0xea000001,GqRemoveCountHook},
        {0x5eb3c4,0xe5972008,GqSelectAllHook},
        {0x5eb3ac,0xe3a02000,GqTransferCountHook},
        {0x5eb640,0xeb18ee53,GqAvailableHook},
        {0x5eb7e0,0xeb18e0ee,GqDeleteHook},
        {0x5eb940,0xeb18d3a1,GqRegisterHook},
        {0xc206b4,0xe2800aca,GqPoolRoomHook},
        {0xc200ec,0xe3a04000,GqValidateHook},
        {0xc22084,0xe3a05000,GqBeginHook},
        {0xc22284,0xe28dd00c,GqCompleteHook},
        {0xa1bfa8,0xe5900010,GqReceiveRoomHook},
        {0xa1c084,0xe5993000,GqReceiveCheckHook},
        {0xa1c100,0xe0801080,GqReceiveHook},
        {0xa4c280,0xe59a0000,GqInboxHook},
        {0xa23ccc,0xe59a0000,GqSyncTempHook},
        {0xa23d94,0xe59a0000,GqSyncSavedHook},
        {0xa801a0,0xe5980000,GqFilterTempHook},
        {0xa801ec,0xe5980000,GqFilterSavedHook},
        {0x9c8248,0xe2844f41,GqPinnedHook},
        {0xa7af40,0xe3510000,GqChooseHook},
        {0xa38cb0,0xe3540000,GqPagesHook},
        {0xa2574c,0xe0809100,GqDisplayHook},
        {0xa48b1c,0xe351000a,GqRegisteredHook},
        {0xa406e0,0xe3a04000,GqCounterOpenHook},
        {0xa40768,0xe6ff0077,GqCounterPageHook},
    };
    constexpr unsigned count=sizeof(sites)/sizeof(sites[0]);
    static Hook h[count];
    static bool attached=false;
    if(attached)return;
    for(const auto& s:sites)if(!SharedAdapter::NativeWord(s.addr,s.word))return;
    for(unsigned i=0;i<count;++i) {
        const auto& s=sites[i];
        if(!SharedAdapter::AttachReplay(h[i],s.addr,s.word,reinterpret_cast<unsigned>(s.function))){
            while(i)h[--i].Disable();
            return;
        }
    }
    attached=true;
}

