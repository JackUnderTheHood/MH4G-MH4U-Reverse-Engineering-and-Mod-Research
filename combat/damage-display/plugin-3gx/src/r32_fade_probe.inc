// Diagnostic storage under stateLock. It never contributes to retirement.
constexpr unsigned LegacyFadeRows = 64, FadeRows = 128, FadeRowWords = 16, FadeHeaderWords = 4;
enum FadeFlags : u32 { FadeFresh = 1, FadeReplay = 2, FadeWait = 4, FadeClipped = 8, FadeAlphaKnown = 16 };
enum FadeStage : u32 { FadeAdmission = 1, FadePublication = 2, FadeAck = 4 };
struct FadeRow {
    u32 stamp, renderStamp, serial, contact, pose, generation, range;
    u32 references, node, handle, table, ordinal, list, bytes, digest, stages;
};
static_assert(sizeof(FadeRow) == FadeRowWords*sizeof(u32), "fade wire layout");
FadeRow fadeRows[FadeRows]{};
constexpr unsigned FadeMotionWords = 9;
u32 fadeMotion[FadeRows][FadeMotionWords]{};
u32 fadeCount, fadeOmitted, lifecycleLaterInspections, lifecycleLargeInspections;
FadeRow *fadeScanning = nullptr;
extern u32 detachedGenerations[SlotCount];

FadeRow *FadeAt(u32 stamp) {
    if (!stamp) return nullptr;
    for (unsigned i = fadeCount; i; --i)
        if (fadeRows[i-1].stamp == stamp) return &fadeRows[i-1];
    return nullptr;
}

void FindFadeRange(u64 begin, u64 end, u32 ordinal) {
    auto &row = *fadeScanning;
    const u32 slot = row.pose >> 24, first = row.range & 0xffff, last = row.range >> 16;
    for (const auto &span : vertices[slot]) {
        if (span.begin && begin == span.begin + u64(first)*80 && end == span.begin + u64(last)*80 && end <= span.end) {
            ++row.references;
            row.ordinal = row.references == 1 ? ordinal + 1 : 0;
            return;
        }
    }
}

void TraceFadeGx(bool acknowledge, u32 ordinal, const Operation &op) {
    auto *row = FadeAt(frame.stamp);
    if (!row || row->stages == 0 || row->references != 1 || row->ordinal != ordinal+1 ||
        (row->pose >> 24) >= SlotCount || detachedGenerations[row->pose >> 24] != row->generation ||
        (op.fields[0] & 255) != 1) return;
    if (!acknowledge && row->stages == FadeAdmission) {
        row->node = frame.node;
        row->handle = frame.handle;
        row->table = frame.table;
        row->list = op.fields[1];
        row->bytes = op.fields[2];
        row->digest = op.digest;
        row->stages |= FadePublication;
    } else if (acknowledge && row->stages == (FadeAdmission | FadePublication) &&
               row->node == frame.node && row->handle == frame.handle && row->table == frame.table &&
               row->list == op.fields[1] && row->bytes == op.fields[2]) {
        row->stages |= FadeAck;
    }
}
