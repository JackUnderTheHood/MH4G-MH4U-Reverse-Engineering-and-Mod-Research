// Included by the version-pinned retirement worker. All calls hold its stateLock.
// The stamp is an observation. The claim generation belongs to this plugin.
struct DetachedBank { u32 handle, node, table; };
struct DetachedLease {
    u32 generation, digest;
    DetachedBank banks[2];
    Reference original, last;
    bool completed, unresolved;
};
u32 detachedGenerations[SlotCount]{};
DetachedLease detachedLeases[SlotCount]{};
#ifdef GX_WITHDRAWN_SOURCES
u32 savedWithdrawalSlots, savedClaimHolds;
std::atomic<u32> materialExportObserved{0};
u32 unsafeMaterialSpans;
u32 materialFallbacks, pendingLeaseFallbacks;
#ifdef GX_ALL_BACKING_SOURCES
DetachedBank mixedSourceBanks[SlotCount][2]{};
u32 mixedSourceBound, mixedBankDrift, fullBackingFallbacks;

u32 PermanentSourceHolds() { return unsafeMaterialSpans | mixedBankDrift; }
#endif
#else
struct SavedDenial { u32 address, encoded, entries, index; };
SavedDenial savedDenials[SlotCount]{};
u32 deniedSavedSlots;
#endif
struct DetachedOwner { u32 address, oldObject, expected, slots; };
DetachedOwner detachedOwners[CacheObjectLimit]{};

void CheckDetachedReplayOwner(const CacheObjectTrace &object, u32 cache, u32 caller, const u32 *stack) {
    if (object.cache != cache || !object.id) return;
    const u64 owner = caller == OuterReplayReturn ? u64(stack[1]) + 0x18c :
                      caller == 0xacfd9c ? u64(stack[2]) + 0x1c : 0;
    if (owner != object.ownerSlot || !Readable(object.ownerSlot,4) || Word(object.ownerSlot) != cache)
        detachedUnknownSource |= object.slots & detachedLeasedSlots;
}

void RecordDetachedOwnerReturn(const DeferredCopy &copy) {
    const auto &trace = copy.trace;
    const u32 watched = trace.slots & detachedLeasedSlots;
    if (!watched) return;
    for (unsigned i=0; i<SlotCount; ++i) {
        const u32 bit = 1u << i;
        if (!(watched & bit)) continue;
        // The direct caller clears this slot immediately after its observed
        // return. The deferred route must have already published a replacement.
        u32 expected = 0;
        if (trace.path != DirectRelease) {
            const auto &change = replacements[i];
            if (trace.path != DeferredRelease || copyHolds[i].cache != trace.cache ||
                copyHolds[i].ownerSlot != trace.ownerSlot || !change.stamp || !change.cache ||
                change.cache == trace.cache || u32(change.stamp-trace.created) >= 0x80000000u) {
                detachedUnknownSource |= bit;
                continue;
            }
            expected = change.cache;
        }
        DetachedOwner *empty = nullptr;
        for (auto &owner : detachedOwners) {
            if (owner.slots && owner.address == trace.ownerSlot && owner.oldObject == trace.cache &&
                owner.expected == expected) { empty = &owner; break; }
            if (!owner.slots && !empty) empty = &owner;
        }
        if (!empty) { detachedUnknownSource |= bit; continue; }
        *empty = {trace.ownerSlot,trace.cache,expected,empty->slots | bit};
    }
}

bool DetachedOwnersClear(u32 bit) {
    for (const auto &owner : detachedOwners) {
        if (!(owner.slots & bit)) continue;
        if (!Readable(owner.address,4) || Word(owner.address) != owner.expected || owner.expected == owner.oldObject)
            return false;
    }
    return true;
}
#ifdef GX_WITHDRAWN_SOURCES
#ifdef GX_PAIRED_MATERIAL_SOURCES
bool DetachedBanks(DetachedBank (&out)[2]);
bool SameDetachedBanks(const DetachedBank (&expected)[2]);

#ifdef GX_OBSERVED_EMPTY_ADMISSION
struct SettledAdmission {
    u32 serial, stamp, node, count;
    DetachedBank banks[2];
};
SettledAdmission settledAdmission{};
std::atomic<u32> admissionSerial{0};
#include "gx_completion.inc"

void RecordEmptyAdmission(const ReplayFrame &f, u32 serial) {
    const auto &r = f.r;
    if (!serial || !driver || Word(DriverSlot) != driver || r[4] != driver || r[1] != Context ||
        r[2] != 1 || (f.lr != 0xbdc760 && f.lr != 0xbde964) ||
        Word(Context+0x9c) != r[0] || Word(Context+0xa0) != r[0] ||
        (Word(Context+0x10) & 0xffffff00u) != 0x00010000u) return;
    SettledAdmission seen{};
    if (!DetachedBanks(seen.banks) || (r[0] != seen.banks[0].node && r[0] != seen.banks[1].node) ||
        r[12] > Limit || Word(r[0]+0x20) != r[12] || Word(r[0]+0x24) != r[12] ||
        Word(r[0]+0x28) != r[12]) return;
    seen.serial = serial;
    seen.stamp = Word(driver+0x6b90);
    seen.node = r[0];
    seen.count = r[12];
    settledAdmission = seen;
    ++emptyMarkerReceipts;
}
#endif

bool RetirementContextQuiet(u8 capture = 0) {
    const u32 expected = u32(capture) << 24;
    const u32 flags = Word(Context+0x10) & 0xffffff00u;
    if (flags == expected) return true;
#ifdef GX_OBSERVED_EMPTY_ADMISSION
    const auto &seen = settledAdmission;
    // The observed empty decision or terminal display transfer left this marker. A later admission revokes it.
    return flags == (expected | 0x00010000u) && seen.serial &&
           seen.serial == admissionSerial.load(std::memory_order_acquire) &&
           driver && Word(DriverSlot) == driver && Word(driver+0x6b90)-seen.stamp <= 1 &&
           Word(Context+0xa0) == seen.node &&
           SameDetachedBanks(seen.banks) && Word(seen.node+0x20) == seen.count &&
           Word(seen.node+0x24) == seen.count && Word(seen.node+0x28) == seen.count &&
           (Word(Context+0x10) & 0xffffff00u) == flags &&
           seen.serial == admissionSerial.load(std::memory_order_acquire);
#else
    return false;
#endif
}

struct MaterialPublication {
    u32 stack, resource, recipient, slots;
    u32 stamp, previous, active, handle, scratch, base, output, bytes, receipt;
    DetachedBank banks[2];
};
MaterialPublication materialPublications[4]{};
u32 materialOpen, materialIsolated, materialOpaque;
bool materialUnmatched;

void HoldMaterialSources(u32 slots) {
    materialExportObserved.store(1, std::memory_order_release);
    if (slots & ~unsafeMaterialSpans) {
        unsafeMaterialSpans |= slots;
        UpdateWatch();
    }
}

void TouchMaterialPublications(u32 slots = 0) {
    if (materialUnmatched) HoldMaterialSources(slots);
    if (!materialOpen) return;
    for (auto &publication : materialPublications) {
        if (!publication.stack) continue;
        publication.slots |= slots;
        publication.previous = 0;
    }
}

bool MaterialRendererQuiet(u32 stamp, u8 capture) {
    return driver && Word(DriverSlot) == driver && Word(driver+0x6b90) == stamp &&
           !frame.root && !glyphCall && !copySlots && !captureWindow.renderer &&
           !Byte(driver+0x8a61) && !Word(driver+0x6bf4) &&
           RetirementContextQuiet(capture);
}

bool SeparateMaterialRange(u32 begin, u32 bytes, u32 other, u64 size) {
    return !size || u64(begin)+bytes <= other || u64(other)+size <= begin;
}

bool SeparateMaterialStorage(const MaterialPublication &publication, u32 address, u32 bytes) {
    if ((address & 15) || !Readable(address,bytes)) return false;
    for (const auto &bank : publication.banks) {
        if (!SeparateMaterialRange(address,bytes,Word(bank.node+4),Word(bank.node+8)) ||
            !SeparateMaterialRange(address,bytes,bank.table,28*u64(Word(bank.node+0x1c)))) return false;
    }
    for (unsigned i = 0; i < SlotCount; ++i) {
        if (!(tracked & (1u << i))) continue;
        for (const auto &span : vertices[i])
            if (!SeparateMaterialRange(address,bytes,span.begin-mapDelta,span.end-span.begin) ||
                !SeparateMaterialRange(address,bytes,span.begin,span.end-span.begin)) return false;
    }
    return true;
}

// Only for the isolated native producer below. Cached bytes alone cannot qualify a source.
bool RegisterOnlyMaterial(u32 source, u32 bytes) {
    if (!bytes || bytes > 4096 || (bytes & 7)) return false;
    for (u32 offset = 0; offset < bytes;) {
        const u32 header = Word(source+offset+4), first = header & 0xffff;
        const u32 extra = (header >> 20) & 255, last = first + (header >> 31 ? extra : 0);
        const u32 extent = (2+extra+(extra&1))*4;
        if ((header & 0x70000000u) || extent > bytes-offset || last >= 0x300 ||
            (first <= 0x23d && last >= 0x200)) return false;
        offset += extent;
    }
    return true;
}

#include "material_lifetime.inc"

void DetachedMaterial(Point point, const ReplayFrame &f) {
    constexpr u32 ScratchBytes = 0x40000, ScratchRecords = 16, Cursor = 0x01038e18;
    const u32 stack = reinterpret_cast<u32>(&f+1), resource = f.r[7], recipient = f.r[5];
    const u32 slots = tracked | detachedLeasedSlots;
    MaterialPublication *match = nullptr, *empty = nullptr;
    for (auto &publication : materialPublications) {
        if (!publication.stack && !empty) empty = &publication;
        if (publication.stack == stack && publication.resource == resource && publication.recipient == recipient)
            match = &publication;
    }
    if (point == MaterialBegin) {
        const bool alone = !materialOpen && !materialUnmatched;
        TouchMaterialPublications(slots);
        if (!empty || match) {
            materialUnmatched = true;
            ++materialOpaque;
            HoldMaterialSources(slots);
            return;
        }
        ++materialOpen;
        *empty = {};
        empty->stack = stack;
        empty->resource = resource;
        empty->recipient = recipient;
        empty->slots = slots;
        if (!alone || !slots || !Readable(resource,0x18) || !Readable(recipient,0x10) || !driver) return;
        empty->stamp = Word(driver+0x6b90);
        if (!MaterialRendererQuiet(empty->stamp,0) || !BothGxNodesIdle(empty->stamp) ||
            !DetachedBanks(empty->banks)) return;
        empty->previous = Word(Context+0x9c);
        empty->active = Word(Context+0xa0);
        const u32 output = Word(resource+0x10), bytes = Word(resource+0x14);
        if (output || bytes) {
            empty->output = output;
            empty->bytes = bytes;
            if (!output || !bytes || !EnterMaterialRepublish(*empty,f)) empty->previous = 0;
        }
        return;
    }
    if (!match) {
        if (point != MaterialEnd) materialUnmatched = true;
        TouchMaterialPublications(slots);
        ++materialOpaque;
        HoldMaterialSources(slots);
        return;
    }
    auto &p = *match;
    if (point == MaterialEnd) {
        const bool isolated = p.previous && p.output && materialOpen == 1 && !materialUnmatched &&
            MaterialRendererQuiet(p.stamp,0) && SameDetachedBanks(p.banks) && BothGxNodesIdle(p.stamp) &&
            Word(Context+0x9c) == p.previous && Word(Context+0xa0) == p.active &&
            Readable(resource,0x18) && Readable(recipient,0x10) &&
            Word(resource+0x10) == p.output && Word(resource+0x14) == p.bytes &&
            Word(recipient+8) == p.output && Word(recipient+12) == p.bytes &&
            (p.receipt ? p.receipt <= materialReceiptCount && MatchesMaterial(p,f,materialReceipts[p.receipt-1]) :
             p.handle && !LookupNode(p.handle) && Readable(p.output,p.bytes) && RegisterOnlyMaterial(p.output,p.bytes));
        if (isolated) {
            ++materialIsolated;
            if (p.receipt) ++materialRepublished;
            else RememberMaterial(p,f);
        } else {
            ++materialOpaque;
            HoldMaterialSources(p.slots | slots);
        }
        p = {};
        --materialOpen;
        return;
    }
    if (!p.previous) return;
    if (p.receipt) { p.previous = 0; return; }
    const auto reject = [&]() { p.previous = 0; };
    if (!Readable(stack,36) || !SameDetachedBanks(p.banks) || Word(Context+0xa0) != p.active ||
        Word(stack+0x10) != Word(p.previous)) return reject();
    const u32 handle = Word(stack+0x14), node = LookupNode(handle);
    const u32 base = node ? Word(node+4) : 0;
    if (!node || node == p.banks[0].node || node == p.banks[1].node ||
        Word(node+8) != ScratchBytes || Word(node+0x18) != base+ScratchBytes ||
        Word(node+0x1c) != ScratchRecords || (Word(node+0x20) | Word(node+0x24) | Word(node+0x28)) ||
        !SeparateMaterialStorage(p,base,ScratchBytes+28*ScratchRecords)) return reject();
    if (point == MaterialCapture) {
        if (p.scratch || !MaterialRendererQuiet(p.stamp,1) || Word(Context+0x9c) != node ||
            (Word(Context+0x168) | Word(Context+0x16c) | Word(node+0xc)) ||
            Word(Cursor) != base || Word(Cursor+4) != base+ScratchBytes) return reject();
        p.handle = handle;
        p.scratch = node;
        p.base = base;
        return;
    }
    const u32 output = f.r[0], bytes = f.r[2], captured = Word(node+0xc);
    if (p.output || !p.scratch || p.handle != handle || p.scratch != node || p.base != base ||
        !MaterialRendererQuiet(p.stamp,0) || Word(Context+0x9c) != p.previous ||
        (Word(stack+24) | Word(stack+28) | Word(stack+32)) || Word(stack+4) != base ||
        captured > ScratchBytes || bytes > captured || Word(stack) != bytes ||
        !Readable(resource,0x18) || Word(resource+0x10) != output || Word(resource+0x14) != bytes ||
        !SeparateMaterialStorage(p,output,bytes) || !SeparateMaterialRange(output,bytes,base,ScratchBytes+28*ScratchRecords) ||
        !RegisterOnlyMaterial(base,bytes)) return reject();
    p.output = output;
    p.bytes = bytes;
}

bool DetachedMaterialRetains(u32 bit) {
    return materialOpen || materialUnmatched || (unsafeMaterialSpans & bit);
}

void WakeSourceBackings(u32 slots) {
    savedWithdrawalSlots |= slots;
    wakingSources |= slots;
}
#else
void DetachedMaterial(Point, const ReplayFrame &) {
    // Native recipients can outlive publication. Bytes and pointer identity cannot release them.
#ifdef GX_ALL_BACKING_SOURCES
    const u32 potential = tracked | detachedLeasedSlots;
    if (potential & ~unsafeMaterialSpans) {
        unsafeMaterialSpans |= potential;
        UpdateWatch();
    }
#else
    unsafeMaterialSpans |= detachedLeasedSlots;
#endif
    materialExportObserved.store(1, std::memory_order_release);
}

bool DetachedMaterialRetains(u32 bit) { return (unsafeMaterialSpans & bit) != 0; }
#endif

bool DetachedIssueBlocked(unsigned slot) {
#ifdef GX_ALL_BACKING_SOURCES
    if (DamageDisplay::IsFullFrameBacking(slot)) return true;
#else
    (void)slot;
#endif
    // A single unresolved detached backing leaves the other five on the ordinary path.
#ifdef GX_PAIRED_MATERIAL_SOURCES
    if (DetachedMaterialRetains(1u << slot)) return true;
#endif
    return materialExportObserved.load(std::memory_order_relaxed) || detachedLeasedSlots;
}
#else
struct MaterialExport {
    u32 slots, resource, material, existing, bytes, stack;
};
MaterialExport materialExport{};
u32 materialDepth;
u32 unsafeMaterialSpans;
constexpr u32 ParkedMaterialBytes = 1536; // Holds the largest current filtered-material fixture (1296 bytes).
struct ParkedMaterial { u32 slots, bytes; alignas(8) u32 data[ParkedMaterialBytes/4]; };
ParkedMaterial parkedMaterials[4]{};
u32 parkedMaterialSlots;

// Material export may concatenate native lists. Walk full PICA extents even
// across terminal markers. Only draw-free, loader-independent writes qualify.
bool DetachedNeutralMaterial(u32 start, u32 bytes) {
    if (!bytes || bytes > NativeListBytes || ((start | bytes) & 7) ||
        !Readable(start, bytes, 0x07000000)) return false;
    const u32 end = start+bytes;
    for (u32 p = start; p < end;) {
        const u32 header = Word(p+4), first = header & 0xffff, extra = (header >> 20) & 0x7ff;
        const u32 length = (2+extra+(extra&1))*4, last = first + (header >> 31 ? extra : 0);
        if (length > end-p || last >= 0x300 || (first <= 0x23d && last >= 0x200)) return false;
        p += length;
    }
    return true;
}

u32 MaterialHazards(u32 address, u32 bytes, u32 mask) {
    if (DetachedNeutralMaterial(address,bytes)) return 0;
#ifdef GX_VERIFIED_REPLAY
    // A cached material can install a binding for a draw in a later list.
    // No reset at that later consumer has been established.
    return mask;
#else
    if (bytes < 16 || bytes > NativeListBytes || ((address | bytes) & 7) ||
        !Readable(address,bytes,0x07000000)) return mask;
    u32 unsafe = mask;
    for (unsigned i=0; i<SlotCount; ++i) {
        if (!(mask & (1u << i))) continue;
        const auto &a = vertices[i][0], &b = vertices[i][1];
        DetachedBounds bounds{a.begin < b.begin ? a.begin : b.begin, a.end > b.end ? a.end : b.end,
                              0,0,0,0,0,0};
        if (CheckDetachedBackground(&bounds,reinterpret_cast<const u32 *>(address),bytes,0)) unsafe &= ~(1u<<i);
    }
    return unsafe;
#endif
}

// A new publication while parked is an event, not a reason to start scanning
// GX every frame. Keep bounded private bytes, never a pointer to a freed object.
void SaveParkedMaterial(u32 address, u32 bytes, u32 slots) {
    if (!slots) return;
    if (!bytes || bytes > ParkedMaterialBytes || ((address | bytes) & 7) || !Readable(address,bytes)) {
        unsafeMaterialSpans |= slots;
        return;
    }
    const auto *data = reinterpret_cast<const u32 *>(address);
    ParkedMaterial *available = nullptr;
    for (auto &copy : parkedMaterials) {
        if (copy.slots && copy.bytes == bytes && !std::memcmp(copy.data,data,bytes)) {
            copy.slots |= slots;
            parkedMaterialSlots |= slots;
            return;
        }
        if (!copy.slots && !available) available = &copy;
    }
    if (!available) { unsafeMaterialSpans |= slots; return; }
    std::memcpy(available->data,data,bytes);
    if (std::memcmp(available->data,data,bytes)) { unsafeMaterialSpans |= slots; return; }
    available->bytes = bytes;
    available->slots = slots;
    parkedMaterialSlots |= slots;
}

void CheckParkedMaterials() {
    if (!parkedMaterialSlots) return;
    for (auto &copy : parkedMaterials) {
        if (copy.slots) {
            unsafeMaterialSpans |= MaterialHazards(reinterpret_cast<u32>(copy.data),copy.bytes,copy.slots);
            copy.slots = 0;
        }
    }
    parkedMaterialSlots = 0;
}

void DetachedMaterial(Point point, const ReplayFrame &f) {
    const u32 sp = reinterpret_cast<u32>(&f+1);
    if (point == MaterialBegin) {
        if (materialDepth) {
            unsafeMaterialSpans |= tracked | materialExport.slots;
            if (materialDepth != UINT32_MAX) ++materialDepth;
            return;
        }
        materialDepth = 1;
        materialExport = {tracked, f.r[7], f.r[5], 0, 0, sp};
        if (!tracked) return;
        if (!Readable(f.r[7],0x18) || !Readable(f.r[5],0x10)) { unsafeMaterialSpans |= tracked; return; }
        materialExport.existing = Word(f.r[7]+0x10);
        materialExport.bytes = Word(f.r[7]+0x14);
        return;
    }
    if (materialDepth != 1) {
        unsafeMaterialSpans |= tracked | materialExport.slots;
        if (materialDepth && materialDepth != UINT32_MAX) --materialDepth;
        return;
    }
    const auto prior = materialExport;
    materialExport = {};
    materialDepth = 0;
    if (!tracked) return;
    if (prior.stack != sp || prior.resource != f.r[7] || prior.material != f.r[5] ||
        !Readable(prior.resource,0x18) || !Readable(prior.material,0x10)) {
        unsafeMaterialSpans |= tracked;
        return;
    }
    // Both the freshly allocated and already-built material paths publish
    // this pointer/length pair. The latter never visits the native memcpy.
    const u32 data = Word(prior.resource+0x10), bytes = Word(prior.resource+0x14);
    if (data != Word(prior.material+8) || bytes != Word(prior.material+12) ||
        (prior.existing && (data != prior.existing || bytes != prior.bytes))) {
        unsafeMaterialSpans |= tracked;
        return;
    }
    unsafeMaterialSpans |= tracked & ~prior.slots;
    SaveParkedMaterial(data,bytes,tracked & idleBackings & ~unsafeMaterialSpans);
    const u32 active = prior.slots & tracked & ~idleBackings & ~unsafeMaterialSpans;
    if (active) unsafeMaterialSpans |= MaterialHazards(data,bytes,active);
}

bool DetachedMaterialRetains(u32 bit) {
    return materialDepth || ((unsafeMaterialSpans | parkedMaterialSlots) & bit);
}

bool DetachedIssueBlocked(unsigned slot) { return DetachedMaterialRetains(1u << slot); }
#endif

bool DetachedBanks(DetachedBank (&out)[2]) {
    if (!driver || Word(DriverSlot) != driver) return false;
    for (unsigned i = 0; i < 2; ++i) {
        const u32 handle = Word(driver + 0x8a64 + i * 4), node = LookupNode(handle);
        if (!node || Word(node) != handle || Word(node + 0x2c) != 0x300) return false;
        const u32 table = Word(node + 0x18), capacity = Word(node + 0x1c);
        if (!capacity || !Readable(table, (capacity < Limit ? capacity : Limit) * 28)) return false;
        out[i] = {handle, node, table};
    }
    return out[0].node != out[1].node && out[0].table != out[1].table;
}

bool SameReference(const Reference &a, const Reference &b) {
    return a.stamp == b.stamp && a.node == b.node && a.ordinal == b.ordinal &&
           a.address == b.address && a.bytes == b.bytes;
}

bool SameDetachedBanks(const DetachedBank (&expected)[2]) {
    DetachedBank banks[2];
    return DetachedBanks(banks) && !std::memcmp(expected, banks, sizeof(banks));
}

bool SameDetachedBanks(const DetachedLease &lease) {
    return SameDetachedBanks(lease.banks);
}
#ifdef GX_ALL_BACKING_SOURCES
bool CheckMixedSourceBanks(unsigned slot) {
    const u32 bit = 1u << slot;
    if (!(mixedSourceBound & bit) || (mixedBankDrift & bit)) return false;
    if (SameDetachedBanks(mixedSourceBanks[slot])) return true;
    mixedBankDrift |= bit;
    savedWithdrawalSlots |= bit;
    UpdateWatch();
    return false;
}
#endif
#ifdef GX_WITHDRAWN_SOURCES
void ObserveDetachedBankReset(u32 slots, u32 stamp) {
#ifdef GX_PAIRED_MATERIAL_SOURCES
    slots &= ~wakingSources;
#endif
    const u32 pending = savedWithdrawalSlots & slots;
    if (!pending) return;
    for (unsigned i = 0; i < SlotCount; ++i) {
        const u32 bit = 1u << i;
        if (!(pending & bit)) continue;
        const auto &lease = detachedLeases[i];
#ifdef GX_ALL_BACKING_SOURCES
        if (!lease.generation) {
            const auto &last = lastReference[i];
            const u32 age = stamp - last.stamp;
            if (last.node && age && age < 0x80000000u && CheckMixedSourceBanks(i)) savedWithdrawalSlots &= ~bit;
            continue;
        }
#endif
        const u32 age = stamp - lease.last.stamp;
        if (lease.completed && !lease.unresolved && lease.generation == detachedGenerations[i] &&
            age && age < 0x80000000u && SameDetachedBanks(lease))
            savedWithdrawalSlots &= ~bit;
    }
}
#endif

bool DetachedRoomUnreferenced(const DetachedBank (&banks)[2], u32 start, u32 end) {
    const auto disjoint = [&](u32 address, u32 bytes) {
        return address && bytes && address <= UINT32_MAX-bytes && (address >= end || address+bytes <= start);
    };
    for (const auto &bank : banks) {
        const u32 node = bank.node, built = Word(node+0x20), sent = Word(node+0x24), ack = Word(node+0x28);
        if (built > Limit || built > Word(node+0x1c) || ack > sent || sent > built) return false;
        for (u32 i = ack; i < built; ++i) {
            const u32 rec = bank.table + i*28, kind = Word(rec);
            if (kind == 1) {
                if (!disjoint(Word(rec+4), Word(rec+8))) return false;
            } else if (kind != 3 || Word(rec+4) < 0x1f000000 || Word(rec+4) >= 0x1f600000 ||
                       Word(rec+8) < 0x1f000000 || Word(rec+8) >= 0x1f600000) return false;
        }
        if (Word(node+0x20) != built || Word(node+0x24) != sent || Word(node+0x28) != ack) return false;
    }
    const u32 bank = driver + 0x6f10 + 0xc38;
    u32 snapshot[21];
    for (unsigned i = 0; i < 21; ++i) snapshot[i] = Word(bank+4*i);
    const u32 count = snapshot[20];
    if (count > 10) return false;
    for (unsigned i = 0; i < (count ? count : 1); ++i) {
        const u32 address = snapshot[2*i], encoded = snapshot[2*i+1];
        if (!count && !address && !encoded) continue;
        if (!disjoint(address, encoded & 0x3fffffffu)) return false;
    }
    for (unsigned i = 0; i < 21; ++i) if (snapshot[i] != Word(bank+4*i)) return false;
    return true;
}

bool DetachedPublished(const Operation &op, const u32 *queue) {
    return queue[0] == 0x01000101 && queue[1] == op.fields[1] && queue[2] == op.fields[2] &&
           !(queue[3] | queue[4] | queue[5] | queue[6] | queue[7]);
}

void DetachedAck(unsigned slot, const Operation &op, const Reference &use) {
    auto &lease = detachedLeases[slot];
#ifdef GX_ALL_BACKING_SOURCES
    if (!lease.generation) {
        const u32 bit = 1u << slot;
        savedWithdrawalSlots |= bit;
        if (!(mixedSourceBound & bit)) {
            if (DetachedBanks(mixedSourceBanks[slot])) mixedSourceBound |= bit;
            else mixedBankDrift |= bit;
        } else CheckMixedSourceBanks(slot);
        return;
    }
#endif
    if (!lease.generation || lease.unresolved) return;
    if (lease.generation != detachedGenerations[slot] || !SameDetachedBanks(lease)) {
        lease.unresolved = true;
        return;
    }
    if (!lease.completed) {
        if (SameReference(use, lease.original)) {
            if (op.fields[0] != 1 || op.fields[3] || op.fields[4] || op.fields[5] || op.fields[6] ||
                !GlyphFingerprintMatches(use.ordinal, lease.digest)) lease.unresolved = true;
            else lease.completed = true;
        } else if (use.stamp != lease.original.stamp || use.node != lease.original.node ||
                   use.ordinal >= lease.original.ordinal) {
            lease.unresolved = true;
        }
    } else if (u32(use.stamp - lease.last.stamp) >= 0x80000000u ||
               (use.stamp == lease.last.stamp &&
                (use.node != lease.last.node || use.ordinal <= lease.last.ordinal))) {
        lease.unresolved = true;
    }
    if (lease.completed && !lease.unresolved) {
        lease.last = use;
#ifdef GX_WITHDRAWN_SOURCES
        // Even a later reference on the peer node requires a subsequent native reset.
        savedWithdrawalSlots |= 1u << slot;
#endif
    }
}

// A nonempty saved list may start halfway through a material setup. Starting
// with unknown input here prevents the previous submission from certifying it.
#ifdef GX_VERIFIED_REPLAY
u32 cutAttempts, cutSavedRefusals;
#ifndef GX_WITHDRAWN_SOURCES
u32 selfContainedReads, selfContainedHeld;
u32 identicalSavedRechecks, changedSavedRechecks, savedStateExportHolds;
// One immutable negative vertex-reference proof, restricted to one registered
// generation. Admission uses savedSource for unrelated work between Claims.
constexpr u32 RetainedProofBytes = 96*1024;
struct RetainedProof {
    u32 address, bytes, slot, generation, digest;
    Span spans[2];
    alignas(8) u32 copy[RetainedProofBytes/4];
};
RetainedProof retainedProof{};
bool CompleteGlyphGroups(const u32 *p, u32 bytes);

// Only select this path when the saved bytes themselves begin with the
// native 11-secondary-loader initializer. Never borrow an earlier GX entry.
bool NativeSavedInitializer(const u32 *p, u32 bytes) {
    if (bytes < 11*16+8) return false;
    for (unsigned i=0; i<11; ++i, p+=4)
        if (p[1] != 0x802f0206u+3*i || p[0] || p[2] || p[3]) return false;
    return true;
}

bool SelfContainedSaved(unsigned slot, u32 bytes, const DetachedBounds &bounds) {
    static Register replayRegs[0x2b]; // The retirement lock owns both scratch areas.
    if (!bounds.begin || bounds.end <= bounds.begin || !NativeSavedInitializer(savedSource,bytes) ||
        !CompleteGlyphGroups(savedSource,bytes-8)) return false;
    std::memset(replayRegs,0,sizeof(replayRegs));
    ListScan scan;
    scan.watchedBegin = bounds.begin;
    scan.watchedEnd = bounds.end;
    u32 references = 0;
    return ReadList(reinterpret_cast<u32>(savedSource),bytes,replayRegs,1u<<slot,0,references,scan) &&
           !references && !scan.uncertain;
}
#endif
#endif
bool DetachedSavedBankClear(unsigned slot, const DetachedBank (&banks)[2]) {
    const u32 saved = driver + 0x6f10 + 0xc38;
#ifdef GX_WITHDRAWN_SOURCES
    (void)banks;
    const u32 bit = 1u << slot;
    for (unsigned i = 0; i < 21; ++i) {
        if (Word(saved + 4*i)) {
#ifdef GX_ALL_BACKING_SOURCES
            if (referenced & bit) {
#else
            if (detachedLeasedSlots & bit) {
#endif
                savedWithdrawalSlots |= bit;
                ++savedClaimHolds;
            }
            return false;
        }
    }
    return !(savedWithdrawalSlots & bit);
#else
    u32 snapshot[21];
    for (unsigned i = 0; i < 21; ++i) snapshot[i] = Word(saved + 4*i);
    const u32 count = snapshot[20], bit = 1u << slot;
    if (count > 10) return false;
    const u32 entries = count ? count : 1;
    u32 charged = 0;
    for (unsigned i = 0; i < entries; ++i) {
        const u32 address = snapshot[2*i], encoded = snapshot[2*i+1], bytes = encoded & 0x3fffffffu;
        if (!address && !encoded && !count) continue;
        if (bytes < 16 || bytes > NativeListBytes || ((address | bytes) & 7) ||
            charged > ListDecodeBudget - bytes || !Readable(address, bytes, 0x30000000)) return false;
        charged += bytes;
        bool contained = false;
        for (const auto &bank : banks) {
            const u32 base = Word(bank.node+4), capacity = Word(bank.node+8);
            if (base >= 0x30000000 && base <= 0x38000000 && capacity <= 0x38000000-base &&
                address >= base && address-base <= capacity && bytes <= capacity-(address-base)) contained = true;
        }
        if (!contained) return false;
        const auto &denied = savedDenials[slot];
        if ((deniedSavedSlots & bit) && denied.address == address && denied.encoded == encoded &&
            denied.entries == count && denied.index == i) return false;
#ifdef GX_VERIFIED_REPLAY
        auto &proof = retainedProof;
        if (proof.address == address && proof.bytes == bytes && proof.slot == slot &&
            proof.generation == detachedGenerations[slot] &&
            !std::memcmp(proof.spans,vertices[slot],sizeof(proof.spans))) {
            u32 current;
            if (MatchSavedSuffix(proof.copy,address,bytes,current) && current == proof.digest) {
                ++identicalSavedRechecks;
                continue; // The complete saved-descriptor inventory is still reread below.
            }
            proof.address = 0;
            ++changedSavedRechecks;
        }
#endif
        // The admission scratch is exclusive to this lock. Decode its immutable
        // copy and compare every word with the current source before accepting.
#ifndef GX_EARLY_SAVED_DENIAL
        const u32 hash = SnapshotSavedSource(address,bytes);
#endif
        DetachedBounds bounds{vertices[slot][0].begin, vertices[slot][0].end, 0, 0, 0, 0, 0, 0};
        if (vertices[slot][1].begin < bounds.begin) bounds.begin = vertices[slot][1].begin;
        if (vertices[slot][1].end > bounds.end) bounds.end = vertices[slot][1].end;
#ifdef GX_EARLY_SAVED_DENIAL
        u32 hash = 0;
        bool rejected = false;
#ifdef GX_VERIFIED_REPLAY
        bool initialized = false;
#endif
        if (bytes > DetachedPrefixBytes + 8) {
            PreservePublicationDigests();
            std::memcpy(savedSource,reinterpret_cast<const void *>(address),DetachedPrefixBytes);
#ifdef GX_VERIFIED_REPLAY
            initialized = NativeSavedInitializer(savedSource,DetachedPrefixBytes);
            if (!initialized)
#endif
            rejected = RejectDetachedPrefix(bounds,savedSource);
        }
        if (!rejected) {
            hash = SnapshotSavedSource(address,bytes);
#ifdef GX_VERIFIED_REPLAY
            if (initialized || NativeSavedInitializer(savedSource,bytes)) {
                initialized = true;
                ++selfContainedReads;
                rejected = !SelfContainedSaved(slot,bytes,bounds);
                if (rejected) ++selfContainedHeld;
            } else
#endif
            rejected = !CheckDetachedBackground(&bounds,savedSource,bytes,0);
#ifdef GX_VERIFIED_REPLAY
            // The current list's reads and its effect on the next list are
            // separate obligations. Only cache a proof when it satisfies both.
            if (!rejected && !DetachedNeutralMaterial(reinterpret_cast<u32>(savedSource),bytes)) {
                ++savedStateExportHolds;
                rejected = true;
            }
#endif
        }
        if (rejected) {
#else
        if (!CheckDetachedBackground(&bounds,savedSource,bytes,0)) {
#endif
            savedDenials[slot] = {address,encoded,count,i};
            deniedSavedSlots |= bit;
            return false;
        }
        u32 currentHash;
        if (!MatchSavedSuffix(savedSource,address,bytes,currentHash) || currentHash != hash) return false;
#ifdef GX_VERIFIED_REPLAY
        if (bytes <= RetainedProofBytes) {
            std::memcpy(proof.copy,savedSource,bytes);
            std::memcpy(proof.spans,vertices[slot],sizeof(proof.spans));
            proof.bytes = bytes;
            proof.slot = slot;
            proof.generation = detachedGenerations[slot];
            proof.digest = currentHash;
            proof.address = address;
        }
#endif
    }
    for (unsigned i = 0; i < 21; ++i) if (snapshot[i] != Word(saved + 4*i)) return false;
    return true;
#endif
}

#ifdef GX_PAIRED_MATERIAL_SOURCES
// Parking stops observation. Waking forces drain and a new empty native reset.
// Only a claim authorizes a vertex write, so its inventory must also be clear now.
bool SavedSourcesReady(unsigned slot, const DetachedBank (&banks)[2], bool parking) {
    return parking ? !(savedWithdrawalSlots & (1u << slot)) : DetachedSavedBankClear(slot,banks);
}

bool DetachedReusable(unsigned slot, bool parking, bool completedIndexed = false) {
#else
bool DetachedReusable(unsigned slot) {
#endif
    const auto &lease = detachedLeases[slot];
#ifdef GX_ALL_BACKING_SOURCES
    if (!lease.generation) {
        const u32 bit = 1u << slot, stamp = Word(driver + 0x6b90);
#ifdef GX_PAIRED_MATERIAL_SOURCES
        if (DetachedMaterialRetains(bit)) return ReuseDenied(bit,parking,ReuseSource);
        const u32 firstBlock = glyphCall ? RendererGlyph : captureWindow.renderer ? RendererCapture :
            copySlots ? RendererCopy : Byte(driver+0x8a61) ? RendererBusy : RendererClear;
        if (firstBlock) {
            if (slot==5 && !parking) NoteRendererRefusal(5,1,firstBlock,completedIndexed);
            return ReuseDenied(bit,parking,ReuseRenderer);
        }
        if (!CompactQueueClear(slot,nullptr,completedIndexed)) return ReuseDenied(bit,parking,ReuseRenderer);
        if (!RetirementContextQuiet()) return ReuseDenied(bit,parking,ReuseContext);
        if (!CheckMixedSourceBanks(slot)) return ReuseDenied(bit,parking,ReuseBanks);
        const auto savedReady = [&] {
            if (completedIndexed) return DrainedSavedReady(slot,true);
            return (!parking && DrainedSavedReady(slot)) || SavedSourcesReady(slot,mixedSourceBanks[slot],parking);
        };
        if (!savedReady()) return ReuseDenied(bit,parking,ReuseSaved,savedWithdrawalSlots);
        if (!BothGxNodesIdle(stamp)) return ReuseDenied(bit,parking,ReuseNodes);
        if (!CheckMixedSourceBanks(slot)) return ReuseDenied(bit,parking,ReuseBanks);
        if (!savedReady()) return ReuseDenied(bit,parking,ReuseSaved,savedWithdrawalSlots);
        if (Byte(driver+0x8a61)) {
            if (slot==5 && !parking) NoteRendererRefusal(5,2,RendererBusy,completedIndexed);
            return ReuseDenied(bit,parking,ReuseRenderer);
        }
        if (!CompactQueueClear(slot,nullptr,completedIndexed)) return ReuseDenied(bit,parking,ReuseRenderer);
        return RetirementContextQuiet() || ReuseDenied(bit,parking,ReuseContext);
#else
        if ((PermanentSourceHolds() & bit) || glyphCall || captureWindow.renderer || copySlots || Byte(driver + 0x8a61) ||
            Word(driver + 0x6bf4) || (Word(Context + 0x10) & 0xffffff00u) ||
            !CheckMixedSourceBanks(slot) || !DetachedSavedBankClear(slot, mixedSourceBanks[slot]))
            return false;
        return !Byte(driver + 0x8a61) && !Word(driver + 0x6bf4) &&
               !(Word(Context + 0x10) & 0xffffff00u) && BothGxNodesIdle(stamp) &&
               CheckMixedSourceBanks(slot);
#endif
    }
#else
    if (!lease.generation) return true;
#endif
    const u32 bit = 1u << slot, stamp = Word(driver + 0x6b90);
    if (lease.generation != detachedGenerations[slot] || !lease.completed || lease.unresolved ||
        !SameReference(lastReference[slot], lease.last) || !SameDetachedBanks(lease) ||
        !disposalAttached.load(std::memory_order_acquire) || glyphCall || captureWindow.renderer || copySlots || DetachedMaterialRetains(bit) ||
        ((liveCopySlots | awaitingCopyGx | cacheFollow | awaitingOwnerSlot |
          pendingReplacements | replacementFollow | pendingDisposals | disposalFollow |
          replayWatch.load(std::memory_order_relaxed) | disposalWatch.load(std::memory_order_relaxed) |
          detachedUnknownSource | captureReceipt.touched) & bit) || Byte(driver + 0x8a61) || Word(driver + 0x6bf4)
#ifdef GX_PAIRED_MATERIAL_SOURCES
        ) return ReuseDenied(bit,parking,ReuseLease);
    if (!RetirementContextQuiet()) return ReuseDenied(bit,parking,ReuseContext);
#else
        || (Word(Context + 0x10) & 0xffffff00u)) return false;
#endif
#ifdef GX_PAIRED_MATERIAL_SOURCES
    if (!(qualified & bit) || !DetachedOwnersClear(bit)) return ReuseDenied(bit,parking,ReuseOwner);
    if (!SavedSourcesReady(slot,lease.banks,parking)) return ReuseDenied(bit,parking,ReuseSaved,savedWithdrawalSlots);
    if (!SameDetachedBanks(lease)) return ReuseDenied(bit,parking,ReuseBanks);
    if (!BothGxNodesIdle(stamp)) return ReuseDenied(bit,parking,ReuseNodes);
    if (!DetachedOwnersClear(bit)) return ReuseDenied(bit,parking,ReuseOwner);
    if (!SavedSourcesReady(slot,lease.banks,parking)) return ReuseDenied(bit,parking,ReuseSaved,savedWithdrawalSlots);
    const bool busy = Byte(driver+0x8a61);
    const u32 depth = busy ? ~0u : Word(driver+0x6bf4);
    if (busy || depth) {
        if (slot==5 && !parking) NoteRendererRefusal(5,3,busy ? RendererBusy : RendererLeaseQueue,false,depth);
        return ReuseDenied(bit,parking,ReuseRenderer);
    }
    return RetirementContextQuiet() || ReuseDenied(bit,parking,ReuseContext);
#else
    if (!(qualified & bit) || !DetachedOwnersClear(bit) || !DetachedSavedBankClear(slot,lease.banks)) return false;
    return !Byte(driver+0x8a61) && !Word(driver+0x6bf4) && !(Word(Context+0x10) & 0xffffff00u) &&
           SameDetachedBanks(lease) && BothGxNodesIdle(stamp) && DetachedOwnersClear(bit);
#endif
}
