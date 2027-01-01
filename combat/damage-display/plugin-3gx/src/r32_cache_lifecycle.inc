// Diagnostic only. Callers hold stateLock and never use these rows to allow reuse.
constexpr unsigned LifecycleCapacity = 48, LifecycleSlot = 2;
constexpr u32 LifecycleBit = 1u << LifecycleSlot;
enum LifecycleKind : u32 { LifeReplay = 1, LifeDeleteCall, LifeDeleteReturn, LifeDequeued, LifeGx, LifeP3d };
struct LifecycleRow { u32 serial, kind, stamp; u32 data[9]; };
static_assert(sizeof(LifecycleRow) == 48, "diagnostic layout");
LifecycleRow lifecycleRows[LifecycleCapacity]{};
LifecycleRow lifecycleLastGx[2]{};
u32 lifecycleHead;
u32 lifecycleDisjoint, lifecycleSkipped, lifecycleCapacityMiss;
constexpr unsigned FocusObjects = LifecycleCapacity / 4, ConfirmedObjects = 8;
struct LifecycleKey { u32 cache, stamp, entries, count, storage; };
LifecycleKey lifecycleKeys[FocusObjects]{};

LifecycleRow *FocusRows(const LifecycleKey &key, bool allocate, u32 binding) {
    for (unsigned i = 0; i < FocusObjects; ++i) {
        auto *rows = lifecycleRows + 4*i;
        const auto &k = lifecycleKeys[i];
        if (!rows[3].serial && k.cache == key.cache && k.stamp == key.stamp &&
            k.entries == key.entries && k.count == key.count && k.storage == key.storage) return rows;
    }
    if (!allocate || !binding || binding == CopyNoBindingMatch) return nullptr;
    const unsigned begin = binding == CopyVertexAlias ? 0 : ConfirmedObjects;
    const unsigned end = binding == CopyVertexAlias ? ConfirmedObjects : FocusObjects;
    for (unsigned i = begin; i < end; ++i) {
        if (lifecycleKeys[i].cache) continue;
        lifecycleKeys[i] = key;
        return lifecycleRows + 4*i;
    }
    ++lifecycleCapacityMiss;
    return nullptr;
}
u32 lifecycleScanStamp, lifecycleScans, lifecycleOrdinal, lifecycleEntries;
std::atomic<bool> lifecycleActive{false};
struct LifecycleDelete {
    u32 address, generation, queue, index, count, renderer, stack, entries, entryCount, owner, stamp;
    bool returned;
    LifecycleRow *rows;
} lifecycleDelete{};

void SetLifecycleRow(LifecycleRow &row, u32 kind, u32 stamp, const u32 (&fields)[9]) {
    row = {++lifecycleHead, kind, stamp, {}};
    std::memcpy(row.data, fields, sizeof(fields));
}

u32 InspectLifecycleBindings(u32 source, u32 n, u32 stamp) {
    if (lifecycleScanStamp != stamp) {
        lifecycleScanStamp = stamp;
        lifecycleScans = lifecycleOrdinal = lifecycleEntries = 0;
    }
    const u32 ordinal = lifecycleOrdinal++;
    // Rotate across callback positions, with a bounded number of typed entry reads.
    if (!n || n > CacheScanLimit || (ordinal & 15) != (stamp & 15) ||
        lifecycleScans >= 4 || n > 768 - lifecycleEntries) {
        ++lifecycleSkipped;
        return 0;
    }
    ++lifecycleScans;
    lifecycleEntries += n;
    lifecycleLaterInspections += ordinal >= 4;
    lifecycleLargeInspections += n > 64;
    CacheIncident input{}, matches[SlotCount]{};
    input.entries = source;
    input.entryCount = n;
    const auto result = ScanCacheBindings(input, LifecycleBit, matches);
    const u32 binding = matches[LifecycleSlot].output ? u32(CopyVertexAlias) : result.output;
    if (binding == CopyNoBindingMatch) ++lifecycleDisjoint;
    return binding;
}

void ObserveLifecycle(Point point, const ReplayFrame &f) {
    const auto &r = f.r;
    const auto *stack = reinterpret_cast<const u32 *>(&f + 1);
    const u32 sp = reinterpret_cast<u32>(stack);
    if (!driver || Word(DriverSlot) != driver || !(tracked & LifecycleBit)) return;
    const u32 stamp = Word(driver + 0x6b90);
    if (!stamp) return;
    if (point == ReplayAppend) {
        if (r[5] != driver + 0xa0) return;
        const u32 cache = r[4], caller = stack[5];
        if ((caller != OuterReplayReturn && caller != 0xacfd9c && caller != 0xaed600) ||
            (caller == OuterReplayReturn && stack[2] != r[5]) ||
            !Readable(cache, 0x1ac) || Word(cache) != CacheTable) return;
        const u32 used = Word(r[5] + 0x38), stream = Word(r[5] + 0x34);
        const u32 source = Word(cache + 0x20), n = (Word(cache + 0x1a4) >> 19) & 0xfff;
        if (!n || n > CacheScanLimit || r[0] > 0x10000 || u64(used) + n != r[0] ||
            !Readable(stream, 8*r[0]) || !Readable(source, 8*n) ||
            Digest(source, 8*n) != Digest(stream + 8*used, 8*n)) return;
        const LifecycleKey key{cache, Word(cache + 4), source, n, Word(cache + 0x10)};
        auto *rows = FocusRows(key, false, 0);
        u32 binding = rows && rows[0].serial ? rows[0].data[7] : InspectLifecycleBindings(source, n, stamp);
        if (!rows) rows = FocusRows(key, true, binding);
        if (!rows) return;
        if (rows[0].serial) {
            rows[0].data[5] = stamp;
            ++rows[0].data[8];
        } else {
            const u32 fields[] = {cache, key.stamp, caller, source, n, stamp, key.storage, binding, 1};
            SetLifecycleRow(rows[0], LifeReplay, stamp, fields);
        }
        return;
    }

    if (r[7] != driver || r[5] != driver + 0x6bf0 || r[6] != driver + 0x6bf4 ||
        r[9] != DeferredThreshold) return;
    u32 queue, count;
    if (!ReadDeferredQueue(queue, count)) return;
    auto &pending = lifecycleDelete;
    if (point == DeleteCall) {
        pending = {};
        const u32 cache = r[0];
        if (r[1] != CacheTable || r[4] >= count || Word(queue + 4*r[4]) != cache ||
            !Readable(cache, 0x1ac) || Word(cache) != CacheTable || Word(cache + 8) ||
            Word(CacheTable + 4) != CacheDestructor || Word(cache + 4) != r[2] ||
            int32_t(r[2]) >= int32_t(Word(DeferredThreshold))) return;
        const LifecycleKey key{cache, r[2], Word(cache + 0x20),
                               (Word(cache + 0x1a4) >> 19) & 0xfff, Word(cache + 0x10)};
        auto *rows = FocusRows(key, false, 0);
        if (!rows) rows = FocusRows(key, true, InspectLifecycleBindings(key.entries, key.count, stamp));
        if (!rows) return;
        pending = {cache, r[2], queue, r[4], count, driver, sp, key.entries, key.count, key.storage, stamp, false, rows};
    } else {
        if (!pending.address || pending.queue != queue || pending.renderer != driver ||
            pending.stack != sp || pending.stamp != stamp) return;
        if (point == DeleteReturn) {
            if (pending.returned || r[4] != pending.index || count != pending.count ||
                Word(queue + 4*pending.index) != pending.address) return;
            pending.returned = true;
        } else {
            if (!pending.returned || r[1] != count || count >= pending.count) return;
            for (u32 i = 0; i < count; ++i)
                if (Word(queue + 4*i) == pending.address) return;
        }
    }
    const u32 fields[] = {pending.address, pending.generation, pending.queue, pending.index, pending.count,
                          count, pending.entries, pending.entryCount, pending.owner};
    const unsigned phase = point == DeleteCall ? 1 : point == DeleteReturn ? 2 : 3;
    if (!pending.rows[phase].serial) SetLifecycleRow(pending.rows[phase], phase + 1, stamp, fields);
    if (point == QueueCompacted) pending = {};
}

void TraceLifecycleGx(u32 kind, u32 ordinal, const Operation &op) {
    if (!lifecycleActive.load(std::memory_order_relaxed) || !(op.references & LifecycleBit)) return;
    const u32 fields[] = {LifecycleSlot, detachedGenerations[LifecycleSlot], frame.node, frame.handle,
                          frame.table, ordinal, op.fields[1], op.fields[2], op.digest};
    SetLifecycleRow(lifecycleLastGx[kind == LifeP3d], kind, frame.stamp, fields);
}
