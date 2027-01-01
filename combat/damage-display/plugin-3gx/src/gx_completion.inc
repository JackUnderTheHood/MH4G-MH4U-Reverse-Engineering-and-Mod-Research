// The frame owns its native operation snapshot until the next handoff.
struct SubmittedDisplay {
    u32 serial, stamp, node, handle, table, count;
};
SubmittedDisplay submittedDisplay{};
u32 emptyMarkerReceipts, transferMarkerReceipts;
constexpr u32 StaticGxListener = 0x00ea6c40;

#include "drained_saved_commands.inc"

void RecordSubmittedDisplay(const ReplayFrame &f, u32 serial) {
    const u32 count = frame.submitted;
    if (!serial || !count || f.r[12] != count || f.r[3] ||
        frame.ops[count-1].fields[0] != 3 ||
        (Word(Context+0x10) & 0xffffff00u) != 0x00010000u) return;
    submittedDisplay = {serial,frame.stamp,frame.node,frame.handle,frame.table,count};
}

void RecordDisplayCompletion(const ReplayFrame &f) {
    const auto &r = f.r;
    if (r[9] != 4 || r[5] != Context || frame.root || !frame.required || frame.acked != frame.required) return;
    const auto &submitted = submittedDisplay;
    if (!submitted.serial || submitted.serial != admissionSerial.load(std::memory_order_acquire) ||
        !driver || Word(DriverSlot) != driver || submitted.stamp != frame.stamp ||
        submitted.node != frame.node || submitted.handle != frame.handle || submitted.table != frame.table ||
        submitted.count != frame.submitted || r[0] != submitted.count || r[4] != submitted.node) return;
    const u32 stamp = Word(driver+0x6b90), node = submitted.node, count = submitted.count;
    const u32 record = submitted.table + 28*(count-1);
    if (stamp-submitted.stamp > 1 || r[8] != record || Word(Context+0xa0) != node ||
        (Word(Context+0x10) & 0xffffff00u) != 0x00010100u ||
        !Readable(node,0x44) || Word(node) != submitted.handle || Word(node+0x18) != submitted.table ||
        Word(node+0x20) != count || Word(node+0x24) != count || Word(node+0x28) != count ||
        !Readable(record,28)) return;
    const auto *stack = reinterpret_cast<const u32 *>(&f+1);
    const u32 receiver = Word(Listener), sp = reinterpret_cast<u32>(stack);
    if (stack[5] != 0x559c50 || stack[0] != receiver || sp < receiver+0x78 || sp > receiver+0x1078-0x18) return;
    // The pinned JPN initializer puts this one listener in static storage outside the heap.
    const u32 low = receiver == StaticGxListener ? StaticGxListener : 0x08000000;
    if (!Readable(receiver,0x24,low) || Word(receiver+0x20) != 0xd6ae7c) return;
    for (unsigned i=0; i<7; ++i)
        if (Word(record+4*i) != frame.ops[count-1].fields[i]) return;
    SettledAdmission seen{};
    if (!DetachedBanks(seen.banks) || (node != seen.banks[0].node && node != seen.banks[1].node) ||
        !BothGxNodesIdle(stamp) || admissionSerial.load(std::memory_order_acquire) != submitted.serial) return;
    // D6AF3C clears the busy byte after this callback. The reader also requires that store to have happened.
    seen.serial = submitted.serial;
    seen.stamp = stamp;
    seen.node = node;
    seen.count = count;
    settledAdmission = seen;
    ++transferMarkerReceipts;
    RecordDrainedSavedCommands(submitted.serial);
}
