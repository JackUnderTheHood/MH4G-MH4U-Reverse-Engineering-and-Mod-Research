// Included in the private retirement worker, under its existing state lock.
struct GlyphSource {
    u32 renderer, stamp, table, index, slot, generation, packet, fields[7], geometry;
};
GlyphSource glyphSource{};
// The integer-only trampolines use a PC-relative load for the cold predicate.
// The hot path checks the atomic again before consulting any packet fields.
std::atomic<u32> wantedGlyph asm("NativeGlyphWanted"){0};
static_assert(sizeof(wantedGlyph)==4 && alignof(decltype(wantedGlyph))>=4,"ARM word predicate");

void StartGlyphSource(unsigned slot, u32 renderer) {
    wantedGlyph.store(0, std::memory_order_release);
    glyphSource = {};
#ifdef GX_WITHDRAWN_SOURCES
    if (materialExportObserved.load(std::memory_order_relaxed)) { ++materialFallbacks; return; }
#ifdef GX_ALL_BACKING_SOURCES
    if (DamageDisplay::IsFullFrameBacking(slot)) { ++fullBackingFallbacks; return; }
#endif
    if (detachedLeasedSlots) { ++pendingLeaseFallbacks; return; }
#endif
    const u32 current = Word(DriverSlot);
    if (slot >= SlotCount || !detachedGenerations[slot] || !current || current+0xa0 != renderer ||
        !Readable(current,0x6b94)) return;
    const u32 index = Word(renderer+0x38), table = Word(renderer+0x34);
    if (index >= Word(renderer+0x3c) || index >= 4096 || !Readable(table,(index+1)*8)) return;
    glyphSource = {renderer,Word(current+0x6b90),table,index,slot,detachedGenerations[slot],0,{},0};
}

void FinishGlyphSource(bool restored) {
    auto &s = glyphSource;
    if (!restored || !s.renderer || !driver || Word(DriverSlot) != driver || driver+0xa0 != s.renderer ||
        Word(driver+0x6b90) != s.stamp || Word(s.renderer+0x34) != s.table ||
        Word(s.renderer+0x38) != s.index+1 || detachedGenerations[s.slot] != s.generation) return;
    const u32 packet = Word(s.table+8*s.index+4);
    if (!Readable(packet,sizeof(s.fields))) return;
    for (unsigned i=0; i<7; ++i) s.fields[i] = Word(packet+4*i);
    const u32 binding = s.fields[4], count = s.fields[5], first = s.fields[6];
    if ((s.fields[0] >> 24) != 0x30 || !(tracked & (1u << s.slot)) || !Readable(binding,28) ||
        !s.fields[2] || !s.fields[3] || !count || Word(binding+4) != 80) return;
    u32 physical, bytes;
    if (!WrapperExtent(Word(binding),physical,bytes) || bytes != DamageDisplay::FrameVertexBytes(s.slot) ||
        first > bytes/80 || count > bytes/80-first) return;
    const auto &a = vertices[s.slot][0], &b = vertices[s.slot][1];
    if (!((a.begin==physical && a.end==physical+bytes) || (b.begin==physical && b.end==physical+bytes))) return;
    s.packet = packet;
    wantedGlyph.store(packet,std::memory_order_release);
}

void MarkNativeGlyph(const ReplayFrame &f) {
    auto &s = glyphSource;
    const u32 backend = f.r[6];
    if (!s.packet || s.packet != f.r[5]) return;
    if (s.geometry || f.r[9] != driver || backend != driver+0x6f10 ||
        !frame.root || !frame.reset || frame.drained || frame.stamp != s.stamp ||
        Word(DriverSlot) != driver || Word(driver+0x6b90) != s.stamp ||
        detachedGenerations[s.slot] != s.generation || !Readable(s.packet,sizeof(s.fields)) ||
        std::memcmp(reinterpret_cast<const void *>(s.packet),s.fields,sizeof(s.fields)) ||
        Word(backend+0xca0) != s.fields[4] || Word(backend+0xc9c) != s.fields[3] ||
        Word(backend+0xc98) != s.fields[2]) {
        wantedGlyph.store(0,std::memory_order_release);
        s.packet = 0;
        return;
    }
    const u32 base = Word(backend+0xc04), used = Word(backend+0xc08), limit = Word(backend+0xc10);
    if (base < 0x30000000 || base >= 0x38000000 || (base & 15) || (used & 1) ||
        used > limit || limit > (0x38000000-base)/4 || limit-used < 30) {
        wantedGlyph.store(0,std::memory_order_release);
        s.packet = 0;
        return;
    }
    s.geometry = base+4*used;
}

bool LastUpperTransfer(const ReplayFrame &f, u32 backend) {
    if (!driver || Word(DriverSlot) != driver || !Readable(backend,0xcdc)) return false;
    const u32 packet = f.r[4];
    if (!Readable(packet,24) || Word(packet) != 0x0a000000 || Word(packet+12) ||
        Word(packet+16) != 112 || Word(packet+20)) return false;
    const u32 src = Word(packet+8), dst = Word(packet+4);
    if (!Readable(src,44) || !Readable(dst,52) || Word(src+24) != 0x02000100 ||
        Word(src+28) || Word(src+32) != 0x8058 || !Readable(Word(src+16),40) ||
        Word(Word(src+16)+36) != 3 || Word(dst+36) != 240 || Word(dst+40) != 400 ||
        Word(dst+48) != 0x8d62 || Word(src+40) < 0x1f000000 || Word(src+40) > 0x1f600000-256*512*4 ||
        Word(dst+24) < 0x1f000000 || Word(dst+24) > 0x1f600000-240*400*4) return false;
    const u32 depth = Word(backend+0xc00);
    if (depth > 7 || Word(driver+0x6bb4) != frame.root || Word(driver+0x6bb8) != frame.size/8 ||
        !frame.size || frame.root > UINT32_MAX-frame.size || Word(backend+8) != frame.root+frame.size) return false;
    for (u32 level=0; level<=depth; ++level) {
        const u32 cursor = Word(backend+12*level+4);
        if (cursor != Word(backend+12*level+8)) return false;
        if (level == depth && (cursor < 8 || !Readable(cursor-8,8) || Word(cursor-4) != packet)) return false;
    }
    return true;
}

enum CutResult { NoCut, CutIssued, CutContext, CutExtent, CutBusy, CutSaved, CutTail, CutUncertain };
u32 lastCutResult, cutCount;
constexpr unsigned MoveBytes = 4096;
alignas(8) u32 cutTail[MoveBytes/4];

__attribute__((noinline,optimize("O2")))
bool CompleteGlyphGroups(const u32 *p, u32 bytes) {
    const u32 *end = p+bytes/4;
    while (p != end) {
        const u32 h=p[1], first=h & 0xffff;
#ifdef GX_VERIFIED_REPLAY
        if (h == 0x00020229) {
            const unsigned groups = NativeDrawGroups(p,static_cast<unsigned>(end-p)/2);
            if (groups) { p += groups*2; continue; }
        }
#endif
        if (!(h & 0x7ff00000u)) {
            if (first >= 0x300 || first == 0x10 || (first & ~1u) == 0x23c) return false;
            p+=2;
            continue;
        }
        const u32 extra=(h >> 20) & 0x7ff, extent=2+extra+(extra&1);
        if (extent > u32(end-p)) return false;
        const u32 last=first+((h >> 31) ? extra : 0);
        if (last >= 0x300 || (first <= 0x10 && last >= 0x10) ||
            (first <= 0x23d && last >= 0x23c)) return false;
        p += extent;
    }
    return true;
}

// BE10B4 precedes the game's final cursor flush. Only the yet-uncommitted
// portion of this ordinary list moves. The real transfer seals its suffix.
CutResult SplitCurrentGlyph(const ReplayFrame &f) {
    const auto &s = glyphSource;
    if (!s.geometry || !s.packet || frame.stamp != s.stamp) return NoCut;
    const u32 slot = s.slot, bit = 1u << slot, backend = driver+0x6f10;
    if (!frame.root || !frame.reset || frame.drained || frame.submitted || Word(DriverSlot) != driver ||
        f.r[6] != backend || f.r[9] != driver || Word(driver+0x6b90) != s.stamp ||
        !s.generation || detachedGenerations[slot] != s.generation || detachedLeases[slot].generation ||
        !disposalAttached.load(std::memory_order_acquire)) return CutContext;
    if (!(tracked & bit) || CurrentMapChange() || Byte(driver+0x8a61) != 1 || DetachedIssueBlocked(slot) ||
        captureWindow.renderer || copySlots || (Word(Context+0x10) & 0xffffff00u) ||
        ((liveCopySlots|awaitingCopyGx|awaitingOwnerSlot|detachedUnknownSource|
          pendingReplacements|pendingDisposals|blocked|closed|unprovedScopes) & bit)) return CutBusy;
    DetachedBank banks[2];
    const u32 node = frame.node;
    if (!DetachedBanks(banks) || !RegistryNode(node,frame.handle) || Word(Context+0x9c) != node ||
        Word(Context+0xa0) != node || Word(node+0x24) || Word(node+0x28) || Word(node+0x34) ||
        Byte(node+0x3d)) return CutContext;
#ifdef GX_WITHDRAWN_SOURCES
    // The native consumer reads entry zero even when the count is zero.
    if (Word(backend+0xc38) || Word(backend+0xc3c) || Word(backend+0xc88)) return CutSaved;
#endif
    const u32 base = Word(node+4), capacity = Word(node+8), sealed = Word(node+20);
    const u32 port = 0x01038e18, used = Word(backend+0xc08), committed = Word(backend+0xc0c);
    if (base < 0x30000000 || base >= 0x38000000 || !capacity || capacity > 0x38000000-base ||
        (base & 15) || ((capacity|sealed|s.geometry) & 7) || sealed > capacity || Word(backend+0xc04) != base ||
        used > capacity/4 || committed > used || Word(backend+0xc10) != capacity/4 ||
        Word(port) != base+4*committed || Word(port+4) != base+capacity) return CutExtent;
    const u32 start = base+sealed, end = base+4*used;
    if (Word(port) < start || s.geometry < Word(port) || s.geometry <= start || s.geometry > end ||
        end-s.geometry > MoveBytes || capacity-4*used < 96 || !Readable(start,end-start,0x30000000)) return CutExtent;
    DamageDisplay::NativeGlyphCut cut{};
    if (!DamageDisplay::NativeGlyphCut::ReadBody(reinterpret_cast<const u32 *>(start),end-start,s.geometry-start,
            s.fields[0],s.fields[6],s.fields[5],DamageDisplay::FrameGlyphCapacity(slot),cut)) return CutTail;
    // The optional native alignment packet writes the top byte of register
    // 025E. Keep it away from the actual draw: its validated tail has already
    // cleared that byte by the time the second finalizer can insert padding.
    const u32 leading = (s.geometry & 8) ? 0 : 8;
    const u32 boundary = s.geometry+leading;
    const u32 firstEnd = boundary+24, glyphEnd = firstEnd+144;
    const u32 movedEnd = glyphEnd+cut.suffixBytes;
    const u32 finalEnd = movedEnd+(cut.suffixBytes ? ((movedEnd & 8) ? 24 : 32) : 0);
    const u32 table = Word(node+0x18), ordinal = Word(node+0x20);
    if (ordinal > Limit-4 || ordinal+4 > Word(node+0x1c) || !Readable(table,28*(ordinal+4)) ||
        finalEnd > base+capacity || !DetachedRoomUnreferenced(banks,s.geometry,finalEnd)) return CutBusy;
    for (unsigned j=0; j<28; ++j) if (Word(table+28*ordinal+4*j)) return CutBusy;
    u32 charged = finalEnd-start;
    for (unsigned i=0; i<ordinal; ++i) {
        if (Word(table+28*i) != 1) continue;
        const u32 size = Word(table+28*i+8);
        if (charged > ListDecodeBudget || size > ListDecodeBudget-charged) return CutExtent;
        charged += size;
    }
    if (charged > ListDecodeBudget) return CutExtent;
    if (!DetachedSavedBankClear(slot,banks)) return CutSaved;
    const u32 bytes = end-s.geometry;
    std::memcpy(cutTail,reinterpret_cast<const void *>(s.geometry),bytes);
    if (!CompleteGlyphGroups(reinterpret_cast<const u32 *>(start),s.geometry-start) ||
        !CompleteGlyphGroups(cutTail+cut.drawBytes/4,cut.suffixBytes) ||
        std::memcmp(cutTail,reinterpret_cast<const void *>(s.geometry),bytes) ||
        Word(port) != base+4*committed || Word(backend+0xc08) != used || Word(node+0x20) != ordinal ||
        Word(driver+0x6b90) != s.stamp) return CutTail;
    auto &lease = detachedLeases[slot];
    lease.generation = s.generation;
    detachedLeasedSlots |= bit;
    lease.original = {s.stamp,node,ordinal+1,firstEnd,144};
    std::memcpy(lease.banks,banks,sizeof(banks));
    const auto advance = reinterpret_cast<void(*)(u32)>(0xd638f0);
    const auto seal = reinterpret_cast<void(*)()>(0xd63a80);
    const auto copy = reinterpret_cast<void(*)(const u32 *,u32,u32)>(0xd61e7c);
    advance(boundary-Word(port));
    seal();
    copy(cutTail+leading/4,cut.drawBytes-leading,1);
    seal();
    if (cut.suffixBytes) copy(cutTail+cut.drawBytes/4,cut.suffixBytes,1);
    reinterpret_cast<void(*)(u32,u32)>(0xbdc480)(driver,backend);
    const u32 rec = table+28*ordinal;
    if (Word(port) != movedEnd || Word(backend+0xc04) != base || Word(backend+0xc08) != (movedEnd-base)/4 ||
        Word(backend+0xc0c) != (movedEnd-base)/4 || Word(node+0x20) != ordinal+2 ||
        Word(rec) != 1 || Word(rec+4) != start || Word(rec+8) != firstEnd-start || Word(rec+12) ||
        Word(rec+28) != 1 || Word(rec+32) != firstEnd || Word(rec+36) != 144 || Word(rec+40) ||
        std::memcmp(cutTail+leading/4,reinterpret_cast<const void *>(firstEnd),cut.drawBytes-leading) ||
        (cut.suffixBytes && std::memcmp(cutTail+cut.drawBytes/4,reinterpret_cast<const void *>(glyphEnd),cut.suffixBytes)) ||
        !SameDetachedBanks(lease)) {
        lease.unresolved = true;
        return CutUncertain;
    }
    lease.digest = Digest(firstEnd,144);
    ++cutCount;
    return CutIssued;
}
