// BE093C ends the consumer. A zero initialized byte makes BE0784 clear
// this inventory before it can dispatch another replay.
struct DrainedSavedCommands {
    u32 serial;
    u32 words[21];
};
DrainedSavedCommands drainedSaved{};
u32 drainedSavedReceipts, drainedSavedClaims;

void CaptureDrainedSavedCommands(u32 backend) {
    drainedSaved.serial = 0;
    for (unsigned i = 0; i < 21; ++i)
        drainedSaved.words[i] = Word(backend + 0xc38 + 4*i);
}

bool SameDrainedSavedCommands() {
    const u32 saved = driver + 0x6f10 + 0xc38;
    for (unsigned i = 0; i < 21; ++i)
        if (Word(saved + 4*i) != drainedSaved.words[i]) return false;
    return true;
}

bool SavedRangeSubmitted(u32 address, u32 bytes) {
    for (unsigned i = 0; i < frame.submitted; ++i) {
        const auto &op = frame.ops[i].fields;
        if ((frame.acked & (1u << i)) && op[2] >= bytes && address >= op[1] &&
            address - op[1] <= op[2] - bytes) return true;
    }
    return false;
}

void RecordDrainedSavedCommands(u32 serial) {
    const u32 count = drainedSaved.words[20];
    if (!frame.reset || !frame.drained || (Word(driver + 0x8a60) & 0xffff) ||
        !count || count > 10 || !SameDrainedSavedCommands()) return;
    for (unsigned i = 0; i < count; ++i) {
        const u32 address = drainedSaved.words[2*i], bytes = drainedSaved.words[2*i+1] & 0x3fffffffu;
        if (bytes < 16 || ((address | bytes) & 7) || !SavedRangeSubmitted(address,bytes)) return;
    }
    // The native capture outputs start at +0xc78 and overlap slots 8 and 9.
    // Any counted slot was already checked as an active address/length pair.
    constexpr unsigned firstCaptureWord = (0xc78 - 0xc38) / sizeof(u32);
    for (unsigned i = 2*count; i < firstCaptureWord; ++i)
        if (drainedSaved.words[i]) return;
    drainedSaved.serial = serial;
    ++drainedSavedReceipts;
}

bool DrainedSavedReady(unsigned slot, bool completedIndexed = false) {
    const u32 serial = drainedSaved.serial;
    return (completedIndexed || !(savedWithdrawalSlots & (1u << slot))) && !frame.root && frame.drained &&
           serial && serial == settledAdmission.serial && serial == admissionSerial.load(std::memory_order_acquire) &&
           (Word(Context+0x10) & 0xffffff00u) == 0x00010000u &&
           !(Word(driver+0x8a60) & 0xffff) && SameDrainedSavedCommands() &&
           !(Word(driver+0x8a60) & 0xffff) && (Word(Context+0x10) & 0xffffff00u) == 0x00010000u &&
           serial == admissionSerial.load(std::memory_order_acquire);
}
