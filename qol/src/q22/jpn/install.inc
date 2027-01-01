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
        {0xbc04cc,0xe92d00f0,GqRefreshHook},
        {0x5d3bd8,0xe3a00000,GqSelectionHook},
        {0x5fbce4,0xe3500040,GqTouchHook},
        {0x5fc284,0xe3510040,GqPadHook},
        {0x5ef47c,0xe35a0040,GqMarkHook},
        {0x5f6be8,0xe3500000,GqCounterHook},
        {0x5d4334,0xea000001,GqRemoveCountHook},
        {0x5d4468,0xe5972008,GqSelectAllHook},
        {0x5d4450,0xe3a02000,GqTransferCountHook},
        {0x5d46e4,0xeb18ddec,GqAvailableHook},
        {0x5d4884,0xeb18d084,GqDeleteHook},
        {0x5d49e4,0xeb18c3d7,GqRegisterHook},
        {0xc05830,0xe2800aca,GqPoolRoomHook},
        {0xc0526c,0xe3a04000,GqValidateHook},
        {0xc07364,0xe3a05000,GqBeginHook},
        {0xc07564,0xe28dd00c,GqCompleteHook},
        {0xa051d4,0xe5900010,GqReceiveRoomHook},
        {0xa052b0,0xe5993000,GqReceiveCheckHook},
        {0xa0532c,0xe0801080,GqReceiveHook},
        {0xa35574,0xe59a0000,GqInboxHook},
        {0xa0cfc0,0xe59a0000,GqSyncTempHook},
        {0xa0d088,0xe59a0000,GqSyncSavedHook},
        {0xa6922c,0xe5980000,GqFilterTempHook},
        {0xa69278,0xe5980000,GqFilterSavedHook},
        {0x9b1898,0xe2814cdd,GqPinnedHook},
        {0xa6401c,0xe3510000,GqChooseHook},
        {0xa21fec,0xe3540000,GqPagesHook},
        {0xa0ea40,0xe0809100,GqDisplayHook},
        {0xa31e0c,0xe351000a,GqRegisteredHook},
        {0xa29a1c,0xe3a04000,GqCounterOpenHook},
        {0xa29aa4,0xe6ff0077,GqCounterPageHook},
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

