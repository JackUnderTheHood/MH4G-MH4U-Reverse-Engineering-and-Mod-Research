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
        {0xbd967c,0xe92d00f0,GqRefreshHook},
        {0x5eab0c,0xe3a00000,GqSelectionHook},
        {0x612af0,0xe3500040,GqTouchHook},
        {0x613090,0xe3510040,GqPadHook},
        {0x60647c,0xe35a0040,GqMarkHook},
        {0x60da44,0xe3500000,GqCounterHook},
        {0x5eb268,0xea000001,GqRemoveCountHook},
        {0x5eb39c,0xe5972008,GqSelectAllHook},
        {0x5eb384,0xe3a02000,GqTransferCountHook},
        {0x5eb618,0xeb18ee49,GqAvailableHook},
        {0x5eb7b8,0xeb18e0e4,GqDeleteHook},
        {0x5eb918,0xeb18d397,GqRegisterHook},
        {0xc20664,0xe2800aca,GqPoolRoomHook},
        {0xc2009c,0xe3a04000,GqValidateHook},
        {0xc22034,0xe3a05000,GqBeginHook},
        {0xc22234,0xe28dd00c,GqCompleteHook},
        {0xa1bf70,0xe5900010,GqReceiveRoomHook},
        {0xa1c04c,0xe5993000,GqReceiveCheckHook},
        {0xa1c0c8,0xe0801080,GqReceiveHook},
        {0xa4c248,0xe59a0000,GqInboxHook},
        {0xa23c94,0xe59a0000,GqSyncTempHook},
        {0xa23d5c,0xe59a0000,GqSyncSavedHook},
        {0xa8014c,0xe5980000,GqFilterTempHook},
        {0xa80198,0xe5980000,GqFilterSavedHook},
        {0x9c8210,0xe2844f41,GqPinnedHook},
        {0xa7aeec,0xe3510000,GqChooseHook},
        {0xa38c78,0xe3540000,GqPagesHook},
        {0xa25714,0xe0809100,GqDisplayHook},
        {0xa48ae4,0xe351000a,GqRegisteredHook},
        {0xa406a8,0xe3a04000,GqCounterOpenHook},
        {0xa40730,0xe6ff0077,GqCounterPageHook},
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

