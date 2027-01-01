// Boot-only diagnostic hooks. Recording remains gated by enabled and D1Watch.
// An unavailable observer must never disable the damage or render owner.
bool observerReady{};
bool NeighborWords() {
    return SharedAdapter::NativeWord(0xd6b064,0xebdfb984) &&
           SharedAdapter::NativeWord(0xd6aeb8,0xe5840028) &&
           SharedAdapter::NativeWord(0xd6393c,0xa12fff1e);
}
bool ObserverWords() {
    if (!NeighborWords()) return false;
    for (unsigned i=0;i<3;++i)
        if (!hooks[i].IsEnabled() || (installed[i]>>24)!=0xea ||
            !SharedAdapter::NativeWord(sites[i].address,installed[i])) return false;
    return true;
}
bool ObserversCurrent() {
    return observerReady && ObserverWords();
}
void InstallObserversAtBoot() {
    if (observerReady || !NeighborWords()) return;
    for (unsigned i=0;i<3;++i) {
        const auto& site=sites[i];
        for (auto h:SharedAdapter::inventory) if (h.site==site.address) return;
        if (hooks[i].IsEnabled() || !SharedAdapter::NativeWord(site.address,site.word)) return;
    }
    unsigned attachedCount=0;
    for (unsigned i=0;i<3;++i) {
        const auto& site=sites[i];
        if (!SharedAdapter::AttachReplay(hooks[i],site.address,site.word,reinterpret_cast<u32>(site.entry))) break;
        ++attachedCount;
        if (!Process::Read32(site.address,installed[i]) || (installed[i]>>24)!=0xea) break;
    }
    if (attachedCount==3 && ObserverWords()) {
        observerReady=true;
        return;
    }
    while (attachedCount) {
        const unsigned i=--attachedCount;
        if (hooks[i].IsEnabled()) hooks[i].Disable();
        installed[i]=0;
    }
}
