constexpr u32 BFinalizer = 0x00D63A80;
constexpr u32 BExpectedCaller = 0x00BDCE34;
constexpr u32 BNativeRoot = 0x010EC750;
constexpr u32 BNativeRange = 0x01038E18;
constexpr u32 BRows = GpBDrawPackets::RoleCount;
using GpBNativeList::Scope;

struct BCommand {
    u32 address, words[8];
};
struct BFrame {
    Scope scope;
    u32 context, age, mask, duplicate, spent;
    BCommand commands[BRows];
    u32 keys[BRows], publication[BRows];
};
struct BOpen {
    Scope scope;
    u32 context, age, role, link, cursor;
};
struct BSubmission {
    Scope scope;
    u32 age, stateCache, pendingRole, pendingCursor, drawMask;
    u32 publication;
    bool refused;
    u32 drawBase[BRows];
};

enum class BSealResult : u32 {
    Applied = 1, Caller, Scope, Tag, Context, Arena, Job, Block, Packets,
};

struct BStatus {
    const u32 magic;
    volatile u32 generation, publishedMask, consumedMask, appliedMask;
    volatile u32 firstSealCaller, firstSealAge, firstSealMask, firstSealResult;
    volatile u32 rejects;
    volatile u32 delayedMask, firstWordDiff, firstPublishedAge, firstConsumerAge;
};

enum BReject : u32 {
    ScopePair = 1, DuplicateCommand = 2, CommandIdentity = 4, ActiveEntry = 8,
    TagCursor = 16, MixedSubmission = 32, ExpiredPublication = 64,
    OwnerOrPolicy = 128, SortKey = 256,
};

Hook bFinalizerHook;
std::atomic<bool> bReady{false}, bPendingSeal{false};
std::atomic<u32> bThread{0};
BOpen bOpen{};
BFrame bNext{}, bPrevious{};
BSubmission bSubmission{};
BStatus bStatus{0x32425047, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}; // GPB2

bool BThreadCurrent() {
    const u32 expected = bThread.load(std::memory_order_acquire);
    u32 thread = 0;
    return expected && !svcGetThreadId(&thread,CUR_THREAD_HANDLE) && expected == thread;
}

bool BMapping(u32 address, u32 size, u32 permission) {
    MemInfo info{};
    PageInfo page{};
    return ObjectRange(address,size) && !svcQueryMemory(&info,&page,address) &&
           (info.perm & permission) == permission && address >= info.base_addr &&
           address - info.base_addr < info.size && size <= info.size - (address - info.base_addr);
}

bool BScopeCurrent(const Scope& scope) {
    return scope.generation && scope.owner &&
           scope.generation == sustainGeneration.load(std::memory_order_acquire) &&
           scope.owner == nativeOwner.load(std::memory_order_acquire) &&
           nativePasses.load(std::memory_order_acquire) &&
           GpCircularEffectPolicy::AllowsPresentation(fiveEventTrace.actionPackedTag,
                                                      fiveEventTrace.actionFlags,ChargeBladeGp::Settings()) &&
           ObjectRange(scope.owner,0x110);
}

void BScopeOpen(u32 render, u32 caller) {
    if (!bReady.load(std::memory_order_acquire) || !sustainActive.load(std::memory_order_acquire) ||
        (caller != 0x0060F2E8 && caller != 0x0060FF1C) || !SustainIdentityCurrent(render)) return;
    const auto& id = sustainScope.identity;
    u32 empty = 0;
    bThread.compare_exchange_strong(empty,id.thread,std::memory_order_acq_rel);
    if (bThread.load(std::memory_order_acquire) != id.thread) return;
    const Scope scope{id.generation,id.owner,id.thread};
    if (!BScopeCurrent(scope)) return;
    if (bStatus.generation != scope.generation) {
        bStatus.publishedMask = bStatus.consumedMask = bStatus.appliedMask = 0;
        bStatus.firstSealCaller = bStatus.firstSealAge = bStatus.firstSealMask = bStatus.firstSealResult = 0;
        bStatus.rejects = bStatus.delayedMask = bStatus.firstWordDiff = 0;
        bStatus.firstPublishedAge = bStatus.firstConsumerAge = 0;
        bStatus.generation = scope.generation;
    }
    bOpen = {scope,render,sustainScope.age,id.row,caller,ReadMappedWord(render+0x14)};
}

void BScopeClose(u32 render, u32 caller) {
    if (!bReady.load(std::memory_order_acquire) || !sustainActive.load(std::memory_order_acquire) ||
        (caller != 0x0060F3C8 && caller != 0x0060FFFC) || !SustainIdentityCurrent(render)) return;
    const auto& id = sustainScope.identity;
    if (bThread.load(std::memory_order_acquire) != id.thread) return;
    const BOpen open = bOpen;
    bOpen = {};
    const Scope scope{id.generation,id.owner,id.thread};
    if (open.context != render || open.role != id.row || open.age != sustainScope.age ||
        !GpBNativeList::SameScope(open.scope,scope) || !BScopeCurrent(scope) ||
        caller != open.link+0xE0 || !ObjectRange(open.cursor,32) ||
        ((ReadMappedWord(open.cursor)>>24)&0xF) != 1) {
        if (bStatus.generation == scope.generation) bStatus.rejects |= ScopePair;
        return;
    }
    // Both native model routes append (sort key, command pointer) immediately before close.
    const u32 count = ReadMappedWord(render+0x38), base = ReadMappedWord(render+0x34);
    if (!count || count > 4096 || !ObjectRange(base,count*8) ||
        ReadMappedWord(base+count*8-4) != open.cursor) {
        bStatus.rejects |= ScopePair;
        return;
    }
    if (!GpBNativeList::SameScope(bNext.scope,scope) || bNext.context != render || bNext.age != open.age) {
        bPrevious = bNext;
        bNext = {};
        bNext.scope = scope;
        bNext.context = render;
        bNext.age = open.age;
    }
    const u32 bit = 1u << id.row;
    if ((bNext.mask & bit) && !(bNext.spent & bit)) {
        bNext.duplicate |= bit;
        bStatus.rejects |= DuplicateCommand;
        return;
    }
    bNext.spent &= ~bit;
    bNext.duplicate &= ~bit;
    auto& command = bNext.commands[id.row];
    command.address = open.cursor;
    for (u32 i=0;i<8;++i) command.words[i]=ReadMappedWord(open.cursor+i*4);
    bNext.keys[id.row] = ReadMappedWord(base+count*8-8);
    bNext.publication[id.row] = publicationHookCallbacks.load(std::memory_order_acquire);
    bNext.mask |= bit;
    bStatus.publishedMask |= bit;
}

void BTagBefore(u32 manager, u32 stateCache, u32 command) {
    if (!nativePasses.load(std::memory_order_acquire) || !BThreadCurrent() ||
        bNext.context != manager+0xA0 || !bNext.mask) return;
    const u32 publication = publicationHookCallbacks.load(std::memory_order_acquire);
    // The most recent producer owns a reused address, even if its bytes later change.
    BFrame* frame = nullptr;
    u32 role = 0;
    for (auto candidate : {&bNext, &bPrevious}) {
        if (candidate->context != bNext.context ||
            !GpBNativeList::SameScope(candidate->scope,bNext.scope)) continue;
        for (role=0;role<BRows;++role)
            if ((candidate->mask & (1u<<role)) && candidate->commands[role].address == command) break;
        if (role < BRows) { frame = candidate; break; }
    }
    if (!frame) return;
    const u32 bit = 1u<<role;
    const auto& captured = frame->commands[role];
    if (!BScopeCurrent(frame->scope)) { bStatus.rejects |= OwnerOrPolicy; return; }
    if (publication - frame->publication[role] > 1) { bStatus.rejects |= ExpiredPublication; return; }
    if (frame->duplicate & bit) { bStatus.rejects |= DuplicateCommand; return; }
    // The producer already checked this same address and 32-byte extent.
    u32 diff = 0;
    for (u32 i=0;i<8;++i)
        if (ReadMappedWord(command+i*4) != captured.words[i]) diff |= 1u<<i;
    if (diff) {
        if (!bStatus.firstWordDiff) {
            bStatus.firstWordDiff = diff;
            bStatus.firstPublishedAge = frame->age;
            bStatus.firstConsumerAge = ReadMappedWord(frame->scope.owner+0x10C);
        }
        bStatus.rejects |= CommandIdentity;
        return;
    }

    // The native tag-1 dispatcher has already advanced this descriptor over the command.
    if (stateCache != manager+0x6F10 || !ObjectRange(stateCache,0xC14)) {
        bStatus.rejects |= ActiveEntry;
        return;
    }
    const u32 depth = ReadMappedWord(stateCache+0xC00);
    if (depth >= GpNestedConsumer::MaxDepth) {
        bStatus.rejects |= ActiveEntry;
        return;
    }
    const u32 slot = stateCache+depth*12;
    const u32 next = ReadMappedWord(slot+4), end = ReadMappedWord(slot+8);
    if (next < 8 || next > end || ((end-next)&7) || !ObjectRange(next-8,8) ||
        ReadMappedWord(next-4) != command) {
        bStatus.rejects |= ActiveEntry;
        return;
    }

    if (ReadMappedWord(next-8) != frame->keys[role]) {
        bStatus.rejects |= SortKey;
        return;
    }
    auto& batch = bSubmission;
    if (batch.pendingRole || (batch.drawMask & bit) || (batch.stateCache &&
        (batch.stateCache != stateCache || batch.publication != publication || batch.age != frame->age ||
         !GpBNativeList::SameScope(batch.scope,frame->scope)))) {
        batch.refused = true;
        bStatus.rejects |= MixedSubmission;
        return;
    }
    if ((frame->spent & bit) || batch.refused) return;

    if (!batch.stateCache) {
        batch.scope = frame->scope;
        batch.age = frame->age;
        batch.stateCache = stateCache;
        batch.publication = publication;
    }
    if (ReadMappedWord(frame->scope.owner+0x10C) != frame->age) bStatus.delayedMask |= bit;
    batch.pendingRole = role+1;
    batch.pendingCursor = ReadMappedWord(stateCache+0xC08);
    frame->spent |= bit;
    bPendingSeal.store(true,std::memory_order_release);
}

void BTagAfter() {
    if (!bPendingSeal.load(std::memory_order_acquire) || !BThreadCurrent()) return;
    auto& batch = bSubmission;
    if (!batch.pendingRole || batch.refused) return;
    const u32 role=batch.pendingRole-1, cache=batch.stateCache;
    batch.pendingRole=0;
    const u32 base=ReadMappedWord(cache+0xC04), cursor=ReadMappedWord(cache+0xC08);
    if (!ObjectRange(base,104) || cursor<batch.pendingCursor ||
        (cursor-batch.pendingCursor!=0 && cursor-batch.pendingCursor!=34) ||
        cursor > (0x40000000-base-104)/4) {
        batch.refused = true;
        bStatus.rejects |= TagCursor;
        return;
    }
    batch.drawBase[role]=base+cursor*4;
    batch.drawMask |= 1u<<role;
    bStatus.consumedMask |= 1u<<role;
}

__attribute__((noinline)) BSealResult BSubmitPending(const Scope& scope, const u32 (&blocks)[BRows], u32 mask) {
    const u32 context = ReadMappedWord(BNativeRoot+0x9C);
    if (!BMapping(context,0x38,MEMPERM_READ)) return BSealResult::Context;
    const u32 base = ReadMappedWord(context+4), size = ReadMappedWord(context+8);
    const u32 offset = ReadMappedWord(context+0x14);
    const u32 cursor = ReadMappedWord(BNativeRange), limit = ReadMappedWord(BNativeRange+4);
    if (offset>size || size>UINT32_MAX-base || base+size!=limit || cursor>limit ||
        cursor<base+offset || ((base|offset|cursor|limit)&7) || limit-cursor<GpBNativeList::BaselineHeadroom ||
        ReadMappedWord(context+0x30) || ReadMappedWord(context+0x34)) return BSealResult::Arena;
    const u32 start=base+offset, bytes=cursor-start;
    const u32 jobs=ReadMappedWord(context+0x18), index=ReadMappedWord(context+0x20);
    if (jobs!=limit || index>=ReadMappedWord(context+0x1C) ||
        index>=65536 || jobs>UINT32_MAX-index*28 || !BMapping(jobs+index*28,28,MEMPERM_READ))
        return BSealResult::Job;
    u32 headroom=limit-cursor;
    if (headroom>GpBNativeList::EmissionHeadroom) headroom=GpBNativeList::EmissionHeadroom;
    if (!BMapping(start,bytes+headroom,MEMPERM_READ|MEMPERM_WRITE)) {
        if (headroom==GpBNativeList::BaselineHeadroom) return BSealResult::Job;
        headroom=GpBNativeList::BaselineHeadroom;
        if (!BMapping(start,bytes+headroom,MEMPERM_READ|MEMPERM_WRITE)) return BSealResult::Job;
    }
    const u32 flags=ReadMappedWord(jobs+index*28+12);
    GpBNativeList::Claim claims[BRows]{};
    u32 count=0;
    for (u32 role=0;role<BRows;++role) {
        if (!(mask & (1u << role))) continue;
        const u32 address=blocks[role];
        if (address<start || address>cursor || cursor-address<104 || (address&7)) return BSealResult::Block;
        auto& claim=claims[count++];
        claim.scope=scope;
        claim.address=address;
        claim.role=role;
        memcpy(claim.words,reinterpret_cast<const void*>(address),sizeof(claim.words));
    }
    const u32 written=GpBNativeList::ExpandPending(reinterpret_cast<u32*>(start),bytes/4,
        (bytes+headroom)/4,start,scope,claims,count,0,0,flags);
    if (!written) return BSealResult::Packets;
    *reinterpret_cast<volatile u32*>(BNativeRange)=start+written*4;
    return BSealResult::Applied;
}

void BFinalizeHook() {
    const u32 caller=u32(__builtin_return_address(0));
    if (bPendingSeal.load(std::memory_order_acquire) && BThreadCurrent()) {
        // A native seal can cover tag-1 blocks from more than one consumer invocation.
        const BSubmission batch = bSubmission;
        bSubmission = {};
        bPendingSeal.store(false,std::memory_order_release);
        BSealResult result = BSealResult::Caller;
        if (caller == BExpectedCaller) {
            if (batch.pendingRole || batch.refused || !batch.drawMask) result = BSealResult::Tag;
            else if (!BScopeCurrent(batch.scope) ||
                     publicationHookCallbacks.load(std::memory_order_acquire) != batch.publication) result = BSealResult::Scope;
            else result = BSubmitPending(batch.scope,batch.drawBase,batch.drawMask);
        }
        if (bStatus.generation == batch.scope.generation) {
            if (!bStatus.firstSealResult) {
                bStatus.firstSealCaller = caller;
                bStatus.firstSealAge = batch.age;
                bStatus.firstSealMask = batch.drawMask;
                bStatus.firstSealResult = u32(result);
            }
            if (result == BSealResult::Applied) bStatus.appliedMask |= batch.drawMask;
        }
    }
    HookContext::GetCurrent().OriginalFunction<void>();
}

void InstallBRender() {
    if (!nativeDispatchReady.load(std::memory_order_acquire) ||
        !ReadExpected(0x00BE1390,0xEBFFEE9B) || !ReadExpected(BExpectedCaller-4,0xEB061B12) ||
        !ReadExpected(BFinalizer,0xE92D41F0) || !ReadExpected(BFinalizer+4,0xE59F616C) ||
        !ReadExpected(BFinalizer+8,0xE59F016C) || !ReadExpected(BFinalizer+12,0xE59F216C)) return;
    bReady.store(u32(bFinalizerHook.InitializeForMitm(BFinalizer,u32(BFinalizeHook)).Enable())==0,
                 std::memory_order_release);
}
