// Private CPU-only input for the existing leaf readers. No policy entry,
// pending queue, contact key, active actor or hard-coded game pointer.
namespace StockDigits {
__attribute__((noinline,noclone)) uint32_t SampleSource(unsigned part) {
    // This scratch has one writer inside the original producer lock.
    static uint32_t object[0x200/4]{}, victim[0xe2c/4]{}, state[0x4b4/4]{};
    const auto ptr=[](const void* p){return reinterpret_cast<uint32_t>(p);};
    uint32_t* src=object+0x168/4;
    const uint32_t srcAddr=ptr(src);
    src[3]=ptr(object);
    src[0x10/4]=2;
    src[0x20/4]=0;
    src[0x24/4]=0;
    src[0x28/4]=0xc2c80000;
    #include "prime_hit.inc"
    if (part==0) {
        // Stage-owned subtype 8 cannot enter the local-player lookup.
        // The native ID is a field of this private input only.
        if (!readSiegeDamage) return 0;
        object[0]=0xe4d628;
        object[0xfc/4]=0x160801;
        object[0x134/4]=0;
        object[0x138/4]=0x0303;
        src[0x34/4]=1;
        src[0x38/4]=144;
        src[0x3c/4]=0x2001;
        src[0x64/4]=0x02080000;
        src[0x68/4]=ptr(object);
        src[0x7c/4]=2;
        src[0x90/4]=ptr(victim);
        src[0x94/4]=1;
        victim[0xe28/4]=ptr(state);
        const auto c=ReadMode8Contact(srcAddr,ptr(victim),ptr(state));
        return c.identity==0x16080001 && c.point.valid && c.point.z==-100.f;
    }
    // Ordinary ranged lane, shells, phials and fixed damage only read scratch.
    uint32_t local[0x98/4]{};
    local[0]=srcAddr;
    local[5]=Caller;
    local[0x64/4]=ptr(state);
    state[0]=0x32323232;
    src[0x64/4]=0x00010000;
    src[0x30/4]=1;
    SharedAdapter::ReplayFrame f{};
    f.r[0]=f.r[5]=ptr(state)+0x4b0;
    f.r[4]=8; f.r[8]=ptr(victim);
    uint8_t kind=0;
    if (CheckDamageEntry(f,local,kind)!=SharedAdapter::DamageEntry::Eligible ||
        (readHitzone && HitZone(ptr(local),srcAddr)!=50)) return 0;
    object[0]=0xe4d158;
    object[0xfc/4]=0x0b0201;
    if (ReadExplosion(srcAddr).kind!=ExplosionKind::Shell) return 0;
    object[0]=0xe4cdd8;
    object[0xfc/4]=0x03ed01;
    if (ReadExplosion(srcAddr).kind!=ExplosionKind::ImpactPhial) return 0;
    object[0]=0xe4d628;
    object[0xfc/4]=0x160901;
    src[0x3c/4]=0x2001;
    return !readSiegeDamage || ReadExplosion(srcAddr).kind==ExplosionKind::FixedGold;
}
}
