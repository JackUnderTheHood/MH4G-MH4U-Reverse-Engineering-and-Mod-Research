enum ReuseGate : u32 {
    ReuseNever, ReuseSource, ReuseCopy, ReuseWorker, ReuseHandoff, ReuseReference,
    ReuseNodes, ReuseRenderer, ReuseContext, ReuseBanks, ReuseSaved, ReuseLease, ReuseOwner, ReuseParkPending,
};
struct ReuseGateTrace {
    u32 gate, slots, stamp, observed, flags;
};
ReuseGateTrace reuseGates[2]{};
static_assert(sizeof(reuseGates) == 10*sizeof(u32), "reuse trace layout");

u32 drawReuseGate, drawGateStamp, drawGateCodes, drawSourceCause, drawSourceCodes;

void RecordDrawGate(unsigned slot, u32 code) {
    if (!driver || Word(DriverSlot)!=driver) return;
    const u32 stamp = Word(driver+0x6b90);
    if (drawGateStamp != stamp) {
        drawGateStamp = stamp;
        drawGateCodes = 0;
        drawSourceCodes = 0;
    }
    if (slot == 3 || slot == 4) {
        const unsigned sourceShift = (slot-3)*5;
        const u32 cause = code == ReuseSource ? drawSourceCause : 0;
        drawSourceCodes = (drawSourceCodes & ~(31u<<sourceShift)) | (cause<<sourceShift);
    }
    const unsigned shift = slot*4;
    drawGateCodes = (drawGateCodes & ~(15u<<shift)) | (code<<shift);
}

bool ReuseDenied(u32 slots, bool parking, ReuseGate gate, u32 observed = 0) {
    if (!parking) drawReuseGate = gate;
    slots &= qualified;
    if (!slots) return false;
    auto &seen = reuseGates[parking];
    const u32 flags = Word(Context+0x10);
    if (seen.gate == gate && seen.observed == observed && seen.flags == flags) {
        seen.slots |= slots;
    } else {
        seen = {gate,slots,driver && Word(DriverSlot) == driver ? Word(driver+0x6b90) : 0,observed,flags};
    }
    return false;
}
